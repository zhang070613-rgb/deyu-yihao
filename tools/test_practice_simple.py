# -*- coding: utf-8 -*-
# 听写页简化：只留「练当天」一个按钮；无只练错题；练完当天即收工；错题本题照常可练
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def answer_all_correct(page, max_steps=60):
    for _ in range(max_steps):
        if await page.locator(".result-wrap").count():
            return True
        q = await page.evaluate("App.practice.qs[App.practice.idx]")
        w = await page.evaluate("(id) => { const x = DEYU.byId[id]; return { answer: x.answer, zh: x.zh }; }", q["wordId"])
        val = w["zh"] if q["mode"] == "listen-zh" else w["answer"]
        await page.fill("#practice-input", val)
        await page.wait_for_timeout(50)
        await page.click('[data-action="check-practice"]')
        await page.wait_for_timeout(70)
        await page.click('[data-action="next-practice"]')
        await page.wait_for_timeout(70)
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
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)

        print("== 1. 听写页简洁版：只有一个「练当天」按钮 ==")
        await page.evaluate("DEYU.state.settings.dailyPractice = 5; DEYU.state.settings.scope = 'all'; DEYU.save();")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check("今天还差 5 题" in body, "显示「今天还差 5 题」")
        btns = await page.locator('.practice-go [data-action="start-practice"]').count()
        check(btns == 1 and "练当天（5 题）" in await page.locator('.practice-go [data-action="start-practice"]').inner_text(), "主按钮：「练当天（5 题）」")
        check(await page.locator('[data-action="start-practice-wrong"]').count() == 0, "听写页没有「只练错题」按钮")
        check("只练错题" not in body, "页面文字里没有「只练错题」")
        is_open = await page.locator(".practice-more").get_attribute("open")
        check(is_open is None, "「调整范围 / 题型」默认折叠（页面简洁）")
        await page.screenshot(path=os.path.join(OUT, "32_practice_simple.png"), full_page=True)

        print("== 2. 点「练当天」→ 练完 5 题 → 收工 + 打卡 ==")
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        n = await page.evaluate("App.practice.qs.length")
        check(n == 5, "本轮 5 题（当天剩余量）")
        ok = await answer_all_correct(page)
        check(ok, "5 题全部答完")
        rtxt = await page.locator(".result-wrap").inner_text()
        check("听写完成" in rtxt, "结算页：听写完成")
        check(await page.locator('[data-action="start-practice-wrong"]').count() == 0, "结算页没有「只练错题」按钮")
        check(await page.locator('[data-action="practice-again"]').count() == 0, "结算页没有「再来一组」按钮")
        check(await page.locator('.result-wrap [data-action="practice-check-in"]').count() == 1, "5/5 完成 → 出现打卡按钮")
        await page.screenshot(path=os.path.join(OUT, "33_practice_done_summary.png"), full_page=True)
        await page.click('.result-wrap [data-action="practice-check-in"]')
        await page.wait_for_timeout(350)
        chk = await page.evaluate("DEYU.state.checkins[DEYU.todayKey()]")
        check(chk and chk.get("practice") is True and chk.get("practiceCount") == 5, "打卡成功写入：5 题")

        print("== 3. 练完当天后再回听写页：收工状态，没有练当天按钮 ==")
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check("今日已练完 5 / 5 题，收工！" in body, "显示「今日已练完 5 / 5 题，收工！」")
        check("今日已练完" in body and await page.locator('.practice-go [data-action="start-practice"]').count() == 0, "不再有「练当天」按钮（练完就拉倒）")
        check("今日默写已打卡" in body, "顶部显示今日默写已打卡")
        await page.screenshot(path=os.path.join(OUT, "34_practice_daydone.png"), full_page=True)

        print("== 4. 听写练习错题本（⭐ 加星）单独练仍可用 ==")
        await page.evaluate("""() => {
          const S = DEYU.state;
          S.starPractice = { 'u1-01': Date.now(), 'u1-02': Date.now() };
          DEYU.save();
        }""")
        await page.goto(BASE + "wrong", wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click('[data-action="wrong-tab"][data-val="practice"]')
        await page.wait_for_timeout(200)
        body = await page.locator("body").inner_text()
        check("听写练习错题本" in body and "重练听写练习错词（2）" in body, "错题本页有「听写练习错题本」和「重练听写练习错词（2）」按钮")
        await page.click('.wrong-toolbar [data-action="start-practice-wrong"]')
        await page.wait_for_timeout(250)
        wo = await page.evaluate("App.practice && App.practice.wrongOnly")
        check(wo is True and await page.evaluate("App.practice.qs.length") == 2, "点击进入只练这 2 个加星错题")
        await page.click('[data-action="close-practice"]')
        await page.wait_for_timeout(200)

        print("== 5. 跨单元自动接：目标 22、预备三只有 20 词 → 自动接预备四 2 题 = 22 题 ==")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.evaluate("""() => {
          const S = DEYU.state;
          S.settings.dailyPractice = 22; S.settings.scope = 'u3'; S.settings.mode = 'listen-de'; S.settings.practicePos = null;
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check("今天还差 22 题" in body and "练当天（22 题）" in body, "目标 22、从预备三开始 → 按钮「练当天（22 题）」（不再被单元上限卡成 20 题）")
        check("当前范围只能出" not in body, "不再出现「当前范围只能出 X 题」提示")
        check("现在默写到：预备单元三 · 第 1 / 20 词" in body, "显示「现在默写到：预备单元三 · 第 1 / 20 词」")
        await page.click('.practice-go [data-action="start-practice"]')
        await page.wait_for_timeout(250)
        qs = await page.evaluate("App.practice.qs.map(q => q.wordId)")
        check(len(qs) == 22 and qs[0] == "u3-01" and qs[19] == "u3-20" and qs[20] == "u4-01" and qs[21] == "u4-02", "22 题 = 预备三 20 + 预备四 2 自动接着排")
        ok = await answer_all_correct(page, 80)
        check(ok, "22 题答完")
        rtxt = await page.locator(".result-wrap").inner_text()
        check("今日默写 22 / 22 题" in rtxt and "继续练当天" not in rtxt, "22 题一次练满，不需要手动换范围")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check("今日已练完 22 / 22 题，收工！" in body, "回到听写页显示今日已练完")
        check("现在默写到：预备单元四 · 第 3 / 48 词" in body, "默写进度推进到预备四第 3 词")

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
