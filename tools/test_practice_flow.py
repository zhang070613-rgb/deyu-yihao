# -*- coding: utf-8 -*-
# 听写「按单元顺序连续出题」：范围/题型面板不再折叠；题量跨单元自动接着排（不再有「当前范围只能出 X 题」）；
# 进度位置持久化（像墨墨背词一样按单元顺序往下走、排完一圈从头接）；卡片显示当前位置
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def answer_all_correct(page, max_steps=80):
    for _ in range(max_steps):
        if await page.locator(".result-wrap").count():
            return True
        q = await page.evaluate("App.practice.qs[App.practice.idx]")
        w = await page.evaluate("(id) => { const x = DEYU.byId[id]; return { answer: x.answer, zh: x.zh }; }", q["wordId"])
        val = w["zh"] if q["mode"] == "listen-zh" else w["answer"]
        await page.fill("#practice-input", val)
        await page.wait_for_timeout(30)
        await page.click('[data-action="check-practice"]')
        await page.wait_for_timeout(40)
        await page.click('[data-action="next-practice"]')
        await page.wait_for_timeout(40)
    return await page.locator(".result-wrap").count() > 0


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        page = await (await b.new_context(viewport={"width": 1440, "height": 960})).new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.evaluate("""() => {
          const S = DEYU.state;
          S.settings.dailyPractice = 59; S.settings.scope = 'all'; S.settings.mode = 'listen-de'; S.settings.practicePos = null;
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)

        print("== 1. 首页状态：按单元顺序从上次位置继续（初始 = 预备一第 1 词） ==")
        body = await page.locator("main").inner_text()
        check("今天还差 59 题" in body, "显示「今天还差 59 题」")
        check("现在默写到：预备单元一 · 第 1 / 45 词" in body, "显示「现在默写到：预备单元一 · 第 1 / 45 词」")
        check("当前范围只能出" not in body, "不再有「当前范围只能出 X 题」提示")
        check("练当天（59 题）" in await page.locator('.practice-go [data-action="start-practice"]').inner_text(), "主按钮「练当天（59 题）」")
        check(await page.locator(".practice-more").get_attribute("open") is None, "「调整范围 / 题型」默认折叠")

        print("== 2. 范围 / 题型面板：选了之后保持展开，不再收回 ==")
        await page.click(".practice-more summary")
        await page.wait_for_timeout(150)
        check(await page.locator(".practice-more").get_attribute("open") is not None, "点开后展开")
        await page.click('[data-action="set-practice-scope"][data-val="u2"]')
        await page.wait_for_timeout(200)
        check(await page.locator(".practice-more").get_attribute("open") is not None, "点「预备二」后仍保持展开（不再收回）")
        body = await page.locator("main").inner_text()
        check("现在默写到：预备单元二 · 第 1 / 39 词" in body, "选预备二 → 从预备二第 1 词开始")
        check("练当天（59 题）" in await page.locator('.practice-go [data-action="start-practice"]').inner_text(), "题量 59 > 预备二 39 也不缩水：按钮仍是「练当天（59 题）」")
        check("当前范围只能出" not in body, "没有「当前范围只能出 39 题」提示")
        on_pill = await page.locator('[data-action="set-practice-scope"].on').inner_text()
        check("预备二" in on_pill, "当前单元 pill 高亮在预备二")
        check(await page.locator(".us-chain .us-chain-item.cur").inner_text() == "预备二 39", "单元顺序条高亮预备二 39")
        await page.click('[data-action="set-practice-mode"][data-val="listen-zh"]')
        await page.wait_for_timeout(200)
        check(await page.locator(".practice-more").get_attribute("open") is not None, "切题型后仍保持展开")
        body = await page.locator("main").inner_text()
        check("题型：听音写中文" in body, "题型已切到听音写中文")
        await page.click('[data-action="set-practice-scope"][data-val="u1"]')
        await page.wait_for_timeout(200)
        check(await page.locator(".practice-more").get_attribute("open") is not None, "再点「预备一」仍保持展开")
        await page.click('[data-action="set-practice-mode"][data-val="listen-de"]')
        await page.wait_for_timeout(200)
        body = await page.locator("main").inner_text()
        check("现在默写到：预备单元一 · 第 1 / 45 词" in body, "回到预备一第 1 词")
        check("全部词库 246 题 · 按单元顺序排好" in body, "显示「全部词库 246 题 · 按单元顺序排好」总览")
        check("单词" in body and "全部可默写" in body, "总览数字四格都在")
        await page.screenshot(path=os.path.join(OUT, "40_practice_flow_setup.png"), full_page=True)

        print("== 3. 从预备二开始出 59 题：预备二 39 + 预备三 20 自动接着排 ==")
        await page.click('[data-action="set-practice-scope"][data-val="u2"]')
        await page.wait_for_timeout(200)
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        qs = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(len(qs) == 59, "一次出满 59 题")
        check(qs[0] == "u2-01" and qs[38] == "u2-39", "前 39 题 = 预备二 u2-01 → u2-39")
        check(qs[39] == "u3-01" and qs[58] == "u3-20", "第 40–59 题自动接预备三 u3-01 → u3-20")
        kicker = await page.locator(".quiz-unit").inner_text()
        check("预备单元二 · 第 1 / 39 词 · 今日 0/59" in kicker, "卡片顶部显示当前位置：" + kicker)
        await page.screenshot(path=os.path.join(OUT, "41_practice_flow_card.png"), full_page=True)

        ok = await answer_all_correct(page)
        check(ok, "59 题全部答完")
        rtxt = await page.locator(".result-wrap").inner_text()
        check("听写完成" in rtxt and "今日默写 59 / 59 题" in rtxt, "结算：今日默写 59 / 59 题")
        check("继续练当天" not in rtxt, "当天 59 题一次练满，无需手动换范围")
        pos = await page.evaluate("DEYU.state.settings.practicePos")
        check(pos == "u4-01", "默写进度自动推进到预备四第 1 词（u4-01），实际：" + str(pos))

        print("== 4. 下一次（模拟第二天）：从上次位置继续，卡片/首页都显示当前位置 ==")
        await page.evaluate("""() => {
          const S = DEYU.state; const tk = DEYU.todayKey();
          S.practiceDaily[tk] = { done: 0, correct: 0 };
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("main").inner_text()
        check("现在默写到：预备单元四 · 第 1 / 48 词" in body, "第二天从预备四第 1 词继续（接着上次的位置）")
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        qs2 = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(len(qs2) == 59 and qs2[0] == "u4-01" and qs2[47] == "u4-48" and qs2[48] == "u5-01" and qs2[58] == "u5-11", "预备四 48 + 预备五 11 = 59 题自动接着排")
        await page.evaluate("App.practice.idx = 48; window.dispatchEvent(new Event('hashchange'));")
        await page.wait_for_timeout(150)
        kicker = await page.locator(".quiz-unit").inner_text()
        check("预备单元五 · 第 1 / 26 词" in kicker, "第 49 题卡片显示已进入预备五：" + kicker)
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)
        pos2 = await page.evaluate("DEYU.state.settings.practicePos")
        check(pos2 == "u4-01", "中途退出不跳进度：仍在 u4-01")

        print("== 5. 排到词库末尾自动回到开头（不断出题） ==")
        await page.evaluate("DEYU.jumpPracticePos('u6-60'); DEYU.save();")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(200)
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        qs3 = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(len(qs3) == 59 and qs3[0] == "u6-60" and qs3[8] == "u6-68" and qs3[9] == "u1-01" and qs3[58] == "u2-05", "预备六最后 9 词 → 自动回到预备一接着出，共 59 题")
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(150)

        print("== 6. 错题欠账：答错的词排到队尾，进度仍按顺序推进 ==")
        await page.evaluate("""() => {
          const S = DEYU.state; const tk = DEYU.todayKey();
          S.practiceDaily[tk] = { done: 0, correct: 0 };
          S.settings.dailyPractice = 3; S.settings.mode = 'listen-de';
          DEYU.jumpPracticePos('u1-01');
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(200)
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        qs4 = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(qs4 == ["u1-01", "u1-02", "u1-03"], "3 题 = u1-01, u1-02, u1-03")
        # 第 1 题写错 → 排到队尾
        await page.fill("#practice-input", "xxx"); await page.click('[data-action="check-practice"]'); await page.wait_for_timeout(80)
        await page.click('[data-action="next-practice"]'); await page.wait_for_timeout(80)
        done_one = await page.evaluate("DEYU.practiceToday().done")
        check(done_one == 0, "答错不计进度")
        # 第 2、3 题答对
        for _ in range(2):
            q = await page.evaluate("App.practice.qs[App.practice.idx]")
            w = await page.evaluate("(id) => DEYU.byId[id].answer", q["wordId"])
            await page.fill("#practice-input", w); await page.click('[data-action="check-practice"]'); await page.wait_for_timeout(60)
            await page.click('[data-action="next-practice"]'); await page.wait_for_timeout(60)
        nxt = await page.evaluate("App.practice.qs[App.practice.idx].wordId")
        check(nxt == "u1-01", "答错的 u1-01 排到队尾再现")
        # 把 u1-01 写对两次
        for _ in range(2):
            w = await page.evaluate("DEYU.byId['u1-01'].answer")
            await page.fill("#practice-input", w); await page.click('[data-action="check-practice"]'); await page.wait_for_timeout(60)
            await page.click('[data-action="next-practice"]'); await page.wait_for_timeout(60)
        await page.wait_for_timeout(150)
        check(await page.locator(".result-wrap").count() == 1, "3 题全部完成进入结算")
        pd = await page.evaluate("DEYU.practiceToday()")
        check(pd["done"] == 3, "今日进度 3/3（错题补写两遍后计进度）")
        pos4 = await page.evaluate("DEYU.state.settings.practicePos")
        check(pos4 == "u1-04", "进度推进到 u1-04：" + str(pos4))

        print("== 7. 移动端 390px 不溢出 ==")
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        merrs = []
        mp.on("pageerror", lambda e: merrs.append(str(e)))
        await mp.goto(BASE + "practice", wait_until="networkidle")
        await mp.wait_for_timeout(250)
        await mp.click(".practice-more summary")
        await mp.wait_for_timeout(150)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw[0] <= sw[1], "听写页（展开范围面板）无横向溢出：" + str(sw))
        await mp.screenshot(path=os.path.join(OUT, "42_practice_flow_mobile.png"), full_page=True)
        await mp.click('.practice-go [data-action="start-practice"]')
        await mp.wait_for_timeout(250)
        sw2 = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw2[0] <= sw2[1], "听写卡片页无横向溢出：" + str(sw2))
        await mp.screenshot(path=os.path.join(OUT, "43_practice_flow_card_mobile.png"), full_page=True)

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        check(len(merrs) == 0, "移动端无报错 " + str(merrs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
