import asyncio, os, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(BASE, wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 模拟时区 bug 留下的状态：29 个 lastDay=今天；16 个是在北京 12-19 白天学的（时间戳属于今天）但 lastDay 被存成 12-18
        await page.evaluate("""() => {
          const today = DEYU.todayKey(); // 2026-12-19 (北京 00:xx 仍算 12-19)
          const prev = '2026-12-18';
          const now = Date.now();
          const tsToday = new Date(2026, 11, 19, 10, 0, 0).getTime(); // 北京 12-19 10:00 -> 学习日应为 12-19
          DEYU.state.settings.dailyLearn = 45; DEYU.state.settings.dailyNew = 45; DEYU.state.settings.scope = 'u2';
          DEYU.state.vocab = {}; DEYU.state.dayDone = {}; DEYU.state.checkins = {};
          DEYU.state.dayDone[today] = {}; DEYU.state.dayDone[prev] = {};
          const u1 = DEYU.units.find(u => u.unit === 1).words.slice(0, 45);
          u1.forEach((w, i) => {
            const id = w.id;
            const late = i >= 29; // 16 个时区错位的
            const p = { seen:true, right:1, wrong:0, last: late ? tsToday : now, firstDay: late ? prev : today,
              lastDay: late ? prev : today, repeatToday: i >= 35, suspended:false, debt: i >= 35 ? 1 : 0, debtDay: late ? prev : today,
              fsrs:{ due: now + 86400000*3, stability: 2.3, difficulty: 2, scheduled_days: 3, reps: 1, lapses: 0, learning_steps: 0, state: 2, last_review: late ? tsToday : now }, due: now + 86400000*3 };
            DEYU.state.vocab[id] = p;
            if (i < 29) DEYU.state.dayDone[today][id] = true;
            else if (late && !p.repeatToday) DEYU.state.dayDone[prev][id] = true;
          });
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        res = await page.evaluate("""() => {
          const today = DEYU.todayKey();
          const m = DEYU.memoCounts('u2');
          const fixed = Object.values(DEYU.state.vocab).filter(p => p.lastDay === today).length;
          return {today, fixedLastDayCount: fixed, u2: {studied: m.studiedToday, newRemaining: m.newRemaining, isDone: DEYU.isDayDone('u2')}, dayDoneToday: Object.keys(DEYU.state.dayDone[today]||{}).length};
        }""")
        print("after migration:", res)
        assert res["fixedLastDayCount"] == 45 and res["u2"]["newRemaining"] == 0
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(250)
        print("u2 setup: start button count:", await page.locator('[data-action="start-memo"]').count(), "| split buttons:", await page.locator(".memo-split .btn").all_inner_texts())
        print("ERRORS:", errs[:5])
        await b.close()


asyncio.run(main())
