import asyncio, os, json, time
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 1) 自定义每日学习量 = 5
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("5")
        await inp.press("Enter")
        await page.wait_for_timeout(400)
        print("dailyLearn after input 5:", await page.evaluate("DEYU.dailyLearn()"))
        await page.screenshot(path=os.path.join(OUT, "ebb_setup.png"), full_page=True)
        btn = await page.locator('[data-action="start-memo"]').inner_text()
        print("start button:", btn)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(400)
        print("session count:", (await page.locator(".session-count").inner_text()).strip())
        first_id = await page.evaluate("App.memo.queue[0]")
        for i in range(5):
            await page.click(".memo-card")
            await page.wait_for_timeout(120)
            await page.click('[data-action="rate-word"][data-val="know"]')
            await page.wait_for_timeout(160)
        st = await page.evaluate("(() => { const p=DEYU.state.vocab[App.memo.queue[0]]; return {stage:p.stage, dueMin: Math.round((p.due-Date.now())/60000), entries:Object.keys(DEYU.state.vocab).length}; })()")
        print("after 5 new words:", st, "| 5min due expected")
        print("summary:", (await page.locator(".result-wrap").inner_text())[:220].replace("\n", " / "))

        # 2) 模拟一个词到期 → 再来一组变成复习
        await page.evaluate("(() => { const id = App.memo.queue[0]; DEYU.state.vocab[id].due = Date.now() - 1000; DEYU.save(); })()")
        await page.click('[data-action="memo-again"]')
        await page.wait_for_timeout(400)
        print("review session count:", (await page.locator(".session-count").inner_text()).strip(), "| bare:", await page.locator(".memo-bare").inner_text())
        await page.click(".memo-card"); await page.wait_for_timeout(150)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        st2 = await page.evaluate("(() => { const ps=Object.values(DEYU.state.vocab); const p=ps.find(x=>x.stage===2); return p?{stage:p.stage, dueMin:Math.round((p.due-Date.now())/60000)}:null; })()")
        print("after review know -> stage 2, next ~30min:", st2)

        # 3) 队列内到期自动排回队尾
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await inp.fill("5"); await inp.press("Enter"); await page.wait_for_timeout(300)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(350)
        w0 = await page.evaluate("App.memo.queue[0]")
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(200)
        # 手动把 w0 设为到期，再评第二个词 → 应触发排回队尾
        await page.evaluate("(id => { DEYU.state.vocab[id].due = Date.now() - 1000; DEYU.save(); })(%r)" % w0)
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        q = await page.evaluate("({len: App.memo.queue.length, last: App.memo.queue[App.memo.queue.length-1], w0: %r})" % w0)
        print("in-session due injection: queue len", q["len"], "last==w0:", q["last"] == q["w0"])
        await page.screenshot(path=os.path.join(OUT, "ebb_session.png"))

        # 4) 旧版缓存迁移
        old = {
            "v": 1, "vocab": {"u1-01": {"box": 4, "due": int(time.time()*1000) + 86400000, "seen": True, "right": 4, "wrong": 0, "last": int(time.time()*1000), "firstDay": "2026-12-19"}},
            "wrongVocab": {}, "wrongGrammar": {}, "grammar": {}, "daily": {}, "exams": [],
            "settings": {"dailyNew": 999, "sessionSize": 20, "practiceCount": 10, "examCount": 20, "scope": "all", "mode": "listen-de", "rate": 0.9}
        }
        await page.evaluate("s => localStorage.setItem('deyu1_state_v1', JSON.stringify(s))", old)
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)
        mig = await page.evaluate("({dl: DEYU.dailyLearn(), stage: DEYU.state.vocab['u1-01'].stage, seen: DEYU.state.vocab['u1-01'].seen, mastered: DEYU.isMastered(DEYU.state.vocab['u1-01'])})")
        print("migration old box4/dailyNew999 ->", mig)
        print("setup overview text:", (await page.locator(".memo-overview").inner_text()).replace("\n", " / "))

        # 5) 统计页设置也能改
        await page.goto(BASE + "stats", wait_until="networkidle")
        si = page.locator('.num-input[data-setting="dailyLearn"]')
        print("stats num input value:", await si.input_value())
        await si.fill("35"); await si.press("Enter"); await page.wait_for_timeout(350)
        print("stats change -> dailyLearn:", await page.evaluate("DEYU.dailyLearn()"))
        await page.screenshot(path=os.path.join(OUT, "ebb_stats.png"), full_page=True)

        # 6) 首页
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(300)
        print("home today card:", (await page.locator(".today-card").inner_text()).replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "ebb_home.png"))
        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
