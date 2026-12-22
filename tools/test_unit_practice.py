# -*- coding: utf-8 -*-
# 听写页 v2：墨墨同款两栏布局 + 单元单独练（不计入今日默写题量和总进度）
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
          S.settings.dailyPractice = 5; S.settings.mode = 'listen-de'; S.settings.practicePos = 'u2-10';
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)

        print("== 1. 新界面：墨墨同款两栏（左今日默写 hero + 练当天，右单元单独练列表） ==")
        body = await page.locator("main").inner_text()
        check(await page.locator(".memo-layout").count() == 1, "两栏布局 memo-layout 存在")
        hero = await page.locator(".memo-hero-card").inner_text()
        check("今日默写进度" in hero and "0" in hero and "/ 5 题" in hero, "hero 卡显示 今日默写进度 0 / 5 题：" + hero.replace("\n", " ")[:60])
        check("现在默写到：预备单元二 · 第 10 / 39 词" in hero and "题型：听音写词" in hero, "hero 卡显示 现在默写到 + 题型")
        check("今天还差 5 题" in body, "今日任务卡：今天还差 5 题")
        check(await page.locator(".practice-go [data-action='start-practice']").count() == 1, "「练当天」主按钮在")
        check(await page.locator("main .memo-side .mu-card").count() == 6, "右侧 6 个单元卡（单独练）")
        u3card = page.locator('.memo-side .mu-card[data-action="start-unit-practice"][data-val="3"]')
        u3txt = await u3card.inner_text()
        check("预备三" in u3txt and "20 题" in u3txt and "单独练" in u3txt, "单元卡显示 预备三 / 20 题 / 单独练")
        check("预备二" in await page.locator(".memo-side .mu-card.cur").inner_text(), "当前单元（预备二）高亮")
        check("不计入今日题量和总进度" in body, "提示单独练不计入今日题量和总进度")
        await page.screenshot(path=os.path.join(OUT, "70_practice_v2_setup.png"), full_page=True)

        print("== 2. 点单元单独练：只出这个单元的词，标记不计入进度 ==")
        await page.click('.memo-side .mu-card[data-action="start-unit-practice"][data-val="3"]')
        await page.wait_for_timeout(300)
        qs = await page.evaluate("({ ids: App.practice.qs.map(q => q.wordId), unit: App.practice.unitPractice, daily: App.practice.daily, modes: App.practice.qs.map(q => q.mode) })")
        check(qs["unit"] == 3 and qs["daily"] is False, "会话标记 unitPractice=3, 非每日流程")
        check(len(qs["ids"]) == 20 and qs["ids"][0] == "u3-01" and qs["ids"][19] == "u3-20", "20 题 = 预备三全部词（u3-01 → u3-20）")
        check(all(m == "listen-de" for m in qs["modes"]), "按当前题型（听音写词）出题")
        kicker = await page.locator(".quiz-kicker").inner_text()
        check("单独练 · 不计入进度" in kicker and "预备单元三 · 第 1 / 20 词 · 单独练" in kicker, "卡片顶部标「单独练 · 不计入进度」：" + kicker.replace("\n", " "))
        await page.screenshot(path=os.path.join(OUT, "71_practice_v2_unit_card.png"), full_page=True)

        print("== 3. 练完 20 题：单独结算，不动今日题量和总进度 ==")
        ok = await answer_all_correct(page, 40)
        check(ok, "20 题全部答完")
        rtxt = await page.locator(".result-wrap").inner_text()
        check("单独练习完成" in rtxt and "单独练习不计入" in rtxt, "结算页：单独练习完成 + 不计入提示")
        check("再练一遍本单元" in rtxt and "回到听写页" in rtxt, "结算按钮：再练一遍本单元 / 回到听写页")
        st = await page.evaluate("({ pd: DEYU.practiceToday(), pos: DEYU.state.settings.practicePos })")
        check(st["pd"]["done"] == 0, "今日默写题量没变（仍 0 / 5）")
        check(st["pos"] == "u2-10", "总进度位置没变（仍 u2-10）")
        await page.screenshot(path=os.path.join(OUT, "72_practice_v2_unit_summary.png"), full_page=True)

        print("== 4. 再练一遍本单元 → 回到听写页，状态不变 ==")
        await page.click('.result-wrap [data-action="start-unit-practice"][data-val="3"]')
        await page.wait_for_timeout(250)
        check(await page.evaluate("App.practice && App.practice.unitPractice === 3 && App.practice.qs.length === 20"), "再练一遍本单元：重新开 20 题")
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(250)
        body = await page.locator("main").inner_text()
        check("现在默写到：预备单元二 · 第 10 / 39 词" in body, "回听写页：现在默写到 仍是 预备二第 10 词")
        check("练当天（5 题）" in await page.locator('.practice-go [data-action="start-practice"]').inner_text(), "练当天按钮仍「练当天（5 题）」")
        check(await page.evaluate("DEYU.practiceToday().done") == 0, "今日默写进度仍 0 / 5")

        print("== 5. 单独练按当前题型出题（切到 看中文写德语） ==")
        await page.evaluate("DEYU.state.settings.mode = 'zh-de'; DEYU.save();")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('.memo-side .mu-card[data-action="start-unit-practice"][data-val="5"]')
        await page.wait_for_timeout(250)
        m5 = await page.evaluate("({ n: App.practice.qs.length, modes: App.practice.qs.map(q => q.mode), ids: App.practice.qs.map(q=>q.wordId) })")
        check(m5["n"] == 26 and m5["ids"][0] == "u5-01" and all(m == "zh-de" for m in m5["modes"]), "预备五 26 题，全是 看中文写德语")
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)

        print("== 6. 单独练写错：排本单元后面，且不自动进错题本 / 不计今日 ==")
        await page.evaluate("DEYU.state.settings.mode = 'listen-de'; DEYU.save();")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('.memo-side .mu-card[data-action="start-unit-practice"][data-val="3"]')
        await page.wait_for_timeout(250)
        await page.fill("#practice-input", "falsch"); await page.click('[data-action="check-practice"]'); await page.wait_for_timeout(80)
        await page.click('[data-action="next-practice"]'); await page.wait_for_timeout(80)
        qs = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(qs[20] == "u3-01" and qs[19] == "u3-20" and len(qs) == 21, "错的 u3-01 插在预备三最后一题后面（第 20 题后）")
        check(await page.evaluate("Object.keys(DEYU.state.starPractice||{}).length") == 0, "写错不自动进错题本")
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)
        check(await page.evaluate("DEYU.practiceToday().done") == 0, "今日题量仍 0")

        print("== 7. 手机 390px 不溢出 ==")
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        merrs = []
        mp.on("pageerror", lambda e: merrs.append(str(e)))
        await mp.goto(BASE + "practice", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw[0] <= sw[1], "手机听写页无横向溢出：" + str(sw))
        await mp.screenshot(path=os.path.join(OUT, "73_practice_v2_mobile.png"), full_page=True)
        await mp.click('.memo-side .mu-card[data-action="start-unit-practice"][data-val="3"]')
        await mp.wait_for_timeout(300)
        sw2 = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw2[0] <= sw2[1], "手机单独练卡片无横向溢出：" + str(sw2))
        await mp.screenshot(path=os.path.join(OUT, "74_practice_v2_unit_mobile.png"), full_page=True)

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        check(len(merrs) == 0, "移动端无报错 " + str(merrs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
