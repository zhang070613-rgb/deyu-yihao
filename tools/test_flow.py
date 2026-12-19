import asyncio, os, json
from playwright.async_api import async_playwright

OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")
os.makedirs(OUT, exist_ok=True)
BASE = "http://127.0.0.1:8765/#/"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        fails = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE " + m.type + ": " + m.text) if m.type == "error" else None)
        page.on("requestfailed", lambda r: fails.append(r.url))
        await page.goto(BASE, wait_until="networkidle")

        # ---- 墨墨背词 ----
        await page.goto(BASE + "memorize", wait_until="networkidle")
        print("memorize setup title:", await page.locator("h1").inner_text())
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(500)
        bare1 = await page.locator(".memo-bare").inner_text()
        print("MEMO front bare:", repr(bare1))
        await page.screenshot(path=os.path.join(OUT, "memo_front.png"))
        await page.click(".memo-card")
        await page.wait_for_timeout(350)
        full = await page.locator(".memo-full").inner_text() if await page.locator(".memo-full").count() else "(same as bare)"
        print("MEMO revealed:", full, "| zh:", await page.locator(".memo-zh").inner_text())
        await page.screenshot(path=os.path.join(OUT, "memo_back.png"))
        await page.click('[data-action="rate-word"][data-val="know"]')
        await page.wait_for_timeout(300)
        bare2 = await page.locator(".memo-bare").inner_text()
        print("MEMO next bare:", repr(bare2))
        await page.click(".memo-card")
        await page.wait_for_timeout(200)
        await page.click('[data-action="rate-word"][data-val="unknown"]')
        await page.wait_for_timeout(200)
        prog = await page.evaluate("Object.keys(DEYU.state.vocab).length")
        print("vocab progressed:", prog)

        # ---- 听写 ----
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.click('[data-action="set-practice-mode"][data-val="zh-de"]')
        await page.click('[data-action="start-practice"]')
        await page.wait_for_timeout(500)
        q = await page.evaluate("(() => { const st=App.practice; const q=st.qs[st.idx]; return {mode:q.mode, w:DEYU.byId[q.wordId]}; })()")
        print("PRACTICE q:", q["mode"], q["w"]["de"], "|", q["w"]["zh"], "| ans:", q["w"]["answer"])
        await page.screenshot(path=os.path.join(OUT, "practice_q.png"))
        await page.fill("#practice-input", q["w"]["answer"].lower())
        await page.click('[data-action="check-practice"]')
        await page.wait_for_timeout(350)
        print("PRACTICE ok?:", await page.locator(".feedback.ok").count(), "|", (await page.locator(".feedback").inner_text())[:90].replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "practice_ok.png"))
        await page.click('[data-action="next-practice"]')
        await page.wait_for_timeout(350)
        await page.fill("#practice-input", "zzzz")
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(350)
        print("PRACTICE wrong bad?:", await page.locator(".feedback.bad").count(), "| wrongbook:", await page.evaluate("Object.keys(DEYU.state.wrongVocab).length"))
        await page.screenshot(path=os.path.join(OUT, "practice_wrong.png"))
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(250)
        await page.click('[data-action="show-hint"]')
        await page.wait_for_timeout(200)
        print("hint:", await page.locator(".hint-box").inner_text() if await page.locator(".hint-box").count() else "none")
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)

        # ---- 听音写词（自动播放 + 音频按钮）----
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.click('[data-action="set-practice-mode"][data-val="listen-de"]')
        await page.click('[data-action="start-practice"]')
        await page.wait_for_timeout(500)
        print("listen-de orb:", await page.locator(".audio-orb").count())
        await page.screenshot(path=os.path.join(OUT, "practice_listen.png"))
        await page.click(".audio-orb")
        await page.wait_for_timeout(300)
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)

        # ---- 语法 ----
        await page.goto(BASE + "grammar", wait_until="networkidle")
        print("grammar cards:", await page.locator(".g-card").count())
        await page.screenshot(path=os.path.join(OUT, "grammar_list.png"), full_page=True)
        await page.goto(BASE + "grammar/g01", wait_until="networkidle")
        print("grammar detail tables:", await page.locator(".g-table").count(), "examples:", await page.locator(".g-ex").count())
        await page.screenshot(path=os.path.join(OUT, "grammar_detail.png"), full_page=True)
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(400)
        gq = await page.evaluate("(() => { const q=App.gQuiz.questions[0]; return {type:q.type, q:q.q, a:q.a, options:q.options}; })()")
        print("GQUIZ first:", gq["type"], gq["q"], "a=", gq["a"])
        if gq["type"] == "choice":
            await page.click('[data-action="gq-option"][data-val="%d"]' % gq["a"])
            await page.click('[data-action="gq-check"]')
        else:
            await page.fill("#gq-input", gq["a"][0])
            await page.click('[data-action="gq-check"]')
        await page.wait_for_timeout(300)
        print("GQUIZ ok?:", await page.locator(".feedback.ok").count())
        await page.screenshot(path=os.path.join(OUT, "grammar_quiz.png"))
        await page.click('[data-action="gq-next"]')
        await page.wait_for_timeout(250)
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)
        print("back to detail:", await page.locator(".g-hero h1").inner_text())

        # ---- 错题本 ----
        await page.goto(BASE + "wrong", wait_until="networkidle")
        print("wrong rows:", await page.locator(".wrong-row").count())
        await page.screenshot(path=os.path.join(OUT, "wrong.png"), full_page=True)

        # ---- 模拟考试 ----
        await page.goto(BASE + "exam", wait_until="networkidle")
        await page.click('[data-action="start-exam"]')
        await page.wait_for_timeout(600)
        ex = await page.evaluate("(() => { const ex=App.exam; return {n: ex.qs.length, first: ex.qs[0]}; })()")
        print("EXAM total:", ex["n"], "first kind:", ex["first"]["kind"])
        first = ex["first"]
        if first["kind"] == "vocab":
            w = await page.evaluate("DEYU.byId['%s']" % first["wordId"])
            await page.fill("#exam-input", w["answer"])
        else:
            g = await page.evaluate("DEYU.gQById['%s']" % first["qid"])
            if g["type"] == "choice":
                await page.click('[data-action="exam-option"][data-val="%d"]' % g["a"])
            else:
                await page.fill("#exam-input", g["a"][0])
        await page.screenshot(path=os.path.join(OUT, "exam_q.png"))
        await page.click('[data-action="exam-jump"][data-val="2"]')
        await page.wait_for_timeout(250)
        await page.screenshot(path=os.path.join(OUT, "exam_sheet.png"))
        await page.click('.exam-sheet [data-action="exam-submit"]')
        await page.wait_for_timeout(250)
        print("modal visible:", await page.locator(".modal").count())
        await page.screenshot(path=os.path.join(OUT, "exam_modal.png"))
        await page.click('[data-action="modal-ok"]')
        await page.wait_for_timeout(500)
        print("exam result score:", await page.locator(".result-score b").inner_text(), "| wrongs:", await page.locator(".review-list .review-row").count())
        await page.screenshot(path=os.path.join(OUT, "exam_result.png"), full_page=True)

        # ---- 统计 ----
        await page.goto(BASE + "stats", wait_until="networkidle")
        print("stats tiles:", await page.locator(".stat-tile").count(), "exam history rows:", await page.locator(".eh-row").count())
        await page.screenshot(path=os.path.join(OUT, "stats.png"), full_page=True)

        print("ERRORS:", errs[:15])
        print("FAILED REQUESTS:", len(fails), fails[:8])
        await b.close()


asyncio.run(main())
