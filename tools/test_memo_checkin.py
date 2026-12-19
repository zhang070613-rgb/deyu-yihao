import asyncio, os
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

        # 1) 正常背完 1 个 → 打卡 → 跳转日历
        await page.evaluate("""() => { DEYU.state.settings.dailyLearn = 1; DEYU.state.settings.dailyNew = 1; DEYU.save(); }""")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(250)
        print("setup before done has checkin?", await page.locator('[data-action="check-in"]').count())
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(250)
        await page.click(".memo-card"); await page.wait_for_timeout(90)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(300)
        print("summary check-in page:", await page.locator(".checkin-card").count(), "|", await page.locator(".result-wrap h2").inner_text())
        await page.evaluate("(() => { const o = AudioMgr.playDing; AudioMgr.playDing = function(){ window.__ding=(window.__ding||0)+1; return o.apply(this, arguments); }; })()")
        await page.click('.checkin-card [data-action="check-in"]'); await page.wait_for_timeout(500)
        print("after checkin: hash=", await page.evaluate("location.hash"), "| ding=", await page.evaluate("window.__ding||0"), "| calendar today checked:", await page.locator(".cal-day.today.checked").count())
        await page.screenshot(path=os.path.join(OUT, "memo_checkin_calendar.png"), full_page=True)

        # 2) 墨墨背词板块里现在有：今日已打卡 + 自由复习（可选）
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(300)
        print("memo setup after checkin: checked card=", await page.locator(".checkin-card.done").count(), "| free review btn=", await page.locator('[data-action="start-free-review"]').count(), "| start btn=", await page.locator('[data-action="start-memo"]').count())
        await page.screenshot(path=os.path.join(OUT, "memo_setup_checked.png"), full_page=True)
        await page.click('[data-action="start-free-review"]'); await page.wait_for_timeout(300)
        print("free review session:", await page.evaluate("App.memo.free"), "| note:", await page.locator(".session-note").inner_text())
        await page.click('[data-action="close-memo"]'); await page.wait_for_timeout(200)

        # 3) 复现“29 / 45”场景：29 个已完成 + 16 个今天点过模糊/忘记还没补完
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.evaluate("""() => {
          const now = Date.now(), today = DEYU.todayKey();
          DEYU.state.settings.dailyLearn = 45; DEYU.state.settings.dailyNew = 45;
          DEYU.state.dayDone = {}; DEYU.state.dayDone[today] = {};
          const ids = DEYU.words.slice(0, 45).map(w => w.id);
          ids.forEach((id, i) => {
            const p = { seen:true, right:1, wrong:0, last: now-1000, firstDay: today, lastDay: today,
              repeatToday: i >= 29, suspended:false, debt: i >= 29 ? 1 : 0, debtDay: today,
              fsrs:{ due: now + 86400000*3, stability: 2.3, difficulty: 2, scheduled_days: 3, reps: 1, lapses: 0, learning_steps: 0, state: 2, last_review: now }, due: now + 86400000*3 };
            DEYU.state.vocab[id] = p;
            if (i < 29) DEYU.state.dayDone[today][id] = true;
          });
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE, wait_until="networkidle")
        mc = await page.evaluate("(() => { const m=DEYU.memoCounts('all'); return {doneToday:m.doneToday, due:m.due, repeatPending:m.repeatPending, newRemaining:m.newRemaining, dl:m.dailyLearn, isDone:DEYU.isDayDone('all')}; })()")
        print("29/45 scenario counts:", mc)
        print("home today card:", (await page.locator(".today-card").inner_text()).replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "home_29_45.png"), full_page=True)
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(250)
        print("setup in 29/45: checkin btn=", await page.locator('[data-action="check-in"]').count(), "| start btn text=", await page.locator('[data-action="start-memo"]').inner_text() if await page.locator('[data-action="start-memo"]').count() else "none")

        # 4) 强制把 lastDay 改成昨天，dayDone 账本仍应记得 29 个已完成
        await page.evaluate("(() => { const ids=Object.keys(DEYU.state.dayDone[DEYU.todayKey()]); ids.slice(0,5).forEach(id => { DEYU.state.vocab[id].lastDay='2026-01-01'; }); DEYU.save(); })()")
        await page.reload(wait_until="networkidle")
        mc2 = await page.evaluate("(() => { const m=DEYU.memoCounts('all'); return {doneToday:m.doneToday, repeatPending:m.repeatPending}; })()")
        print("after tampering lastDay, ledger doneToday still 29:", mc2)

        # 5) 多标签页同步：page2 打卡后 page1 自动更新
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.evaluate("""() => { const now=Date.now(), today=DEYU.todayKey(); DEYU.state.settings.dailyLearn=1; DEYU.state.dayDone={}; DEYU.state.dayDone[today]={}; const id=DEYU.words[0].id;
          DEYU.state.vocab[id]={seen:true,right:1,wrong:0,last:now,firstDay:today,lastDay:today,repeatToday:false,suspended:false,debt:0,debtDay:today,fsrs:{due:now+86400000*3,stability:2.3,difficulty:2,scheduled_days:3,reps:1,lapses:0,learning_steps:0,state:2,last_review:now},due:now+86400000*3};
          DEYU.state.dayDone[today][id]=true; DEYU.save(); }""")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE, wait_until="networkidle")
        print("page1 before checkin chip/btn:", await page.locator(".checked-chip").count(), await page.locator('.today-card [data-action="check-in"]').count())
        page2 = await ctx.new_page()
        await page2.goto(BASE + "memorize", wait_until="networkidle")
        await page2.wait_for_timeout(300)
        # page2 点打卡（在墨墨背词板块）→ 跳日历
        await page2.click('.checkin-card [data-action="check-in"]'); await page2.wait_for_timeout(500)
        print("page2 after checkin hash:", await page2.evaluate("location.hash"))
        await page.wait_for_timeout(600)
        print("page1 auto-updated via storage event -> checked-chip:", await page.locator(".checked-chip").count(), "| checkin btn:", await page.locator('.today-card [data-action="check-in"]').count())
        await page2.close()

        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
