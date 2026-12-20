# -*- coding: utf-8 -*-
# 背词卡片「返回上一张」：点错可返回重选一次；只能倒一次不能连倒；进度/欠账/队列都还原
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        page = await (await b.new_context(viewport={"width": 1440, "height": 960})).new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(200)
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("2")
        await inp.press("Enter")
        await page.wait_for_timeout(200)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)

        check(await page.locator(".memo-undo").count() == 0, "刚开始没有「返回上一张」按钮")
        # 第 1 张 u1-01：翻面后点「忘记」（模拟点错，本意是认识）
        await page.keyboard.press("Enter"); await page.wait_for_timeout(80)
        await page.keyboard.press("1"); await page.wait_for_timeout(150)
        p1 = await page.evaluate("DEYU.state.vocab['u1-01']")
        check(p1 and p1["debt"] == 3 and not p1["learned"], "先点「忘记」：u1-01 欠 3 次认识")
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-02", "进入下一张 u1-02")
        check(await page.locator(".memo-undo").count() == 1, "出现「返回上一张」按钮")
        await page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2", "23_undo_button.png"), full_page=True)

        # 点返回 → 回到 u1-01，答案已展开，状态还原
        await page.click('[data-action="undo-memo"]')
        await page.wait_for_timeout(200)
        check(await page.evaluate("App.memo.idx") == 0, "返回到第 1 张（idx=0）")
        check(await page.evaluate("App.memo.queue.slice()") == ["u1-01", "u1-02"], "队列还原：不再是 [u1-01,u1-02,u1-01]")
        check(await page.evaluate("App.memo.flipped") is True, "原卡片已翻面，可直接重新选")
        st1 = await page.evaluate("DEYU.state.vocab && DEYU.state.vocab['u1-01']")
        check(not st1, "进度还原：u1-01 评分记录被撤回（回到未学状态）")
        check(await page.evaluate("DEYU.learnedCount()") == 0, "总进度还原 0")
        check(await page.locator(".memo-undo").count() == 0, "返回过后按钮消失 → 只能倒一次，不能连倒")

        # 重新选「认识」→ 这次正确
        await page.keyboard.press("3")
        await page.wait_for_timeout(150)
        p1 = await page.evaluate("DEYU.state.vocab['u1-01']")
        check(p1["learned"] is True and p1["firstRatingToday"] == "know" and p1["debt"] == 0, "重新选「认识」→ u1-01 完成、首次 7 天后复习")
        check(await page.evaluate("DEYU.mainDoneToday()") == 1, "今日目标完成 1")
        check(await page.locator(".memo-undo").count() == 1, "新的一次评分后，又可以返回这最近一次")
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-02", "进入 u1-02")
        check("已完成 1 / 2" in await page.locator(".session-count").inner_text(), "进度显示 1 / 2")

        # 第 2 张：认识完成整个会话 → 结算页也有返回
        await page.keyboard.press("Enter"); await page.wait_for_timeout(80)
        await page.keyboard.press("Enter"); await page.wait_for_timeout(200)
        check(await page.locator(".result-wrap").count() == 1, "第 2 张背完出结算页")
        check(await page.locator('.result-wrap [data-action="undo-memo"]').count() == 1, "结算页也有「返回上一张重选」")
        await page.click('.result-wrap [data-action="undo-memo"]')
        await page.wait_for_timeout(200)
        check(await page.locator(".result-wrap").count() == 0 and await page.evaluate("App.memo.idx") == 1, "从结算页返回第 2 张")
        p2 = await page.evaluate("DEYU.state.vocab['u1-02']")
        check(not p2, "第 2 张的评分已撤回")
        check(await page.evaluate("DEYU.mainDoneToday()") == 1, "今日目标回到 1 / 2")
        check(await page.locator(".memo-undo").count() == 0, "再次返回后不能连倒（倒退按钮消失）")
        # 重新选认识 → 完成
        await page.keyboard.press("Enter"); await page.wait_for_timeout(200)
        check(await page.locator(".result-wrap").count() == 1, "重新选认识后完成结算")
        check(await page.evaluate("DEYU.learnedCount()") == 2 and await page.evaluate("DEYU.mainDoneToday()") == 2, "总进度 2、今日目标 2 / 2")

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
