import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(BASE + "exam", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)

        # 逻辑审计：每个 scope 的语法题都只来自映射章节；题量能补齐
        audit = await page.evaluate("""() => {
          const out = { bad: [], counts: [] };
          for (const scope of ['all','u1','u2','u3','u4','u5','u6']) {
            const allowed = DEYU.getScopeGrammar(scope);
            for (const cnt of [20, 40, 60]) {
              const qs = DEYU.buildExamQuestions(scope, cnt);
              const gs = qs.filter(q => q.kind === 'grammar');
              const vs = qs.filter(q => q.kind === 'vocab');
              const wrongChapter = gs.filter(q => allowed.indexOf(DEYU.gQById[q.qid].chapterId) < 0).map(q => DEYU.gQById[q.qid].chapterId);
              const wrongUnit = scope === 'all' ? [] : vs.filter(q => DEYU.byId[q.wordId].unit !== parseInt(scope.slice(1), 10)).map(q => q.wordId);
              const poolSize = DEYU.getScopeWords(scope).length + DEYU.getScopeGrammarQuestions(scope).length;
              const expectTotal = Math.min(cnt, poolSize);
              if (wrongChapter.length || wrongUnit.length || qs.length !== expectTotal || new Set(qs.map(q=>q.kind==='grammar'?q.qid:q.wordId)).size !== qs.length) out.bad.push({scope, cnt, wrongChapter, wrongUnit, got: qs.length, expectTotal});
              if (cnt === 60) out.counts.push({scope, total: qs.length, grammar: gs.length, vocab: vs.length, allowed});
            }
          }
          return out;
        }""")
        print("audit bad:", audit["bad"])
        for c in audit["counts"]:
            print(" ", c["scope"], "60题 ->", {"total": c["total"], "grammar": c["grammar"], "vocab": c["vocab"]}, "allowed:", c["allowed"])
        assert not audit["bad"]

        # UI：默认全部单元
        t0 = await page.locator(".exam-scope-note").inner_text()
        print("all scope note:", t0.replace("\n", " "))
        assert "13 章全部语法" in t0

        # 选预备一：语法范围应只有 01~05，无 13 代副词
        await page.click('[data-action="set-scope"][data-val="u1"]'); await page.wait_for_timeout(250)
        note = await page.locator(".exam-scope-note").inner_text()
        panel = await page.locator("main .panel").inner_text()
        print("u1 note:", note.replace("\n", " "))
        print("u1 mix line:", [l for l in panel.split("\n") if "语法题（选择" in l])
        print("button:", await page.locator('[data-action="start-exam"]').inner_text())
        assert "预备单元一" in note and "5 个语法点" in note and "01 人称" in note and "05 疑问词" in note and "代副词" not in note
        assert "来自 13 章语法" not in panel and "本单元的 5 个语法点" in panel
        await page.screenshot(path=os.path.join(OUT, "exam_scope_u1.png"), full_page=True)

        # 真开始一场：所有语法题 chapter 必须属于 u1 映射
        await page.click('[data-action="start-exam"]'); await page.wait_for_timeout(400)
        ex = await page.evaluate("""() => {
          const gs = App.exam.qs.filter(q => q.kind === 'grammar').map(q => DEYU.gQById[q.qid].chapterId);
          const vs = App.exam.qs.filter(q => q.kind === 'vocab').map(q => DEYU.byId[q.wordId].unit);
          return {total: App.exam.qs.length, grammarChapters: gs, vocabUnits: [...new Set(vs)]};
        }""")
        print("started u1 exam:", ex)
        assert set(ex["grammarChapters"]).issubset({"g01", "g02", "g03", "g04", "g05"}) and ex["vocabUnits"] == [1]
        await page.click('[data-action="close-exam"]'); await page.wait_for_timeout(250)

        # 选预备四：应出现 06 数字时间命令式 + 10 介词
        await page.click('[data-action="set-scope"][data-val="u4"]'); await page.wait_for_timeout(250)
        note4 = await page.locator(".exam-scope-note").inner_text()
        print("u4 note:", note4.replace("\n", " "))
        assert "06 数字、时间、命令式" in note4 and "10 介词" in note4

        print("ERRORS:", errs[:5])
        await b.close()


asyncio.run(main())
