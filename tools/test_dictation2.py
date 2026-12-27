import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def current(page):
    return await page.evaluate("(() => { const st=App.practice; const q=st.qs[st.idx]; const w=DEYU.byId[q.wordId]; return {key:q.wordId+'|'+q.mode, ans:w.answer, de:w.de, mode:q.mode, debt:st.debt[q.wordId+'|'+q.mode]||0}; })()")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 1) 智能空格判分
        sg = await page.evaluate("""() => {
          const mann = DEYU.words.find(w => w.noun === 'Mann');
          const guten = DEYU.words.find(w => w.de === 'Guten Tag!');
          const wie = DEYU.words.find(w => w.de === "Wie geht's?");
          const t = (w, s) => { const r = DEYU.gradeGerman(w, s); return {ok:r.ok, note:r.note, s}; };
          return {
            derMann: t(mann, 'derMann'), normal: t(mann, 'der Mann'), midSplit: t(mann, 'de r Mann'),
            pluralSpace: t(mann, 'der Mann , -̈er'), pluralNoSpace: t(mann, 'derMann,-̈er'), pluralMid: t(mann, 'der Man n, -̈er'),
            gutenNoSpace: t(guten, 'GutenTag'), gutenMid: t(guten, 'Gu ten Tag'),
            wieNoSpace: t(wie, 'Wiegehts'), wieMid: t(wie, 'Wie geht s')
          };
        }""")
        print("smart space:", sg)
        assert sg["derMann"]["ok"] and sg["normal"]["ok"] and not sg["midSplit"]["ok"] and "空格位置不对" in sg["midSplit"]["note"]
        assert sg["pluralSpace"]["ok"] and sg["pluralNoSpace"]["ok"] and not sg["pluralMid"]["ok"]
        assert sg["gutenNoSpace"]["ok"] and not sg["gutenMid"]["ok"] and sg["wieNoSpace"]["ok"] and not sg["wieMid"]["ok"]

        # 2) 设置顺序：① 选单元 → ② 自定义题数；无固定题量 pills
        txt = await page.locator("main").inner_text()
        i1 = txt.find("① 选择你要默写的单元"); i2 = txt.find("② 自定义你要默写的题数")
        print("setup order ok:", 0 <= i1 < i2, "| count pills:", await page.locator('[data-action="set-practice-count"]').count(), "| custom input:", await page.locator('.num-input[data-setting="practiceCount"]').count())
        assert i1 >= 0 and i2 > i1 and await page.locator('[data-action="set-practice-count"]').count() == 0
        # 自定义本轮题数=3，每日目标=3
        ci = page.locator('.num-input[data-setting="practiceCount"]')
        await ci.fill("3"); await ci.press("Enter"); await page.wait_for_timeout(250)
        di = page.locator('.num-input[data-setting="dailyPractice"]')
        await di.fill("3"); await di.press("Enter"); await page.wait_for_timeout(250)
        print("settings:", await page.evaluate("({cnt:DEYU.state.settings.practiceCount, pd:DEYU.practiceToday()})"))
        print("start btn:", await page.locator('[data-action="start-practice"]').inner_text())
        await page.screenshot(path=os.path.join(OUT, "dictation2_setup.png"), full_page=True)

        await page.click('[data-action="start-practice"]'); await page.wait_for_timeout(350)
        print("session start count:", (await page.locator(".session-count").inner_text()).strip(), "| planTotal:", await page.evaluate("App.practice.planTotal"))
        assert (await page.locator(".session-count").inner_text()).strip() == "已完成 0 / 3"

        # Q1 一次答对 → 完成 1/3
        q1 = await current(page)
        await page.fill("#practice-input", q1["ans"]); await page.keyboard.press("Enter"); await page.wait_for_timeout(250)
        print("Q1 first-try correct ->", (await page.locator(".session-count").inner_text()).strip(), "| practiceToday:", await page.evaluate("DEYU.practiceToday()"))
        await page.keyboard.press("Enter"); await page.wait_for_timeout(220)

        # Q2 答错 → 欠 3，进度不动，排到队尾
        q2 = await current(page)
        await page.fill("#practice-input", "zzzz"); await page.keyboard.press("Enter"); await page.wait_for_timeout(250)
        fb2 = await page.locator(".feedback").inner_text()
        print("Q2 wrong ->", (await page.locator(".session-count").inner_text()).strip(), "| debt:", await page.evaluate("(k => App.practice.debt[k])(%r)" % q2["key"]), "| note has 欠 3 次正确:", "欠 3 次正确" in fb2)
        assert "已完成 1 / 3" in await page.locator(".session-count").inner_text()
        assert await page.evaluate("(k => App.practice.debt[k])(%r)" % q2["key"]) == 3
        await page.keyboard.press("Enter"); await page.wait_for_timeout(220)

        # Q3 跳过 → 欠 3
        q3 = await current(page)
        await page.click('[data-action="skip-practice"]'); await page.wait_for_timeout(220)
        print("Q3 skip -> progress:", (await page.locator(".session-count").inner_text()).strip(), "| debt:", await page.evaluate("(k => App.practice.debt[k])(%r)" % q3["key"]))
        await page.keyboard.press("Enter"); await page.wait_for_timeout(220)

        # 后续：队列里是 Q2 / Q3 轮流补写（每个要写对 3 次）；记录每次补写后的进度
        log = []
        guard = 0
        while guard < 10 and not await page.locator(".result-wrap").count():
            cur = await current(page)
            await page.fill("#practice-input", cur["ans"]); await page.keyboard.press("Enter"); await page.wait_for_timeout(230)
            d = await page.evaluate("(k => App.practice.debt[k])(%r)" % cur["key"])
            fb = await page.locator(".feedback").inner_text() if await page.locator(".feedback").count() else "(summary)"
            log.append((cur["de"], "debt->" + str(d), (await page.locator(".session-count").inner_text()).strip() if await page.locator(".session-count").count() else "DONE", "欠" in fb))
            await page.keyboard.press("Enter"); await page.wait_for_timeout(230)
            guard += 1
        print("repay log:", log)
        pd = await page.evaluate("DEYU.practiceToday()")
        stt = await page.evaluate("({correct:App.practice.correct, attempts:App.practice.attempts, planTotal:App.practice.planTotal, done:Object.keys(App.practice.doneSet).length})")
        print("after finish: practiceToday:", pd, "| state:", stt, "| summary:", (await page.locator(".result-score-line").inner_text()).replace("\n", " "))
        assert pd["done"] == 3 and stt["correct"] == 1 and stt["attempts"] == 9 and stt["done"] == 3
        print("summary has checkin btn:", await page.locator('[data-action="practice-check-in"]').count())
        await page.screenshot(path=os.path.join(OUT, "dictation2_summary.png"), full_page=True)
        print("ERRORS:", errs[:6])
        await b.close()


asyncio.run(main())
