import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("5"); await inp.press("Enter"); await page.wait_for_timeout(300)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        for i in range(5):
            print("iter", i, "idx", await page.evaluate("App.memo.idx"), "len", await page.evaluate("App.memo.queue.length"), "done", await page.evaluate("App.memo.done"))
            await page.click(".memo-card"); await page.wait_for_timeout(120)
            await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(200)
        print("final idx/len/done:", await page.evaluate("[App.memo.idx, App.memo.queue.length, App.memo.done]"))
        print("errs:", errs)
        print("app html head:", (await page.locator("#app").inner_html())[:600])
        print("body text:", (await page.locator("body").inner_text())[:300].replace("\n", " / "))
        await b.close()


asyncio.run(main())
