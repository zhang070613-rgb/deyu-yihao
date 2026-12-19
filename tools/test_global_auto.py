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

        # 场景：预备一(u1) 今天学过 45 个不同单词（29 完成 + 16 欠认识），每日学习量 45
        await page.evaluate("""() => {
          const now = Date.now(), today = DEYU.todayKey();
          DEYU.state.settings.dailyLearn = 45; DEYU.state.settings.dailyNew = 45;
          DEYU.state.dayDone = {}; DEYU.state.dayDone[today] = {};
          const u1 = DEYU.units.find(u => u.unit === 1).words;
          u1.slice(0, 45).forEach((w, i) => {
            const id = w.id;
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
        await page.wait_for_timeout(250)
        allmc = await page.evaluate("(() => { const m=DEYU.memoCounts('all'); return {studied:m.studiedToday, done:m.doneToday, due:m.due, repeatPending:m.repeatPending, newRemaining:m.newRemaining, isDone:DEYU.isDayDone('all')}; })()")
        print("all counts:", allmc)
        print("home today card:", (await page.locator(".today-card").inner_text()).replace("\n", " / "))
        # 切到预备二：不应再有新词额度
        await page.evaluate("(() => { DEYU.state.settings.scope = 'u2'; DEYU.save(); })()")
        await page.reload(wait_until="networkidle")
        mc2 = await page.evaluate("(() => { const m=DEYU.memoCounts('u2'); return {studied:m.studiedToday, fresh:m.fresh, newRemaining:m.newRemaining, due:m.due, isDone:DEYU.isDayDone('u2')}; })()")
        print("u2 counts after u1 finished:", mc2)
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(300)
        print("u2 memorize setup: start btn=", await page.locator('[data-action="start-memo"]').count(), "| split btns=", await page.locator(".memo-split .btn").count(), "| btn texts=", await page.locator(".memo-split .btn").all_inner_texts())
        await page.screenshot(path=os.path.join(OUT, "global_split_u2.png"), full_page=True)
        assert mc2["newRemaining"] == 0 and mc2["isDone"] and await page.locator('[data-action="start-memo"]').count() == 0
        assert await page.locator(".memo-split .btn").count() == 2

        # 自动打卡路由
        await page.goto(BASE + "autocheckin", wait_until="networkidle")
        await page.wait_for_timeout(500)
        print("after autocheckin: hash=", await page.evaluate("location.hash"), "| today checked=", await page.locator(".cal-day.today.checked").count(), "| rec=", await page.evaluate("(() => { const r=DEYU.state.checkins[DEYU.todayKey()]; return r?{words:r.words, done:r.done, auto:!!r.auto}:null; })()"))
        await page.screenshot(path=os.path.join(OUT, "autocheckin_calendar.png"), full_page=True)
        assert await page.locator(".cal-day.today.checked").count() == 1

        # 回到墨墨背词（预备二）：应显示 今日已打卡 / 自由复习 两个按钮
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(300)
        print("after checkin split btns:", await page.locator(".memo-split .btn").all_inner_texts())
        await page.screenshot(path=os.path.join(OUT, "memo_split_checked.png"), full_page=True)

        # 全局额度：u1 学 20 个后切 u2，u2 只剩 25 个新词额度
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.evaluate("""() => {
          const now = Date.now(), today = DEYU.todayKey();
          DEYU.state.settings.dailyLearn = 45; DEYU.state.settings.dailyNew = 45; DEYU.state.settings.scope = 'u2';
          DEYU.state.dayDone = {}; DEYU.state.dayDone[today] = {};
          const u1 = DEYU.units.find(u => u.unit === 1).words;
          u1.slice(0, 20).forEach(w => {
            DEYU.state.vocab[w.id] = { seen:true, right:1, wrong:0, last: now-1000, firstDay: today, lastDay: today, repeatToday:false, suspended:false, debt:0, debtDay: today,
              fsrs:{ due: now + 86400000*3, stability: 2.3, difficulty: 2, scheduled_days: 3, reps: 1, lapses: 0, learning_steps: 0, state: 2, last_review: now }, due: now + 86400000*3 };
            DEYU.state.dayDone[today][w.id] = true;
          });
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        mc3 = await page.evaluate("(() => { const m=DEYU.memoCounts('u2'); return {studied:m.studiedToday, newRemaining:m.newRemaining, isDone:DEYU.isDayDone('u2')}; })()")
        print("u1=20 then u2 quota:", mc3)
        assert mc3["newRemaining"] == 25 and not mc3["isDone"]

        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
