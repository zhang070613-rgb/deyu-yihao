import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def bar_pct(page):
    return await page.evaluate("(() => { const i = document.querySelector('.session-bar .bar i'); return i ? i.style.width : null; })()")


async def head(page):
    return {
        "count": (await page.locator(".session-count").inner_text()).strip(),
        "bar": await bar_pct(page),
        "idx": await page.evaluate("App.memo.idx"),
        "qlen": await page.evaluate("App.memo.queue.length"),
        "done": await page.evaluate("Object.keys(App.memo.doneSet).length"),
    }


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
        await inp.fill("3"); await inp.press("Enter"); await page.wait_for_timeout(300)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(350)
        print("start:", await head(page))

        first_id = await page.evaluate("App.memo.queue[0]")
        # 1) 模糊：进度不变，词排到队尾
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="fuzzy"]'); await page.wait_for_timeout(250)
        h = await head(page)
        print("after FUZZY:", h, "| requeued at tail:", await page.evaluate("App.memo.queue[App.memo.queue.length-1] === %r" % first_id))
        assert h["done"] == 0 and h["bar"] == "0%" and h["count"] == "已完成 0 / 3"

        # 2) 不认识：进度不变，词再排到队尾
        second_id = await page.evaluate("App.memo.queue[App.memo.idx]")
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="unknown"]'); await page.wait_for_timeout(250)
        h = await head(page)
        print("after UNKNOWN:", h, "| requeued at tail:", await page.evaluate("App.memo.queue[App.memo.queue.length-1] === %r" % second_id))
        assert h["done"] == 0 and h["bar"] == "0%" and h["count"] == "已完成 0 / 3"

        # 3) 认识：进度 +1
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        h = await head(page)
        print("after KNOW:", h)
        assert h["done"] == 1 and h["bar"] == "33%"

        # 4) 一直点认识直到全部完成（模糊/不认识的词会重新出现）
        guard = 0
        seen_seq = []
        while guard < 10:
            if await page.locator(".result-wrap").count():
                break
            cid = await page.evaluate("App.memo.queue[App.memo.idx]")
            seen_seq.append(cid)
            await page.click(".memo-card"); await page.wait_for_timeout(90)
            await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(160)
            guard += 1
        print("rest cards rated:", seen_seq, "| summary visible:", await page.locator(".result-wrap").count() > 0)
        print("final results:", await page.evaluate("App.memo.results"), "| doneSet:", await page.evaluate("Object.keys(App.memo.doneSet).length"), "/", await page.evaluate("App.memo.planTotal"))
        await page.screenshot(path=os.path.join(OUT, "progress_summary.png"))
        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
