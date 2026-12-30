# -*- coding: utf-8 -*-
# ⭐ 加星收藏 + 双错题本 + 听写错词排到本单元末尾
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def cur_q(page):
    return await page.evaluate("(() => { const st=App.practice; if(!st) return null; const q=st.qs[st.idx]; const w=DEYU.byId[q.wordId]; return { wordId:q.wordId, mode:q.mode, answer:w.answer, zh:w.zh }; })()")


async def answer_practice(page, ok=True):
    q = await cur_q(page)
    if ok:
        val = q["zh"] if q["mode"] == "listen-zh" else q["answer"]
        await page.fill("#practice-input", val)
    else:
        await page.fill("#practice-input", "xxx")
    await page.click('[data-action="check-practice"]')
    await page.wait_for_timeout(30)
    await page.click('[data-action="next-practice"]')
    await page.wait_for_timeout(30)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        page = await (await b.new_context(viewport={"width": 1440, "height": 960})).new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")

        print("== 1. 听写错词排到本单元末尾（不拖到整场最后） ==")
        await page.evaluate("""() => {
          const S = DEYU.state;
          S.settings.dailyPractice = 59; S.settings.mode = 'listen-de'; S.settings.practicePos = 'u2-01';
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        qs0 = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(len(qs0) == 59 and qs0[0] == "u2-01" and qs0[38] == "u2-39" and qs0[39] == "u3-01", "59 题 = 预备二 39 + 预备三 20")
        # 第 1 题（预备二 u2-01）答错 → 应插到预备二第 39 题后面（下标 39），预备三前面
        await answer_practice(page, ok=False)
        qs1 = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(len(qs1) == 60 and qs1[39] == "u2-01" and qs1[40] == "u3-01", "预备二错的 u2-01 插在预备二最后（u2-39 后）而不是整场 59 题最后")
        # 继续把预备二剩下 38 个词答对
        for _ in range(38):
            await answer_practice(page, ok=True)
        q39 = await cur_q(page)
        check(q39["wordId"] == "u2-01", "预备二另外 38 词答完 → 马上回练刚才错的 u2-01（还没进预备三）")
        await answer_practice(page, ok=True)   # 欠 2 次
        await page.wait_for_timeout(80)
        q40 = await cur_q(page)
        check(q40["wordId"] == "u2-01", "还欠 2 次正确 → 紧接着再练 u2-01（本单元没别的题了）")
        await answer_practice(page, ok=True)   # 欠 1 次
        await page.wait_for_timeout(80)
        q41 = await cur_q(page)
        check(q41["wordId"] == "u2-01", "还欠 1 次正确 → 继续再练 u2-01")
        idx_now = await page.evaluate("App.practice.idx")
        qs2 = await page.evaluate("App.practice.qs.slice(%d, %d).map(q => q.wordId)" % (idx_now + 1, idx_now + 3))
        check(qs2 == ["u3-01", "u3-02"], "再答一次就进预备三：" + str(qs2))
        await answer_practice(page, ok=True)   # 欠账清零
        await page.wait_for_timeout(100)
        pd = await page.evaluate("DEYU.practiceToday()")
        nxt = await cur_q(page)
        check(pd["done"] == 39 and nxt["wordId"] == "u3-01", "42 次作答后进度 39/59，进入预备三第 1 题")

        print("== 2. 墨墨背词卡片加星 + 叮铃流星音效 + 不加星不进错题本 ==")
        await page.evaluate("localStorage.clear()")
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(300)
        w0 = await page.evaluate("App.memo.queue[App.memo.idx]")
        check(await page.locator(".memo-card-shell .star-btn.star-card").count() == 1, "墨墨背词卡片上有星星按钮")
        await page.evaluate("(() => { const o = AudioMgr.playBuzz; AudioMgr.playBuzz = function () { window.__buzz = (window.__buzz || 0) + 1; return o ? o.apply(this, arguments) : true; }; })()")
        await page.click(".memo-card-shell .star-btn.star-card")
        await page.wait_for_timeout(200)
        st1 = await page.evaluate("({ star: Object.keys(DEYU.state.starMemo), buzz: window.__buzz || 0, flipped: App.memo.flipped })")
        check(st1["star"] == [w0] and st1["buzz"] == 1, "点星 → 进墨墨背词错题本 + 播「叮铃」音效：" + str(st1))
        check(st1["flipped"] is False, "点星不会翻卡片")
        check("on" in (await page.locator(".memo-card-shell .star-btn.star-card").get_attribute("class")), "星星点亮")
        await page.screenshot(path=os.path.join(OUT, "50_memo_star_on.png"))
        # 再点一次取消 → 再点亮（留作错题本测试）
        await page.click(".memo-card-shell .star-btn.star-card"); await page.wait_for_timeout(150)
        st2 = await page.evaluate("({ star: Object.keys(DEYU.state.starMemo), buzz: window.__buzz || 0 })")
        check(st2["star"] == [] and st2["buzz"] == 1, "再点一次取消星标（取消不响）")
        await page.click(".memo-card-shell .star-btn.star-card"); await page.wait_for_timeout(150)
        # 下一张卡：点「忘记」→ 不应自动进错题本
        await page.click(".memo-card"); await page.wait_for_timeout(150)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(200)
        w1 = await page.evaluate("App.memo.queue[App.memo.idx]")
        await page.click(".memo-card"); await page.wait_for_timeout(150)
        await page.click('[data-action="rate-word"][data-val="forget"]'); await page.wait_for_timeout(200)
        st3 = await page.evaluate("({ star: Object.keys(DEYU.state.starMemo), legacyWrong: Object.keys(DEYU.state.wrongVocab || {}) })")
        check(st3["star"] == [w0] and w1 not in st3["star"], "背词点「忘记」不会自动进错题本（只有加星的 " + w0 + " 在）")
        check(st3["legacyWrong"] == [], "旧版自动收词 wrongVocab 已弃用为空")

        print("== 3. 错题本分三类：墨墨背词 / 听写练习 / 语法 ==")
        await page.goto(BASE + "wrong", wait_until="networkidle")
        await page.wait_for_timeout(300)
        body = await page.locator("main").inner_text()
        check("墨墨背词错题本" in body and "听写练习错题本" in body and "语法 13 章错题本" in body and "模拟考试题错题本" in body, "错题本四个分类标签都在")
        tabs = await page.locator(".seg-btn").all_inner_texts()
        print("   tabs:", [t.replace("\n", " ") for t in tabs])
        check("墨墨背词错题本" in await page.locator(".seg-btn.on").inner_text(), "默认打开墨墨背词错题本")
        rowtxt = await page.locator(".wrong-list .wrong-row").first.inner_text()
        wz = await page.evaluate("(id) => DEYU.byId[id].de", w0)
        check(wz in rowtxt and "加星" in rowtxt, "墨墨错题本列出加星的词：" + wz)
        await page.screenshot(path=os.path.join(OUT, "51_wrong_memo_tab.png"), full_page=True)
        # 重练：墨墨卡片 → 认识 → 移出
        await page.click('.wrong-toolbar [data-action="start-star-memo"]')
        await page.wait_for_timeout(300)
        mk = await page.evaluate("({ kind: App.memo && App.memo.kind, queue: App.memo && App.memo.queue })")
        check(mk["kind"] == "star" and mk["queue"] == [w0], "重练墨墨错词 → 用墨墨背词卡片（kind=star，队列=加星的词）")
        await page.click(".memo-card"); await page.wait_for_timeout(150)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        star_after = await page.evaluate("Object.keys(DEYU.state.starMemo)")
        check(star_after == [], "重练点「认识」（欠账清零）→ 移出墨墨背词错题本")
        sumtxt = await page.locator(".result-wrap").inner_text()
        check("墨墨错题重练完成" in sumtxt and "回到错题本" in sumtxt, "重练结算页：墨墨错题重练完成 + 回到错题本")
        await page.click('[data-action="back-to-wrong"]'); await page.wait_for_timeout(250)
        check("#/wrong" in page.url, "回到错题本页面")
        body = await page.locator("main").inner_text()
        check("墨墨背词错题本是空的" in body, "墨墨背词错题本已空")

        print("== 4. 听写卡片加星 + 听写练习错题本重练 ==")
        await page.evaluate("""() => {
          const S = DEYU.state; S.practiceDaily = {}; S.settings.dailyPractice = 5; S.settings.mode = 'listen-de'; S.settings.practicePos = 'u1-01';
          DEYU.save();
        }""")
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        await page.evaluate("window.__buzz = 0")
        await page.click(".quiz-kicker .star-btn.star-inline")
        await page.wait_for_timeout(200)
        pst = await page.evaluate("({ star: Object.keys(DEYU.state.starPractice), buzz: window.__buzz || 0, input: App.practice.input })")
        check(pst["star"] == ["u1-01"] and pst["buzz"] == 1, "听写卡片点星 → 进听写练习错题本 + 播「叮铃」：" + str(pst))
        await page.screenshot(path=os.path.join(OUT, "52_practice_star_on.png"))
        # 第 1 题跳过（已加星），下一题 u1-02 也跳过（未加星）→ 不应自动进错题本
        await page.click('[data-action="skip-practice"]'); await page.wait_for_timeout(120)
        await page.click('[data-action="next-practice"]'); await page.wait_for_timeout(80)
        qn = await cur_q(page)
        check(qn["wordId"] == "u1-02", "跳到下一题 u1-02")
        await page.click('[data-action="skip-practice"]'); await page.wait_for_timeout(120)
        await page.click('[data-action="next-practice"]'); await page.wait_for_timeout(80)
        pst2 = await page.evaluate("Object.keys(DEYU.state.starPractice)")
        check(qn["wordId"] not in pst2 and pst2 == ["u1-01"], "听写答错 / 跳过不会自动进错题本（只有加星的 u1-01）")
        await page.click('[data-action="close-practice"]'); await page.wait_for_timeout(200)
        await page.goto(BASE + "wrong", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="wrong-tab"][data-val="practice"]')
        await page.wait_for_timeout(200)
        body = await page.locator("main").inner_text()
        check("重练听写练习错词（1）" in body, "听写练习错题本列出加星词并给重练按钮")
        await page.click('.wrong-toolbar [data-action="start-practice-wrong"]')
        await page.wait_for_timeout(300)
        wo = await page.evaluate("({ wrongOnly: App.practice && App.practice.wrongOnly, ids: App.practice && App.practice.qs.map(q=>q.wordId) })")
        check(wo["wrongOnly"] is True and wo["ids"] == ["u1-01"], "重练听写错词 → 只出加星的词")
        await answer_practice(page, ok=True)
        await page.wait_for_timeout(200)
        sumtxt = await page.locator(".result-wrap").inner_text()
        pst3 = await page.evaluate("Object.keys(DEYU.state.starPractice)")
        check(pst3 == [], "重练写对 → 移出听写练习错题本")
        check("听写错题重练完成" in sumtxt and "回到错题本" in sumtxt, "结算页：听写错题重练完成 + 回到错题本")
        await page.click('[data-action="back-to-wrong"]'); await page.wait_for_timeout(250)
        body = await page.locator("main").inner_text()
        check("听写练习错题本是空的" in body, "回到错题本：听写练习错题本已空")

        print("== 5. 错题本手动移出 / 清空 ==")
        await page.evaluate("""() => {
          DEYU.setStar('memo', 'u1-01', true); DEYU.setStar('memo', 'u2-03', true);
          DEYU.setStar('practice', 'u3-02', true);
        }""")
        await page.click('[data-action="wrong-tab"][data-val="memo"]'); await page.wait_for_timeout(200)
        check(await page.locator(".wrong-list .wrong-row").count() == 2, "墨墨错题本 2 个词")
        await page.click('.wrong-list [data-action="remove-star"][data-id="u1-01"]'); await page.wait_for_timeout(200)
        check(await page.evaluate("Object.keys(DEYU.state.starMemo)") == ["u2-03"], "点垃圾桶移出单个词")
        await page.click('[data-action="clear-star"][data-kind="memo"]'); await page.wait_for_timeout(150)
        await page.click('[data-action="modal-ok"]'); await page.wait_for_timeout(200)
        check(await page.evaluate("Object.keys(DEYU.state.starMemo)") == [], "「清空」清掉墨墨错题本")
        check(await page.evaluate("Object.keys(DEYU.state.starPractice)") == ["u3-02"], "清空墨墨不影响听写错题本")
        await page.screenshot(path=os.path.join(OUT, "53_wrong_empty_memo.png"), full_page=True)

        print("== 6. 语法 13 章练习题加星 → 语法 13 章错题本 ==")
        await page.evaluate("""() => {
          const S = DEYU.state;
          S.settings.grammarCount = 2; S.starGrammar = {}; S.wrongGrammar = {};
          DEYU.save();
        }""")
        await page.goto(BASE + "grammar/g01", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="start-g-quiz"]')
        await page.wait_for_timeout(300)
        gq0 = await page.evaluate("({ id: App.gQuiz.questions[0].id, type: App.gQuiz.questions[0].type, a: App.gQuiz.questions[0].a })")
        check(await page.locator(".quiz-kicker .star-btn.star-inline[data-kind='grammar']").count() == 1, "语法练习题卡上有星星按钮")
        await page.evaluate("window.__buzz = 0")
        await page.click(".quiz-kicker .star-btn.star-inline")
        await page.wait_for_timeout(200)
        gs = await page.evaluate("({ star: Object.keys(DEYU.state.starGrammar), buzz: window.__buzz || 0 })")
        check(gs["star"] == [gq0["id"]] and gs["buzz"] == 1, "点星 → 进语法 13 章错题本 + 播「叮铃」：" + str(gs))
        check("on" in (await page.locator(".quiz-kicker .star-btn.star-inline").get_attribute("class")), "星星点亮")
        await page.screenshot(path=os.path.join(OUT, "56_grammar_star_on.png"))
        # 故意答错第 1 题 → 不应自动收录
        if gq0["type"] == "choice":
            wrong_opt = "0" if gq0["a"] != 0 else "1"
            await page.click('[data-action="gq-option"][data-val="%s"]' % wrong_opt)
        else:
            await page.fill("#gq-input", "zzzz")
        await page.click('[data-action="gq-check"]'); await page.wait_for_timeout(120)
        await page.click('[data-action="gq-next"]'); await page.wait_for_timeout(120)
        gq1 = await page.evaluate("({ id: App.gQuiz.questions[1].id, type: App.gQuiz.questions[1].type, a: App.gQuiz.questions[1].a })")
        if gq1["type"] == "choice":
            wrong_opt1 = "0" if gq1["a"] != 0 else "1"
            await page.click('[data-action="gq-option"][data-val="%s"]' % wrong_opt1)
        else:
            await page.fill("#gq-input", "zzzz")
        await page.click('[data-action="gq-check"]'); await page.wait_for_timeout(120)
        fb = await page.locator(".feedback").inner_text()
        check("已自动收进「语法 13 章错题本」" in fb, "语法答错当场提示：已自动收进错题本")
        # 答错后：除了「下一题」还有「重做」小按钮
        check(await page.locator('.quiz-actions [data-action="gq-redo"]').count() == 1, "答错后反馈下方出现「重做」按钮")
        check(await page.locator('.quiz-actions [data-action="gq-next"]').count() == 1, "「下一题」按钮仍在")
        await page.screenshot(path=os.path.join(OUT, "62_grammar_wrong_redo_btn.png"), full_page=True)
        # 点重做 → 同一题清空重答；答对也照样留在错题本里
        await page.click('[data-action="gq-redo"]'); await page.wait_for_timeout(120)
        rd = await page.evaluate("({ idx: App.gQuiz.idx, checked: App.gQuiz.checked, redo: App.gQuiz.redo, id: App.gQuiz.questions[App.gQuiz.idx].id })")
        check(rd["idx"] == 1 and rd["checked"] is None and rd["redo"] is True and rd["id"] == gq1["id"], "点「重做」→ 还是这道题，清空重答")
        check(await page.locator('.quiz-actions [data-action="gq-redo"]').count() == 0, "重做作答时没有「重做」按钮（没交答案）")
        if gq1["type"] == "choice":
            await page.click('[data-action="gq-option"][data-val="%d"]' % gq1["a"])
        else:
            await page.fill("#gq-input", gq1["a"][0])
        await page.click('[data-action="gq-check"]'); await page.wait_for_timeout(120)
        fb_ok = await page.locator(".feedback").inner_text()
        check("答对了！" in fb_ok and "已移出「语法 13 章错题本」" not in fb_ok, "重做答对 → 显示答对、不提示移出")
        check(await page.locator('.quiz-actions [data-action="gq-redo"]').count() == 0, "答对后不出现「重做」按钮")
        check(gq1["id"] in await page.evaluate("Object.keys(DEYU.state.starGrammar)"), "重做答对后，这题依然留在语法 13 章错题本（该收就收）")
        await page.click('[data-action="gq-next"]'); await page.wait_for_timeout(200)
        stxt = await page.locator(".result-wrap").inner_text()
        check("本章练习完成" in stxt and "错题回顾（2）" in stxt and "重做答对 · 题仍留在语法 13 章错题本里" in stxt, "本章结算页：错题回顾标注重做答对、仍在错题本")
        gs2 = await page.evaluate("Object.keys(DEYU.state.starGrammar).sort()")
        check(gs2 == sorted([gq0["id"], gq1["id"]]), "语法答错自动进错题本（gq0 加星 + gq1 答错自动收）：" + str(gs2))
        check(await page.evaluate("Object.keys(DEYU.state.wrongGrammar || {})") == [], "旧版自动收语法错题已弃用为空")
        await page.goto(BASE + "wrong", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="wrong-tab"][data-val="grammar"]')
        await page.wait_for_timeout(200)
        body = await page.locator("main").inner_text()
        qtext0 = await page.evaluate("DEYU.gQById[%r].q" % gq0["id"])
        check("一键重考全部（2 题）" in body and qtext0 in body, "语法 13 章错题本列出 2 道错题 + 一键重考全部")
        check("重做这题" in body, "每道错题行可点：重做这题")
        await page.screenshot(path=os.path.join(OUT, "57_wrong_grammar_tab.png"), full_page=True)
        # 单题重做：点 gq1 这一行 → 只出这一题，答对移出
        await page.click('.wrong-list [data-action="redo-wrong-grammar"][data-id="%s"]' % gq1["id"])
        await page.wait_for_timeout(300)
        gqone = await page.evaluate("({ ctx: App.gQuiz.context, single: App.gQuiz.single, ids: App.gQuiz.questions.map(q=>q.id) })")
        check(gqone["ctx"] == "wrong" and gqone["single"] is True and gqone["ids"] == [gq1["id"]], "点某一行 = 单独重做这一题")
        if gq1["type"] == "choice":
            await page.click('[data-action="gq-option"][data-val="%d"]' % gq1["a"])
        else:
            await page.fill("#gq-input", gq1["a"][0])
        await page.click('[data-action="gq-check"]'); await page.wait_for_timeout(120)
        fb1 = await page.locator(".feedback").inner_text()
        check("已移出「语法 13 章错题本」" in fb1, "单题重做答对 → 提示已移出错题本")
        await page.click('[data-action="gq-next"]'); await page.wait_for_timeout(200)
        sumtxt = await page.locator(".result-wrap").inner_text()
        check("错题重做完成" in sumtxt and "全对！错的题已移出语法 13 章错题本。" in sumtxt, "单题重做结算页文案")
        check(await page.evaluate("Object.keys(DEYU.state.starGrammar)") == [gq0["id"]], "单题重做答对 → 只移出这一题")
        await page.click('[data-action="gq-close"]'); await page.wait_for_timeout(200)
        # 一键重考全部：把剩下的错题整套喂给你 → 答对移出
        await page.click('.wrong-toolbar [data-action="start-wrong-grammar"]')
        await page.wait_for_timeout(300)
        gqretry = await page.evaluate("({ ctx: App.gQuiz.context, single: App.gQuiz.single, ids: App.gQuiz.questions.map(q=>q.id) })")
        check(gqretry["ctx"] == "wrong" and gqretry["single"] is False and gqretry["ids"] == [gq0["id"]], "一键重考全部 → 把错题本里的题整套依次重做")
        if gq0["type"] == "choice":
            await page.click('[data-action="gq-option"][data-val="%d"]' % gq0["a"])
        else:
            await page.fill("#gq-input", gq0["a"][0])
        await page.click('[data-action="gq-check"]'); await page.wait_for_timeout(120)
        await page.click('[data-action="gq-next"]'); await page.wait_for_timeout(200)
        sumtxt = await page.locator(".result-wrap").inner_text()
        check(await page.evaluate("Object.keys(DEYU.state.starGrammar)") == [], "重练答对 → 移出语法 13 章错题本")
        check("语法错题重练完成" in sumtxt, "语法错题重练结算页")
        await page.click('[data-action="gq-close"]'); await page.wait_for_timeout(200)

        print("== 7. 模拟考试：答错自动进模拟考试错题本 + 单题重做 / 一键重考全部 ==")
        await page.evaluate("""() => {
          const S = DEYU.state;
          S.settings.examType = 'vocab'; S.settings.scope = 'u1'; S.settings.examCount = 3;
          S.starExam = {}; S.exams = [];
          DEYU.save();
        }""")
        await page.goto(BASE + "exam", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="start-exam"]')
        await page.wait_for_timeout(300)
        eqs = await page.evaluate("App.exam.qs.map(q => ({ wordId: q.wordId, mode: q.mode }))")
        check(len(eqs) == 3, "开始 3 题词汇考试")
        for i in range(3):
            await page.fill("#exam-input", "错误" if eqs[i]["mode"] == "listen-zh" else "falsch")
            await page.wait_for_timeout(60)
            if i < 2:
                await page.click('[data-action="exam-next"]')
            else:
                await page.click('[data-action="exam-submit"]')
            await page.wait_for_timeout(180)
        check(await page.locator(".result-wrap .review-row").count() == 3, "交卷：3 道错题回顾")
        check(await page.locator(".review-row .star-btn.review-star").count() == 3, "每道错题旁边都有星星按钮")
        exs = await page.evaluate("({ n: Object.keys(DEYU.state.starExam).length, entries: DEYU.examStarEntries() })")
        check(exs["n"] == 3, "交卷答错自动进模拟考试错题本（3 道）：" + str(exs["n"]))
        check(sorted(e["wordId"] for e in exs["entries"]) == sorted(e["wordId"] for e in eqs), "自动收录的正是这 3 道错题")
        rtxt0 = await page.locator(".result-wrap").inner_text()
        check("已自动收进模拟考试错题本（点 ⭐ 可移出）" in rtxt0, "结果页文案：已自动收进模拟考试错题本")
        # 星星状态：已自动收 → 点亮；点一次移出，再点加回
        check("on" in (await page.locator(".review-row .star-btn.review-star").first.get_attribute("class")), "错题星星已自动点亮")
        await page.screenshot(path=os.path.join(OUT, "58_exam_result_star.png"), full_page=True)
        await page.click(".review-row .star-btn.review-star"); await page.wait_for_timeout(150)
        check(await page.evaluate("Object.keys(DEYU.state.starExam).length") == 2, "点星 → 移出这道题")
        await page.click(".review-row .star-btn.review-star"); await page.wait_for_timeout(150)
        check(await page.evaluate("Object.keys(DEYU.state.starExam).length") == 3, "再点一次星 → 收回来")
        # 再加一道语法错题进模拟考试错题本（混合重考）
        gqid = await page.evaluate("DEYU.gQuestions[0].id")
        await page.evaluate("(qid) => DEYU.setExamStar('g:' + qid, { kind: 'grammar', qid: qid })", gqid)
        await page.goto(BASE + "wrong", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="wrong-tab"][data-val="exam"]'); await page.wait_for_timeout(200)
        body = await page.locator("main").inner_text()
        w0de = await page.evaluate("(id) => DEYU.byId[id].de", eqs[0]["wordId"])
        check("一键重考全部（4 题）" in body and w0de in body, "模拟考试错题本列出 4 道错题（词汇 + 语法）+ 一键重考全部")
        check("重做这题" in body, "每道错题行可点：重做这题")
        await page.screenshot(path=os.path.join(OUT, "59_wrong_exam_tab.png"), full_page=True)
        # 单题重做：点第一行（vocab eqs[0]）→ 考试界面只出这一题
        await page.click('.wrong-list [data-action="redo-wrong-exam"][data-id="v:%s"]' % eqs[0]["wordId"])
        await page.wait_for_timeout(300)
        one = await page.evaluate("({ retryStar: App.exam.retryStar, single: App.exam.single, qs: App.exam.qs.map(q => ({ kind: q.kind, wordId: q.wordId, mode: q.mode })) })")
        check(one["retryStar"] is True and one["single"] is True and len(one["qs"]) == 1 and one["qs"][0]["wordId"] == eqs[0]["wordId"], "点某一行 = 单独重做这一道题")
        q0 = await page.evaluate("(() => { const q = App.exam.qs[0]; const w = DEYU.byId[q.wordId]; return { mode: q.mode, ans: w.answer, zh: w.zh }; })()")
        await page.fill("#exam-input", q0["zh"] if q0["mode"] == "listen-zh" else q0["ans"])
        await page.wait_for_timeout(60)
        await page.click('[data-action="exam-submit"]'); await page.wait_for_timeout(250)
        rtxt1 = await page.locator(".result-wrap").inner_text()
        check("错题重做结束" in rtxt1 and "全对！这道题已移出模拟考试错题本。" in rtxt1, "单题重做结算页文案")
        check(await page.evaluate("Object.keys(DEYU.state.starExam).length") == 3, "单题重做答对 → 只移出这一题（剩 3）")
        check(await page.evaluate("DEYU.state.exams.length") == 1, "重做不写入考试记录")
        await page.click('[data-action="back-to-wrong"]'); await page.wait_for_timeout(250)
        body = await page.locator("main").inner_text()
        check("一键重考全部（3 题）" in body, "回到错题本：剩 3 题")
        # 一键重考全部：把剩下的错题整套喂给你依次重考，答对移出
        await page.click('.wrong-toolbar [data-action="start-exam-star"]')
        await page.wait_for_timeout(300)
        retry = await page.evaluate("({ retryStar: App.exam.retryStar, single: App.exam.single, qs: App.exam.qs.map(q => ({ kind: q.kind, wordId: q.wordId, qid: q.qid, mode: q.mode })) })")
        check(retry["retryStar"] is True and retry["single"] is False and len(retry["qs"]) == 3 and sorted(q["kind"] for q in retry["qs"]) == ["grammar", "vocab", "vocab"], "一键重考全部 → 考试界面混合重考 3 题")
        for i in range(3):
            q = await page.evaluate("(() => { const q = App.exam.qs[App.exam.idx]; if (q.kind === 'vocab') { const w = DEYU.byId[q.wordId]; return { kind: 'vocab', mode: q.mode, ans: w.answer, zh: w.zh }; } const gq = DEYU.gQById[q.qid]; return { kind: 'grammar', type: gq.type, a: gq.a }; })()")
            if q["kind"] == "vocab":
                await page.fill("#exam-input", q["zh"] if q["mode"] == "listen-zh" else q["ans"])
            elif q["type"] == "choice":
                await page.click('[data-action="exam-option"][data-val="%d"]' % q["a"])
            else:
                await page.fill("#exam-input", q["a"][0])
            await page.wait_for_timeout(60)
            if i < 2:
                await page.click('[data-action="exam-next"]')
            else:
                await page.click('[data-action="exam-submit"]')
            await page.wait_for_timeout(200)
        rtxt = await page.locator(".result-wrap").inner_text()
        check("错题重练结束" in rtxt and "答对即移出模拟考试错题本" in rtxt, "重练结算页：错题重练结束")
        check(await page.evaluate("Object.keys(DEYU.state.starExam)") == [], "重练答对 → 移出模拟考试错题本")
        check(await page.evaluate("DEYU.state.exams.length") == 1, "重练不写入考试记录")
        await page.click('[data-action="back-to-wrong"]'); await page.wait_for_timeout(250)
        body = await page.locator("main").inner_text()
        check("模拟考试错题本是空的" in body, "回到错题本：模拟考试错题本已空")

        print("== 8. 手机 390px：错题本四标签 + 卡片星星不溢出 ==")
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        merrs = []
        mp.on("pageerror", lambda e: merrs.append(str(e)))
        await mp.goto(BASE + "wrong", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw[0] <= sw[1], "错题本移动端无横向溢出：" + str(sw))
        await mp.screenshot(path=os.path.join(OUT, "54_wrong_mobile.png"), full_page=True)
        await mp.goto(BASE + "memorize", wait_until="networkidle")
        await mp.wait_for_timeout(250)
        await mp.click('[data-action="start-memo"]'); await mp.wait_for_timeout(300)
        sw2 = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw2[0] <= sw2[1], "墨墨卡片页移动端无横向溢出：" + str(sw2))
        await mp.screenshot(path=os.path.join(OUT, "55_memo_star_mobile.png"), full_page=True)

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        check(len(merrs) == 0, "移动端无报错 " + str(merrs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
