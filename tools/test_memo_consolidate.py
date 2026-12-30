# -*- coding: utf-8 -*-
# 单元内趁热打铁巩固：模糊/忘记的词排到「本单元最后」，不拖到后面单元去
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def flip_rate(page, val):
    await page.click(".memo-card")
    await page.wait_for_timeout(60)
    await page.click('[data-action="rate-word"][data-val="%s"]' % val)
    await page.wait_for_timeout(90)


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

        # 今日目标 50 = 预备一 45 + 预备二前 5 个（队列跨单元）
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("50")
        await inp.press("Enter")
        await page.wait_for_timeout(200)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        q = await page.evaluate("App.memo.queue.slice()")
        check(len(q) == 50 and q[0] == "u1-01" and q[45] == "u2-01", "队列跨单元：预备一 45 + 预备二 5")
        check(await page.locator(".memo-ctx-kind.retry").count() == 0, "一开始没有「本单元巩固」标记")

        # u1-01 模糊 → 应该插在预备一最后（u1-45 之后、u2-01 之前），不能跑到 u2 后面
        await flip_rate(page, "fuzzy")
        q = await page.evaluate("App.memo.queue.slice()")
        i0 = q.index("u1-01", 1)
        check(q[i0 - 1] == "u1-45" and q[i0 + 1] == "u2-01", "u1-01 排在预备一最后（u1-45 之后、u2-01 之前） idx=%d" % i0)
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-02", "下一张继续 u1-02，不是跳到队尾")

        # 把预备一剩下的 44 个新词全部「认识」背完
        for _ in range(44):
            await flip_rate(page, "know")
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        check(cur == "u1-01", "预备一新词背完 → 下一个就是本单元要巩固的 u1-01，不是预备二")
        ctx = await page.locator(".memo-ctx").inner_text()
        check("预备单元一" in ctx and "本单元巩固" in ctx and "还欠 2 次「认识」" in ctx, "会话顶部标「本单元巩固 · 还欠 2 次认识」：" + ctx.replace("\n", " "))
        await page.screenshot(path=os.path.join(OUT, "12_unit_consolidate.png"), full_page=True)

        # 巩固第 1 次认识 → 欠 1，仍在本单元巩固里紧跟着再现
        await flip_rate(page, "know")
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-01", "巩固中还欠 1 次 → 紧接着再背 u1-01")
        ctx = await page.locator(".memo-ctx").inner_text()
        check("还欠 1 次「认识」" in ctx, "顶部欠账更新为 1 次")
        await flip_rate(page, "know")
        p1 = await page.evaluate("DEYU.state.vocab['u1-01']")
        check(p1["debt"] == 0 and p1["learned"] is True, "u1-01 欠账还清 learned=true")
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        check(cur == "u2-01", "预备一巩固完 → 才进预备二 u2-01")
        ctx = await page.locator(".memo-ctx").inner_text()
        check("预备单元二" in ctx and await page.locator(".memo-ctx-kind.retry").count() == 0, "到预备二后没有巩固标记：" + ctx.replace("\n", " "))
        main_done = await page.evaluate("DEYU.mainDoneToday()")
        check(main_done == 45, "今日目标完成数 45（u1 45 个）")
        check(await page.evaluate("DEYU.learnedCount()") == 45, "总进度 45 / 1100")
        await page.screenshot(path=os.path.join(OUT, "13_after_unit_consolidate.png"), full_page=True)

        # 单元单独背里也一样：模糊词排到本单元最后
        await page.click('[data-action="close-memo"]')
        await page.wait_for_timeout(200)
        await page.click('[data-action="start-unit-memo"][data-val="3"]')
        await page.wait_for_timeout(250)
        await flip_rate(page, "forget")
        q = await page.evaluate("App.memo.queue.slice()")
        check(q[-1] == "u3-01" and q[0] == "u3-01" and q[1] == "u3-02", "单独背预备三：忘记的 u3-01 排到本单元最后（index 19），下一张 u3-02")

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
