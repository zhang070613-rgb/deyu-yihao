import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.click(".practice-more summary")
        await page.wait_for_timeout(150)
        await page.click('[data-action="set-practice-mode"][data-val="zh-de"]')
        await page.click('[data-action="start-practice"]'); await page.wait_for_timeout(400)
        inp = page.locator("#practice-input")
        await inp.click()
        await page.keyboard.type("M")
        await page.keyboard.press("Alt+a")
        await page.keyboard.type("nner")
        v1 = await inp.input_value()
        print("typed 'M' + Alt+a + 'nner' ->", v1, "| state:", await page.evaluate("App.practice.input"))
        assert v1 == "Männer" and await page.evaluate("App.practice.input") == "Männer"
        await inp.fill("")
        await page.keyboard.press("Alt+Shift+O")
        await page.keyboard.press("Alt+Shift+U")
        await page.keyboard.press("Alt+Shift+A")
        await page.keyboard.press("Alt+s")
        await page.keyboard.press("Alt+o")
        await page.keyboard.press("Alt+u")
        await page.keyboard.press("Alt+a")
        v2 = await inp.input_value()
        print("Alt+Shift O/U/A + Alt s/o/u/a ->", v2)
        assert v2 == "ÖÜÄßöüä"
        tip = await page.locator(".umlaut-tip").inner_text()
        print("umlaut tip:", tip)
        await page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "deyu_shots", "hotkeys.png"))
        # 语法填空输入框同样生效
        await page.goto(BASE + "grammar/g02", wait_until="networkidle")
        await page.click('[data-action="start-g-quiz"]'); await page.wait_for_timeout(300)
        # 找一道填空题（若不是就先跳过）
        q = await page.evaluate("App.gQuiz.questions[0]")
        if q["type"] == "fill":
            await page.locator("#gq-input").click()
            await page.keyboard.press("Alt+a")
            print("gq input:", await page.locator("#gq-input").input_value(), "| state:", await page.evaluate("App.gQuiz.input"))
        else:
            print("first grammar q is choice; skip gq hotkey UI check")
        print("ERRORS:", errs[:5])
        await b.close()


asyncio.run(main())
