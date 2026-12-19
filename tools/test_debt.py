import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def head(page):
    if await page.locator(".result-wrap").count():
        return {"count": "DONE", "done": len(await page.evaluate("Object.keys(App.memo.doneSet)"))}
    return {"count": (await page.locator(".session-count").inner_text()).strip(), "idx": await page.evaluate("App.memo.idx"), "qlen": await page.evaluate("App.memo.queue.length"), "done": await page.evaluate("Object.keys(App.memo.doneSet).length")}


async def click_rating(page, val):
    await page.click(".memo-card"); await page.wait_for_timeout(90)
    if val == "suspend":
        await page.click(".rate-suspend"); await page.wait_for_timeout(150)
        await page.click('[data-action="modal-ok"]'); await page.wait_for_timeout(200)
    else:
        await page.click('[data-action="rate-word"][data-val="%s"]' % val); await page.wait_for_timeout(200)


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
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("2"); await inp.press("Enter"); await page.wait_for_timeout(250)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        ids = await page.evaluate("App.memo.queue.slice()")
        w0, w1 = ids[0], ids[1]

        # w0: 忘记 -> debt +2 ; w1: 模糊 -> debt +1
        await click_rating(page, "forget")
        p0 = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {debt:p.debt, repeat:p.repeatToday}; })(%r)" % w0)
        print("w0 FORGET ->", p0, "|", await head(page))
        await click_rating(page, "fuzzy")
        p1 = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {debt:p.debt, repeat:p.repeatToday}; })(%r)" % w1)
        print("w1 FUZZY  ->", p1, "|", await head(page))

        # 下一张 w0：认识 -> 欠 2->1，不完成，进度不动，排回队尾
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        await click_rating(page, "know")
        p0 = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {debt:p.debt, repeat:p.repeatToday}; })(%r)" % w0)
        print("w0 KNOW #1 (debt 2->1):", p0, "|", await head(page), "| card was w0:", cur == w0, "| tail==w0:", await page.evaluate("App.memo.queue[App.memo.queue.length-1]===%r" % w0))
        assert p0["debt"] == 1 and (await page.locator(".session-count").inner_text()).strip() == "已完成 0 / 2"

        # 下一张 w1：认识 -> 欠 1->0，完成，进度 1/2
        await click_rating(page, "know")
        p1 = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {debt:p.debt, repeat:p.repeatToday}; })(%r)" % w1)
        print("w1 KNOW #1 (debt 1->0):", p1, "|", await head(page))
        assert p1["debt"] == 0 and (await page.locator(".session-count").inner_text()).strip() == "已完成 1 / 2"

        # 下一张又是 w0：认识 -> 欠 1->0，完成，进度 2/2，结算
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        await click_rating(page, "know")
        p0 = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {debt:p.debt, repeat:p.repeatToday}; })(%r)" % w0)
        print("w0 KNOW #2 (debt 1->0):", p0, "| card was w0:", cur == w0, "| summary:", await page.locator(".result-wrap").count())
        assert p0["debt"] == 0 and await page.locator(".result-wrap").count() == 1
        await page.screenshot(path=os.path.join(OUT, "debt_summary.png"), full_page=True)

        # ---- B) 两次忘记 => 欠 4 次认识 ----
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("1"); await inp.press("Enter"); await page.wait_for_timeout(250)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        w = await page.evaluate("App.memo.queue[0]")
        await click_rating(page, "forget"); await click_rating(page, "forget")
        debt = await page.evaluate("DEYU.state.vocab[%r].debt" % w)
        print("two FORGETs -> debt:", debt, "|", await head(page))
        assert debt == 4
        pros = []
        for i in range(4):
            await click_rating(page, "know")
            if await page.locator(".result-wrap").count():
                pros.append("DONE")
                break
            pros.append((await page.locator(".session-count").inner_text()).strip())
        print("after 4 KNOWs sequence:", pros, "| debt final:", await page.evaluate("DEYU.state.vocab[%r].debt" % w), "| summary:", await page.locator(".result-wrap").count())
        assert await page.locator(".result-wrap").count() == 1

        # ---- C) 熟知 直接清零并完成 ----
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("1"); await inp.press("Enter"); await page.wait_for_timeout(250)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        w = await page.evaluate("App.memo.queue[0]")
        await click_rating(page, "forget")
        await click_rating(page, "suspend")
        ps = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {debt:p.debt, suspended:p.suspended}; })(%r)" % w)
        print("FORGET then SUSPEND:", ps, "| summary:", await page.locator(".result-wrap").count())
        assert ps["debt"] == 0 and ps["suspended"] and await page.locator(".result-wrap").count() == 1

        # ---- D) 跨天重置欠账 ----
        reset = await page.evaluate("""(() => {
          const id = 'u1-01'; const now = Date.now();
          DEYU.state.vocab[id] = { seen:true, right:1, wrong:2, last: now-86400000, firstDay:'2026-12-18', lastDay:'2026-12-17', repeatToday:false, suspended:false, debt:3, debtDay:'2026-12-17',
            fsrs:{ due: now-3600000, stability:1, difficulty:5, scheduled_days:1, reps:1, lapses:0, learning_steps:0, state:2, last_review: now-86400000 }, due: now-3600000 };
          const r = DEYU.rateWord(id, 'know');
          const p = DEYU.state.vocab[id];
          return {completed:r.completed, debt:p.debt, debtDay:p.debtDay, today:DEYU.todayKey()};
        })()""")
        print("cross-day reset debt 3 -> first KNOW today:", reset)
        assert reset["completed"] and reset["debt"] == 0

        # ---- E) 卡片背面显示欠账 ----
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("1"); await inp.press("Enter"); await page.wait_for_timeout(250)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        await click_rating(page, "forget")
        await page.click(".memo-card"); await page.wait_for_timeout(150)
        debt_txt = await page.locator(".memo-debt").inner_text() if await page.locator(".memo-debt").count() else "NO BADGE"
        print("debt badge on card back after 1 forget:", debt_txt)
        await page.screenshot(path=os.path.join(OUT, "debt_card.png"))
        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
