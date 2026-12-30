# -*- coding: utf-8 -*-
# 语法章节练习：进度显示 + 今天做过的今天不再出 + 没练过的先出 + 明天重新可出
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def answer_all_gq(page, max_steps=220):
    for _ in range(max_steps):
        if await page.locator(".result-wrap").count():
            return True
        q = await page.evaluate("App.gQuiz.questions[App.gQuiz.idx]")
        if q["type"] == "choice":
            await page.click('[data-action="gq-option"][data-val="%d"]' % q["a"])
        else:
            await page.fill("#gq-input", q["a"][0])
        await page.wait_for_timeout(35)
        await page.click('[data-action="gq-check"]')
        await page.wait_for_timeout(50)
        await page.click('[data-action="gq-next"]')
        await page.wait_for_timeout(50)
    return await page.locator(".result-wrap").count() > 0


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        page = await (await b.new_context(viewport={"width": 1440, "height": 960})).new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "grammar/g02", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        bank = await page.evaluate("DEYU.gById['g02'].questions.length")
        body = await page.locator("body").inner_text()
        check(("已练过 0 / %d 题 · 今日已练 0 题" % bank) in body, "章节页显示进度：已练过 0 / %d 题 · 今日已练 0 题" % bank)

        print("== 1. 第一次练 20 题 ==")
        inp = page.locator('input[data-setting="grammarCount"]')
        await inp.fill("20"); await inp.press("Enter"); await page.wait_for_timeout(200)
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        A = await page.evaluate("App.gQuiz.questions.map(q => q.id)")
        check(len(A) == 20 and len(set(A)) == 20, "第 1 次 20 题（不重复）")
        ok = await answer_all_gq(page)
        check(ok, "20 题做完出结算")
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check(("已练过 20 / %d 题 · 今日已练 20 题" % bank) in body, "回章节页：进度变成 已练过 20 / %d 题 · 今日已练 20 题" % bank)
        await page.screenshot(path=os.path.join(OUT, "35_grammar_progress.png"), full_page=True)

        print("== 2. 再点开始练习：不会再出刚做过的 20 题 ==")
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        B = await page.evaluate("App.gQuiz.questions.map(q => q.id)")
        check(len(B) == 20, "第 2 次仍是 20 题")
        check(not (set(A) & set(B)), "第 2 次 20 题和今天做过的完全没重复")

        print("== 3. 题量 0（全部）→ 只出今天剩下没做过的 ==")
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)
        inp = page.locator('input[data-setting="grammarCount"]')
        await inp.fill("0"); await inp.press("Enter"); await page.wait_for_timeout(200)
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        C = await page.evaluate("App.gQuiz.questions.map(q => q.id)")
        check(len(C) == bank - 20, "剩余 %d 题（%d - 今天已做完的 20；第 2 次没答题不算做过）" % (len(C), bank))
        check(not (set(C) & set(A)), "剩余题不与今天已做完的重复")
        ok = await answer_all_gq(page)
        check(ok, "剩余 %d 题做完" % len(C))
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check(("已练过 %d / %d 题 · 今日已练 %d 题 · 今天全部练完了，明天再来" % (bank, bank, bank)) in body, "进度 全练完 + 提示今天全部练完了，明天再来")
        await page.screenshot(path=os.path.join(OUT, "36_grammar_all_done.png"), full_page=True)

        print("== 4. 今天全练完后再点：不给题，提示明天再来 ==")
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        check(await page.evaluate("App.gQuiz === null || App.gQuiz === undefined"), "不再开新练习（今天没题可出了）")
        check(await page.locator(".quiz-card").count() == 0, "页面停在章节页")
        toast = await page.locator("#toast").inner_text()
        check("今天已经全部练过了" in toast, "提示：" + toast)

        print("== 5. 模拟明天：又可以有题练 ==")
        await page.evaluate("""() => {
          const S = DEYU.state; const y = DEYU.dayKey(new Date(Date.now() - 86400000));
          Object.keys(S.grammarQ || {}).forEach(k => { S.grammarQ[k].lastDay = y; });
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check(("已练过 %d / %d 题 · 今日已练 0 题" % (bank, bank)) in body and "今天全部练完了" not in body, "第二天：今日已练 0 题，进度仍记着已练过 %d/%d" % (bank, bank))
        inp = page.locator('input[data-setting="grammarCount"]')
        await inp.fill("5"); await inp.press("Enter"); await page.wait_for_timeout(200)
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        Dq = await page.evaluate("App.gQuiz.questions.map(q => q.id)")
        check(len(Dq) == 5, "第二天又能出题：5 题")
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)

        print("== 6. 语法目录卡片显示进度 ==")
        await page.goto(BASE + "grammar", wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check(("已练 %d / %d 题" % (bank, bank)) in body, "目录页 g02 卡片显示 已练 %d / %d 题" % (bank, bank))

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
