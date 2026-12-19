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
        await page.click('[data-action="set-practice-mode"][data-val="zh-de"]')
        await page.click('[data-action="start-practice"]'); await page.wait_for_timeout(350)
        print("umlaut buttons:", await page.locator(".umlaut-btn").all_inner_texts())
        print("tip:", await page.locator(".umlaut-tip").inner_text())
        inp = page.locator("#practice-input")
        await inp.click()
        await page.keyboard.type("der Mann, ")
        await page.keyboard.press("Alt+2")
        await page.keyboard.type("er")
        v = await inp.input_value()
        print("typed with Alt+2:", repr(v), [hex(ord(c)) for c in v[10:16]])
        assert v == "der Mann, -̈er"
        print("state synced:", await page.evaluate("App.practice.input") == v)
        # 用按钮插 -̈
        await inp.fill("der Mann, ")
        await page.locator(".umlaut-btn.umlaut-plural").click()
        await page.keyboard.type("er")
        print("button insert:", repr(await inp.input_value()))
        # 判分
        res = await page.evaluate("""() => {
          const ws = DEYU.words; const mann = ws.find(w => w.noun === 'Mann');
          const g = (s) => { const r = DEYU.gradeGerman(mann, s); return {ok:r.ok, note:r.note}; };
          return {
            base: g('der Mann'),
            dotted: g('der Mann, -̈er'),
            oldStyle: g('der Mann, ¨-er'),
            hyphenOnly: g('der Mann, -er'),
            lower: g('der mann, -̈er'),
            wrong: g('der Man'),
            display: mann.de, plural: mann.pluralFull
          };
        }""")
        print("grading:", res)
        assert res["dotted"]["ok"] and "复数标注也写对了" in res["dotted"]["note"]
        # 看中文写德语页面截图（卡片上是带点的横杠按钮）
        await page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "deyu_shots", "plural_dots_ui.png"))
        # 验证 Alt+2 在 a/o/u 后面能直接变 ä/ö/ü
        await inp.fill("Man")
        await page.keyboard.press("Alt+2")
        print("Alt+2 after 'Man' ->", repr(await inp.input_value()))
        # 墨墨卡片显示 pluralRaw 视觉
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(200)
        await page.evaluate("""() => { DEYU.state.settings.dailyLearn = 1; DEYU.state.settings.scope='u1'; DEYU.save(); }""")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(250)
        # 直接看 Mann 数据在页面里的渲染文本
        txt = await page.evaluate("DEYU.byId['u1-11'] ? DEYU.byId['u1-11'].de : 'n/a'")
        print("Mann data de:", repr(txt))
        print("ERRORS:", errs[:5])
        await b.close()


asyncio.run(main())
