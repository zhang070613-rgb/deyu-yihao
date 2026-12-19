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

        # 1) 逻辑审计
        audit = await page.evaluate("""() => {
          const res = { bad: [], summary: [] };
          const allowedU1 = DEYU.getScopeGrammar('u1');
          const modes = ['vocab','mixed','grammar'];
          for (const scope of ['all','u1','u2','u3','u4','u5','u6']) for (const type of modes) for (const cnt of [20,40,60]) {
            const qs = DEYU.buildExamQuestions(scope, cnt, type);
            const vs = qs.filter(q => q.kind === 'vocab'), gs = qs.filter(q => q.kind === 'grammar');
            const words = DEYU.getScopeWords(scope);
            const gpool = type === 'grammar' ? DEYU.gQuestions : (type === 'mixed' ? DEYU.getScopeGrammarQuestions(scope) : []);
            const expect = Math.min(cnt, type === 'vocab' ? words.length : (type === 'grammar' ? gpool.length : words.length + gpool.length));
            const bad = [];
            if (qs.length !== expect) bad.push('len ' + qs.length + '!=' + expect);
            if (type === 'vocab' && gs.length !== 0) bad.push('has grammar');
            if (type === 'grammar' && vs.length !== 0) bad.push('has vocab');
            if (type === 'vocab' && vs.some(q => scope !== 'all' && DEYU.byId[q.wordId].unit !== parseInt(scope.slice(1), 10))) bad.push('vocab outside scope');
            if (type === 'grammar' && gs.some(q => gs.length && !DEYU.gQById[q.qid])) bad.push('bad gq');
            if (type === 'mixed' && scope !== 'all' && gs.some(q => allowedU1.indexOf(DEYU.gQById[q.qid].chapterId) < 0) && scope === 'u1') bad.push('u1 grammar out of scope');
            if (new Set(qs.map(q => q.kind === 'grammar' ? q.qid : q.wordId)).size !== qs.length) bad.push('dup');
            if (bad.length) res.bad.push({scope,type,cnt,bad});
            if (cnt === 20 && scope === 'u1') res.summary.push({type, total: qs.length, vocab: vs.length, grammar: gs.length});
          }
          // 语法考察是否覆盖全部 13 章（多次抽题统计）
          const seen = new Set();
          for (let i=0;i<40;i++) DEYU.buildExamQuestions('u1', 60, 'grammar').forEach(q => seen.add(DEYU.gQById[q.qid].chapterId));
          res.grammarChaptersSeen = [...seen].sort();
          // 混合考察 u1 的语法只来自 u1 映射
          const mixedU1 = DEYU.buildExamQuestions('u1', 60, 'mixed');
          res.mixedU1Ok = mixedU1.filter(q=>q.kind==='grammar').every(q => allowedU1.indexOf(DEYU.gQById[q.qid].chapterId) >= 0);
          res.mixedU1Counts = {v: mixedU1.filter(q=>q.kind==='vocab').length, g: mixedU1.filter(q=>q.kind==='grammar').length};
          return res;
        }""")
        print("audit bad:", audit["bad"])
        print("u1 20题 summary:", audit["summary"])
        print("grammar exam covers chapters:", audit["grammarChaptersSeen"])
        print("mixed u1 counts:", audit["mixedU1Counts"], "grammar only from u1:", audit["mixedU1Ok"])
        assert not audit["bad"] and len(audit["grammarChaptersSeen"]) == 13 and audit["mixedU1Ok"]
        s = {x["type"]: x for x in audit["summary"]}
        assert s["vocab"]["vocab"] == 20 and s["vocab"]["grammar"] == 0
        assert s["mixed"]["vocab"] == 10 and s["mixed"]["grammar"] == 10
        assert s["grammar"]["vocab"] == 0 and s["grammar"]["grammar"] == 20

        # 2) UI：三种试卷卡片
        cards = await page.locator(".exam-type-grid .type-card").all_inner_texts()
        print("type cards:", [c.replace("\n", " ")[:30] for c in cards])
        assert len(cards) == 3
        await page.click('[data-action="set-scope"][data-val="u1"]'); await page.wait_for_timeout(200)
        await page.click('[data-action="set-exam-type"][data-val="vocab"]'); await page.wait_for_timeout(250)
        print("VOCAB: scope pills=", await page.locator('.pill-row [data-action="set-scope"]').count(), "| note:", (await page.locator(".exam-scope-note").inner_text()).replace("\n"," "), "| mix:", (await page.locator(".exam-mix").inner_text()).replace("\n"," / "), "| btn:", await page.locator('[data-action="start-exam"]').inner_text())
        await page.screenshot(path=os.path.join(OUT, "exam_type_vocab.png"), full_page=True)
        assert "100%" in await page.locator(".exam-mix").inner_text() and "词汇考察" in await page.locator('[data-action="start-exam"]').inner_text()

        await page.click('[data-action="set-exam-type"][data-val="mixed"]'); await page.wait_for_timeout(250)
        print("MIXED: mix:", (await page.locator(".exam-mix").inner_text()).replace("\n"," / "), "| btn:", await page.locator('[data-action="start-exam"]').inner_text())
        assert "50%" in await page.locator(".exam-mix").inner_text() and "混合考察" in await page.locator('[data-action="start-exam"]').inner_text()
        await page.screenshot(path=os.path.join(OUT, "exam_type_mixed.png"), full_page=True)

        await page.click('[data-action="set-exam-type"][data-val="grammar"]'); await page.wait_for_timeout(250)
        print("GRAMMAR: scope pills=", await page.locator('.pill-row [data-action="set-scope"]').count(), "| note:", (await page.locator(".exam-scope-note").inner_text()).replace("\n"," "), "| mix:", (await page.locator(".exam-mix").inner_text()).replace("\n"," / "), "| btn:", await page.locator('[data-action="start-exam"]').inner_text())
        assert await page.locator('.pill-row [data-action="set-scope"]').count() == 0
        assert "不分单元" in await page.locator(".exam-scope-note").inner_text() and "100%" in await page.locator(".exam-mix").inner_text()
        await page.screenshot(path=os.path.join(OUT, "exam_type_grammar.png"), full_page=True)

        # 3) 真开一场语法考试（此时 scope 还是 u1，应被忽略）
        await page.click('[data-action="start-exam"]'); await page.wait_for_timeout(400)
        ex = await page.evaluate("""() => ({type: App.exam.type, total: App.exam.qs.length, v: App.exam.qs.filter(q=>q.kind==='vocab').length, g: App.exam.qs.filter(q=>q.kind==='grammar').length, chapters: [...new Set(App.exam.qs.map(q=>DEYU.gQById[q.qid].chapterId))].sort()})""")
        print("started grammar exam:", ex, "| runner label:", (await page.locator(".exam-progress-line").inner_text()).replace("\n"," "))
        assert ex["type"] == "grammar" and ex["v"] == 0 and ex["g"] == 20
        await page.click('.exam-sheet [data-action="exam-submit"]'); await page.wait_for_timeout(250)
        await page.click('[data-action="modal-ok"]'); await page.wait_for_timeout(500)
        res_txt = await page.locator(".result-meta").inner_text()
        bds = await page.locator(".breakdown .bd-item").all_inner_texts()
        print("result meta:", res_txt.replace("\n"," "), "| breakdown:", [x.replace("\n"," ") for x in bds])
        assert "语法考察" in res_txt and len(bds) == 1 and "语法题" in bds[0] and "词汇听写" not in " ".join(bds)
        await page.screenshot(path=os.path.join(OUT, "exam_type_grammar_result.png"), full_page=True)

        # 4) 统计页考试记录带试卷类型
        await page.goto(BASE + "stats", wait_until="networkidle")
        await page.wait_for_timeout(250)
        hist = await page.locator(".exam-history").inner_text()
        print("stats history:", hist.replace("\n"," / "))
        assert "语法考察" in hist

        # 5) 移动端
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        await mp.goto(BASE + "exam", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        await mp.screenshot(path=os.path.join(OUT, "exam_type_mobile.png"), full_page=True)
        print("mobile scroll:", sw)

        print("ERRORS:", errs[:6])
        await b.close()


asyncio.run(main())
