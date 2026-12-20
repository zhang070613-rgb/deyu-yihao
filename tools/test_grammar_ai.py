# -*- coding: utf-8 -*-
# 语法 AI 题库 + 自定义题量测试
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def answer_current(page, correct=True):
    q = await page.evaluate("App.gQuiz.questions[App.gQuiz.idx]")
    if q["type"] == "choice":
        idx = q["a"] if correct else (q["a"] + 1) % 4
        await page.click('[data-action="gq-option"][data-val="%d"]' % idx)
    else:
        val = q["a"][0] if correct else "falschantwort"
        await page.fill("#gq-input", val)
    await page.wait_for_timeout(60)
    await page.click('[data-action="gq-check"]')
    await page.wait_for_timeout(90)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        page = await (await b.new_context(viewport={"width": 1440, "height": 960})).new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "grammar", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)

        print("== 1. 题库规模与数据合法性 ==")
        stats = await page.evaluate("""() => {
          const chs = DEYU.grammar;
          const ids = new Set(); let dup = 0, bad = [], total = 0, aiTotal = 0;
          const counts = [];
          chs.forEach(ch => {
            let ai = 0;
            ch.questions.forEach(q => {
              total++;
              if (q.ai) { ai++; aiTotal++; }
              if (ids.has(q.id)) dup++; else ids.add(q.id);
              if (!q.q || !q.exp) bad.push(q.id + ':empty');
              if (q.type === 'choice') {
                if (!Array.isArray(q.options) || q.options.length !== 4 || new Set(q.options).size !== 4) bad.push(q.id + ':opts');
                if (typeof q.a !== 'number' || q.a < 0 || q.a >= q.options.length) bad.push(q.id + ':a');
              } else if (q.type === 'fill') {
                if (!Array.isArray(q.a) || !q.a.length) bad.push(q.id + ':ans');
                if (q.ai && q.q.indexOf('___') < 0) bad.push(q.id + ':blank');
              } else bad.push(q.id + ':type');
            });
            counts.push({ id: ch.id, total: ch.questions.length, ai: ai });
          });
          return { total, aiTotal, dup, bad: bad.slice(0, 8), badN: bad.length, counts };
        }""")
        print("  per chapter:", stats["counts"])
        check(stats["aiTotal"] >= 400, "AI 题目总数 %d >= 400" % stats["aiTotal"])
        check(all(c["total"] >= 30 for c in stats["counts"]), "每章题库 >= 30 题（最少 %d）" % min(c["total"] for c in stats["counts"]))
        check(stats["dup"] == 0, "题目 id 无重复")
        check(stats["badN"] == 0, "所有题目格式合法（choice 4 唯一选项/答案索引合法；fill 有 ___ 且答案非空；有解析）" + str(stats["bad"]))
        body = await page.locator("body").inner_text()
        check("已练 0 /" in body and "题" in body, "语法目录卡片显示每章进度/题数（已练 0 / N 题）")
        await page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2", "24_grammar_list.png"), full_page=True)

        print("== 2. 章节页：题库数 + 自定义题量 ==")
        await page.goto(BASE + "grammar/g02", wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        bank = await page.evaluate("DEYU.gById['g02'].questions.length")
        check("题库共 " + str(bank) + " 题（AI 按知识点出题）" in body, "章节页显示：题库共 %d 题（AI 按知识点出题）" % bank)
        inp = page.locator('input[data-setting="grammarCount"]')
        check(await inp.count() == 1 and await inp.input_value() == "20", "有自定义题量输入框，默认 20 题")
        await page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2", "25_grammar_detail.png"), full_page=True)

        await inp.fill("7")
        await inp.press("Enter")
        await page.wait_for_timeout(200)
        check("7" == (await page.locator('input[data-setting="grammarCount"]').input_value()), "输入 7 并回车后保存")
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        n = await page.evaluate("App.gQuiz.questions.length")
        check(n == 7, "自定义 7 题 → 本轮正好 7 题")
        cnt = await page.locator(".session-count").inner_text()
        check(cnt.strip() == "1 / 7", "进度显示 1 / 7：" + cnt.strip())
        qids = await page.evaluate("App.gQuiz.questions.map(q => q.id)")
        check(len(set(qids)) == 7, "7 道题不重复")

        print("== 3. 答题流程 + 结算记录 ==")
        # 第 1 题答对，第 2 题答错，其余答对
        await answer_current(page, True)
        check(await page.locator(".feedback.ok").count() == 1, "第 1 题答对出解析")
        for i in range(1, 7):
            await page.click('[data-action="gq-next"]')
            await page.wait_for_timeout(100)
            await answer_current(page, i != 1)
        await page.click('[data-action="gq-next"]')
        await page.wait_for_timeout(250)
        rtxt = await page.locator(".result-wrap").inner_text()
        check("6" in rtxt and "/ 7 题正确" in rtxt, "结算：6 / 7 题正确")
        g = await page.evaluate("DEYU.state.grammar['g02']")
        check(g and g["bestTotal"] == 7, "本章最佳成绩记录为 7 题制")
        await page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2", "26_grammar_summary.png"), full_page=True)
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)

        print("== 4. 0 = 全部题库；超过题库按全题库 ==")
        inp = page.locator('input[data-setting="grammarCount"]')
        await inp.fill("0"); await inp.press("Enter"); await page.wait_for_timeout(200)
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        n0 = await page.evaluate("App.gQuiz.questions.length")
        check(n0 == bank - 7, "题量 0 → 今天剩余没做过的全部 %d 题（题库 %d，今天已做过 7 题不重复出）" % (n0, bank))
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)
        inp = page.locator('input[data-setting="grammarCount"]')
        await inp.fill("999"); await inp.press("Enter"); await page.wait_for_timeout(200)
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(250)
        n9 = await page.evaluate("App.gQuiz.questions.length")
        check(n9 == bank - 7, "题量 999 → 今天剩余 %d 题全练（不重复、不越界）" % n9)
        await page.click('[data-action="gq-close"]')
        await page.wait_for_timeout(200)

        print("== 5. 模拟考试语法卷也能用到新题库 ==")
        await page.goto(BASE + "exam", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="set-exam-type"][data-val="grammar"]')
        await page.wait_for_timeout(150)
        await page.click('[data-action="start-exam"]')
        await page.wait_for_timeout(300)
        check(await page.locator(".session-top").count() == 1, "语法考察开考正常")
        exlen = await page.evaluate("App.exam.qs.length")
        check(exlen > 0, "考卷题目数 %d" % exlen)

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
