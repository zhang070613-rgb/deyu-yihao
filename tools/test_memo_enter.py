# -*- coding: utf-8 -*-
# 墨墨背词键盘：Enter 翻面；翻面后 Enter = 认识；1/2/3/4 仍可用；弹窗打开时快捷键不误触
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
        await inp.fill("3")
        await inp.press("Enter")
        await page.wait_for_timeout(200)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)

        body = await page.locator("body").inner_text()
        check("Enter 或 3 = 认识" in body, "页面提示写明 Enter 或 3 = 认识")

        # Enter 第一次：翻面（不评分）
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(120)
        check(await page.evaluate("App.memo.flipped") is True, "未翻面时按 Enter → 翻面")
        check(await page.evaluate("DEYU.learnedCount()") == 0, "只翻面，不算评分")
        check(await page.locator(".rate-row").count() == 1, "出现 忘记/模糊/认识 按钮")

        # Enter 第二次：= 认识 → 完成
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(150)
        p1 = await page.evaluate("DEYU.state.vocab['u1-01']")
        check(p1["learned"] is True and p1["firstRatingToday"] == "know" and p1["fsrs"].get("scheduled_days") == 7, "翻面后按 Enter = 认识（完成 + 首次 7 天后复习）")
        check("已完成 1 / 3" in await page.locator(".session-count").inner_text(), "进度 1 / 3")
        check(await page.evaluate("App.memo.flipped") is False, "下一张回到未翻面")

        # 第 2 张：空格翻面 → 按 2 = 模糊
        await page.keyboard.press(" ")
        await page.wait_for_timeout(100)
        check(await page.evaluate("App.memo.flipped") is True, "空格仍可翻面")
        await page.keyboard.press("2")
        await page.wait_for_timeout(150)
        p2 = await page.evaluate("DEYU.state.vocab['u1-02']")
        check(p2["firstRatingToday"] == "fuzzy" and p2["debt"] == 2, "数字键 2 仍 = 模糊（欠 2）")

        # 第 3 张：Enter 翻面 → 按 4 打开熟知确认弹窗 → 弹窗打开时按 Enter 不应误判认识
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(100)
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        check(cur == "u1-03", "当前是 u1-03")
        await page.keyboard.press("4")
        await page.wait_for_timeout(150)
        check(await page.locator(".modal").count() == 1, "按 4 打开熟知确认弹窗")
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(150)
        p3 = await page.evaluate("DEYU.state.vocab['u1-03']")
        check(not p3, "弹窗打开时按 Enter 不会在背后误判为认识")
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(120)
        check(await page.locator(".modal").count() == 0, "Esc 关闭弹窗")
        # 关闭弹窗后 Enter = 认识
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(150)
        p3 = await page.evaluate("DEYU.state.vocab['u1-03']")
        check(p3 and p3["firstRatingToday"] == "know", "关闭弹窗后 Enter = 认识")

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
