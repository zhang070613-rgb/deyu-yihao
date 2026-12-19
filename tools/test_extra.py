import asyncio, os, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960}, accept_downloads=True)
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(BASE, wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 1) 语法错题 → 错题本 → 重练 → 答对后移除
        await page.goto(BASE + "grammar/g02", wait_until="networkidle")
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(300)
        q = await page.evaluate("(() => { const q=App.gQuiz.questions[0]; return {type:q.type, a:q.a, options:q.options}; })()")
        if q["type"] == "choice":
            wrong_idx = 0 if q["a"] != 0 else 1
            await page.click('[data-action="gq-option"][data-val="%d"]' % wrong_idx)
            await page.click('[data-action="gq-check"]')
        else:
            await page.fill("#gq-input", "xxxxx")
            await page.click('[data-action="gq-check"]')
        await page.wait_for_timeout(200)
        print("wrong grammar feedback bad:", await page.locator(".feedback.bad").count(), "| state wrongGrammar:", await page.evaluate("Object.keys(DEYU.state.wrongGrammar).length"))
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)
        await page.goto(BASE + "wrong", wait_until="networkidle")
        await page.click('[data-action="wrong-tab"][data-val="grammar"]')
        await page.wait_for_timeout(200)
        print("wrong grammar rows:", await page.locator(".wrong-row").count())
        await page.screenshot(path=os.path.join(OUT, "wrong_grammar.png"), full_page=True)
        await page.click('[data-action="start-wrong-grammar"]')
        await page.wait_for_timeout(300)
        total = await page.evaluate("App.gQuiz.questions.length")
        for i in range(total):
            g = await page.evaluate("(() => { const q=App.gQuiz.questions[App.gQuiz.idx]; return {type:q.type, a:q.a}; })()")
            if g["type"] == "choice":
                await page.click('[data-action="gq-option"][data-val="%d"]' % g["a"])
                await page.click('[data-action="gq-check"]')
            else:
                await page.fill("#gq-input", g["a"][0])
                await page.click('[data-action="gq-check"]')
            await page.wait_for_timeout(70)
            await page.click('[data-action="gq-next"]')
            await page.wait_for_timeout(70)
        print("wrong grammar practice done:", (await page.locator(".result-score-line").inner_text()).replace("\n", " "), "| remaining wrong:", await page.evaluate("Object.keys(DEYU.state.wrongGrammar).length"))
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(250)
        print("back on wrong page rows:", await page.locator(".wrong-row").count())

        # 2) 词汇错题重练
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.click('[data-action="set-practice-mode"][data-val="listen-zh"]')
        await page.click('[data-action="start-practice"]')
        await page.wait_for_timeout(400)
        await page.click('[data-action="skip-practice"]')
        await page.wait_for_timeout(200)
        print("after skip wrongVocab:", await page.evaluate("Object.keys(DEYU.state.wrongVocab).length"))
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)
        await page.goto(BASE + "wrong", wait_until="networkidle")
        await page.click('[data-action="wrong-tab"][data-val="vocab"]')
        await page.wait_for_timeout(200)
        await page.click('[data-action="start-practice-wrong"]')
        await page.wait_for_timeout(400)
        q = await page.evaluate("(() => { const st=App.practice; const q=st.qs[st.idx]; return {mode:q.mode, w:DEYU.byId[q.wordId]}; })()")
        ans = q["w"]["zhAlts"][0] if q["mode"] == "listen-zh" else q["w"]["answer"]
        if q["mode"] == "listen-zh":
            await page.fill("#practice-input", ans)
        else:
            await page.fill("#practice-input", ans)
        await page.click('[data-action="check-practice"]')
        await page.wait_for_timeout(300)
        print("wrong vocab ok?:", await page.locator(".feedback.ok").count(), "| remaining wrongVocab:", await page.evaluate("Object.keys(DEYU.state.wrongVocab).length"))
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)

        # 3) 导出 / 导入
        await page.goto(BASE + "stats", wait_until="networkidle")
        await page.wait_for_timeout(200)
        async with page.expect_download() as dl_info:
            await page.click('[data-action="export-data"]')
        dl = await dl_info.value
        path = os.path.join(OUT, "backup.json")
        await dl.save_as(path)
        data = json.load(open(path, encoding="utf-8"))
        print("export file keys:", sorted(list(data.keys())), "size:", os.path.getsize(path))
        # 清空后导入
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE + "stats", wait_until="networkidle")
        await page.set_input_files("#import-file", path)
        await page.wait_for_timeout(600)
        restored = await page.evaluate("Object.keys(DEYU.state.vocab).length")
        print("after import vocab:", restored, "| wrong:", await page.evaluate("Object.keys(DEYU.state.wrongVocab).length"))
        await page.screenshot(path=os.path.join(OUT, "stats_after_import.png"), full_page=True)

        print("PAGE ERRORS:", errs[:10])
        await b.close()


asyncio.run(main())
