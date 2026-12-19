import asyncio, os, time
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE, wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        print("timezone/dayKey:", await page.evaluate("[new Date().toString().slice(0,33), DEYU.todayKey(), DEYU.dayKey(new Date(2026,11,20,3,59)), DEYU.dayKey(new Date(2026,11,20,4,0))]"))

        # 造场景：每日学习量 2，1 个到期复习 + 1 个新词
        await page.evaluate("""() => {
          DEYU.state.settings.dailyLearn = 2; DEYU.state.settings.dailyNew = 2;
          const now = Date.now(), yday = DEYU.dayKey(new Date(now - 86400000));
          DEYU.state.vocab['u1-05'] = { seen:true, right:2, wrong:0, last: now-86400000, firstDay:yday, lastDay:yday, repeatToday:false, suspended:false, debt:0, debtDay:yday,
            fsrs:{ due: now-3600000, stability: 2, difficulty: 5, scheduled_days: 2, reps: 2, lapses: 0, learning_steps: 0, state: 2, last_review: now-86400000 }, due: now-3600000 };
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(300)
        mc0 = await page.evaluate("DEYU.memoCounts('all')")
        print("before start counts:", {k: mc0[k] for k in ["due", "newRemaining", "newDone", "doneToday", "dailyLearn"]})
        btn = await page.locator('[data-action="start-memo"]').inner_text()
        print("start button:", btn, "| queue:", await page.evaluate("DEYU.buildMemorizeQueue('all').ids.length"))
        assert mc0["due"] == 1 and mc0["newRemaining"] == 1
        await page.screenshot(path=os.path.join(OUT, "cal_setup.png"), full_page=True)

        # 背完 2 个（都认识）
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        for i in range(2):
            await page.click(".memo-card"); await page.wait_for_timeout(90)
            await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(220)
        mc1 = await page.evaluate("DEYU.memoCounts('all')")
        print("after finishing counts:", {k: mc1[k] for k in ["due", "newRemaining", "newDone", "doneToday", "dailyLearn"]})
        print("bug fixed (due=0,newRemaining=0):", mc1["due"] == 0 and mc1["newRemaining"] == 0 and mc1["doneToday"] == 2)
        print("summary text:", (await page.locator(".result-wrap").inner_text())[:160].replace("\n", " / "))
        print("has 还有任务没完成?:", "还有任务没完成" in (await page.locator(".result-wrap").inner_text()), "| 打卡 button:", await page.locator('[data-action="check-in"]').count())

        # 打卡 + 音效
        await page.evaluate("(() => { const o = AudioMgr.playDing; AudioMgr.playDing = function(){ window.__ding = (window.__ding||0)+1; return o.apply(this, arguments); }; })()")
        await page.click('[data-action="check-in"]'); await page.wait_for_timeout(400)
        cinfo = await page.evaluate("(() => { const k=DEYU.todayKey(); return {key:k, rec:DEYU.state.checkins[k]||null, ding:window.__ding||0}; })()")
        print("checkin record:", cinfo)
        print("checkin done text present:", await page.locator(".checkin-done").count())
        await page.screenshot(path=os.path.join(OUT, "cal_summary_done.png"), full_page=True)
        # 重复点击不应重复
        # go calendar
        await page.goto(BASE + "calendar", wait_until="networkidle")
        await page.wait_for_timeout(300)
        print("calendar months:", await page.locator(".cal-month").count(), "| checked cells:", await page.locator(".cal-day.checked").count(), "| today checked:", await page.locator(".cal-day.today.checked").count())
        print("cal detail:", (await page.locator(".cal-detail").inner_text()).replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "calendar_desktop.png"), full_page=True)
        # click a non-today day
        day_key = await page.evaluate("(() => { const t=DEYU.todayKey().split('-'); const d=+t[2]; return t[0]+'-'+t[1]+'-'+String(d===1?2:1).padStart(2,'0'); })()")
        await page.click('.cal-day[data-val="%s"]' % day_key); await page.wait_for_timeout(300)
        print("after click", day_key, "detail:", (await page.locator(".cal-detail").inner_text()).replace("\n", " / ")[:90])

        # home shows checked chip
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(250)
        print("home today card:", (await page.locator(".today-card").inner_text()).replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "cal_home_checked.png"))

        # rollover simulation
        before_hash = await page.evaluate("location.hash")
        await page.evaluate("App.currentDay = '2026-12-18'; App.checkDayRollover();")
        await page.wait_for_timeout(300)
        print("rollover toast:", await page.locator(".toast").inner_text(), "| currentDay:", await page.evaluate("App.currentDay"), "| todayKey:", await page.evaluate("DEYU.todayKey()"))

        # mobile calendar
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        await mp.goto(BASE, wait_until="networkidle")
        await mp.evaluate("localStorage.clear()")
        await mp.reload(wait_until="networkidle")
        # seed checkin for today + a few past days in this context
        await mp.evaluate("""() => { const k=DEYU.todayKey(); DEYU.state.checkins[k]={ts:Date.now(),words:20,newWords:15,answers:30}; DEYU.state.daily[k]={a:30,c:26}; DEYU.state.checkins['2026-12-01']={ts:Date.now(),words:10,newWords:10,answers:12}; DEYU.save(); }""")
        await mp.goto(BASE + "calendar", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        await mp.screenshot(path=os.path.join(OUT, "calendar_mobile.png"), full_page=False)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("mobile calendar scrollWidth/innerWidth:", sw, "| months:", await mp.locator(".cal-month").count())

        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
