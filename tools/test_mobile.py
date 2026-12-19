import asyncio, os
from playwright.async_api import async_playwright

OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")
os.makedirs(OUT, exist_ok=True)
BASE = "http://127.0.0.1:8765/#/"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        # ---------- desktop: clean state ----------
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE, wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 墨墨：选预备一，第一个应是 wer（按教材顺序）
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.click('[data-action="set-scope"][data-val="u1"]')
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(400)
        print("MEMO first bare (u1):", repr(await page.locator(".memo-bare").inner_text()))
        # 跳过几个，找一个名词
        for i in range(8):
            bare = await page.locator(".memo-bare").inner_text()
            await page.click(".memo-card")
            await page.wait_for_timeout(150)
            full = await page.locator(".memo-full").inner_text() if await page.locator(".memo-full").count() else ""
            zh = await page.locator(".memo-zh").inner_text()
            if full.startswith("der ") or full.startswith("die ") or full.startswith("das "):
                print("MEMO noun:", repr(bare), "->", full, "|", zh, "|", await page.locator(".memo-plural").inner_text() if await page.locator(".memo-plural").count() else "")
                await page.screenshot(path=os.path.join(OUT, "memo_noun_back.png"))
                break
            await page.click('[data-action="rate-word"][data-val="know"]')
            await page.wait_for_timeout(200)

        # 语法 g01 完整做完
        await page.goto(BASE + "grammar/g01", wait_until="networkidle")
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(300)
        total = await page.evaluate("App.gQuiz.questions.length")
        for i in range(total):
            q = await page.evaluate("(() => { const q=App.gQuiz.questions[App.gQuiz.idx]; return {type:q.type, a:q.a, q:q.q}; })()")
            if q["type"] == "choice":
                await page.click('[data-action="gq-option"][data-val="%d"]' % q["a"])
                await page.click('[data-action="gq-check"]')
            else:
                await page.fill("#gq-input", q["a"][0])
                await page.click('[data-action="gq-check"]')
            await page.wait_for_timeout(80)
            ok = await page.locator(".feedback.ok").count()
            if not ok:
                print("  grammar wrong at", i, q["q"])
            await page.click('[data-action="gq-next"]')
            await page.wait_for_timeout(80)
        print("GQUIZ done score:", await page.locator(".result-score-line").inner_text())
        print("grammar state:", await page.evaluate("JSON.stringify(DEYU.state.grammar.g01)"))
        await page.screenshot(path=os.path.join(OUT, "grammar_result.png"))
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)

        # ---------- mobile ----------
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        merrs = []
        mp.on("pageerror", lambda e: merrs.append("MOBILE PAGEERROR: " + str(e)))
        await mp.goto(BASE, wait_until="networkidle")
        await mp.evaluate("localStorage.clear()")
        await mp.reload(wait_until="networkidle")
        await mp.wait_for_timeout(300)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("MOBILE home scrollWidth/innerWidth:", sw)
        await mp.screenshot(path=os.path.join(OUT, "m_home.png"), full_page=False)
        await mp.click('.bottomnav a[href="#/memorize"]')
        await mp.wait_for_timeout(400)
        await mp.screenshot(path=os.path.join(OUT, "m_memo_setup.png"), full_page=False)
        await mp.click('[data-action="start-memo"]')
        await mp.wait_for_timeout(400)
        await mp.screenshot(path=os.path.join(OUT, "m_memo_front.png"), full_page=False)
        await mp.click(".memo-card")
        await mp.wait_for_timeout(300)
        await mp.screenshot(path=os.path.join(OUT, "m_memo_back.png"), full_page=False)
        print("MOBILE memo rate buttons:", await mp.locator(".rate-btn").count())
        await mp.click('[data-action="rate-word"][data-val="know"]')
        await mp.wait_for_timeout(200)
        await mp.click('[data-action="close-memo"]')
        await mp.wait_for_timeout(300)
        await mp.screenshot(path=os.path.join(OUT, "m_memo_setup2.png"), full_page=False)
        # mobile practice
        await mp.goto(BASE + "practice", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        await mp.screenshot(path=os.path.join(OUT, "m_practice_setup.png"), full_page=False)
        await mp.click('[data-action="set-practice-mode"][data-val="listen-zh"]')
        await mp.click('[data-action="start-practice"]')
        await mp.wait_for_timeout(500)
        await mp.screenshot(path=os.path.join(OUT, "m_practice_q.png"), full_page=False)
        sw2 = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("MOBILE practice scrollWidth/innerWidth:", sw2)
        # mobile exam
        await mp.goto(BASE + "exam", wait_until="networkidle")
        await mp.click('[data-action="start-exam"]')
        await mp.wait_for_timeout(500)
        await mp.screenshot(path=os.path.join(OUT, "m_exam_q.png"), full_page=False)
        sw3 = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("MOBILE exam scrollWidth/innerWidth:", sw3)
        await mp.click('[data-action="toggle-sheet"]')
        await mp.wait_for_timeout(300)
        await mp.screenshot(path=os.path.join(OUT, "m_exam_sheet.png"), full_page=False)
        # mobile grammar
        await mp.goto(BASE + "grammar/g10", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        await mp.screenshot(path=os.path.join(OUT, "m_grammar.png"), full_page=False)
        sw4 = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("MOBILE grammar scrollWidth/innerWidth:", sw4)

        print("DESKTOP ERRORS:", errs[:10])
        print("MOBILE ERRORS:", merrs[:10])
        await b.close()


asyncio.run(main())
