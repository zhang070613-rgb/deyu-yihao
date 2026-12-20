# -*- coding: utf-8 -*-
# 首次复习按认识程度安排（认识→7天后、模糊/忘记→第二天）+ 今日目标自动分配（复习 + 新词）
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
os.makedirs(OUT, exist_ok=True)
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


async def flip_rate(page, val):
    await page.click(".memo-card")
    await page.wait_for_timeout(50)
    await page.click('[data-action="rate-word"][data-val="%s"]' % val)
    await page.wait_for_timeout(100)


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

        print("== 1. 今天背 5 个新词：3 个认识、1 个模糊、1 个忘记 ==")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("5")
        await inp.press("Enter")
        await page.wait_for_timeout(200)
        body = await page.locator("body").inner_text()
        check("复习 0" in body and "新词 5" in body, "无到期复习 → 今日分配：复习 0 + 新词 5")
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        plan = {"u1-01": "know", "u1-02": "know", "u1-03": "know", "u1-04": "fuzzy", "u1-05": "forget"}
        rated = set()
        for _ in range(40):
            if await page.locator(".result-wrap").count():
                break
            cur = await page.evaluate("App.memo.queue[App.memo.idx]")
            val = plan[cur] if cur not in rated else "know"
            rated.add(cur)
            await flip_rate(page, val)
        check(await page.locator(".result-wrap").count() == 1, "5 个词全部背完出结算页")
        st = await page.evaluate("""() => {
          const m = {};
          DEYU.words.slice(0,5).forEach(w => { const p = DEYU.state.vocab[w.id]; m[w.id] = { first: p.firstRatingToday, due: p.fsrs.due, days: p.fsrs.scheduled_days, reps: p.fsrs.reps }; });
          const n4 = new Date(); n4.setHours(4,0,0,0); if (n4.getTime() <= Date.now()) n4.setDate(n4.getDate()+1);
          return { m, next4: n4.getTime(), now: Date.now() };
        }""")
        for wid in ["u1-01", "u1-02", "u1-03"]:
            d = abs(st["m"][wid]["due"] - (st["next4"] + 6 * 86400000)) < 3000
            check(st["m"][wid]["first"] == "know" and d and st["m"][wid]["days"] == 7, "%s 认识 → 7 天后复习（%s）" % (wid, st["m"][wid]["days"]))
        for wid in ["u1-04", "u1-05"]:
            d = abs(st["m"][wid]["due"] - st["next4"]) < 3000
            check(st["m"][wid]["first"] in ("fuzzy", "forget") and d and st["m"][wid]["days"] == 1, "%s %s → 第二天复习" % (wid, st["m"][wid]["first"]))
        await page.wait_for_timeout(150)
        await page.screenshot(path=os.path.join(OUT, "14_day1_summary.png"), full_page=True)

        print("== 2. 模拟到第二天：只有昨天模糊/忘记的 2 个到期；目标 5 → 复习 2 + 新词 3 ==")
        await page.evaluate("""() => {
          const S = DEYU.state; const DAY = 86400000;
          const yk = DEYU.dayKey(new Date(Date.now() - DAY));
          Object.keys(S.vocab).forEach(id => {
            const p = S.vocab[id];
            if (!p || !p.fsrs) return;
            p.last -= DAY; p.fsrs.due -= DAY;
            if (p.fsrs.last_review) p.fsrs.last_review -= DAY;
            p.lastDay = yk; p.firstDay = yk; p.debtDay = yk; p.repeatToday = false;
          });
          S.mainDaily = {}; S.dayDone = {}; S.checkins = {}; S.daily = {};
          S.settings.dailyLearn = 5;
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)
        body = await page.locator("body").inner_text()
        check("复习 2" in body and "新词 3" in body and "共 5 词 · 目标 5 词/天" in body, "今日分配：复习 2 + 新词 3，共 5 词 · 目标 5 词/天")
        check("现在背到：预备单元一 · 第 6 / 45 词" in body, "顺序进度 预备一 第 6 词（前 5 个已背）")
        check(await page.evaluate("DEYU.planToday().dueReview.join(',')") == "u1-04,u1-05", "到期复习只有 u1-04、u1-05（认识的 3 个 7 天后再复习）")
        await page.screenshot(path=os.path.join(OUT, "15_day2_setup_plan.png"), full_page=True)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        q = await page.evaluate("App.memo.queue.slice()")
        check(q == ["u1-04", "u1-05", "u1-06", "u1-07", "u1-08"], "队列 = 到期复习 2 个在前 + 新词 3 个在后：" + str(q))
        ctx = await page.locator(".memo-ctx").inner_text()
        check("复习" in ctx and "新词" not in ctx and "第 4 / 45 词" in ctx, "第 1 个是复习词（顶部标「复习」）：" + ctx.replace("\n", " "))
        await page.screenshot(path=os.path.join(OUT, "16_day2_session_review.png"), full_page=True)
        await flip_rate(page, "know")   # u1-04 复习认识
        await flip_rate(page, "know")   # u1-05 复习认识
        ctx = await page.locator(".memo-ctx").inner_text()
        check("新词" in ctx and "第 6 / 45 词" in ctx and "今日目标 2 / 5" in ctx, "复习完 2 个 → 自动接新词 u1-06：" + ctx.replace("\n", " "))
        await page.screenshot(path=os.path.join(OUT, "17_day2_session_new.png"), full_page=True)
        await flip_rate(page, "know")
        check(await page.evaluate("DEYU.mainDoneToday()") == 3, "今日目标完成 3（复习 2 + 新词 1）")
        d2 = await page.evaluate("""() => {
          const p = DEYU.state.vocab['u1-04'];
          return { days: p.fsrs.scheduled_days, reps: p.fsrs.reps };
        }""")
        print("  u1-04 after review:", d2)
        check(d2["reps"] == 2 and d2["days"] > 1, "复习后由 FSRS 接手：u1-04 reps=2、间隔 %s 天 > 1" % d2["days"])
        await page.click('[data-action="close-memo"]')
        await page.wait_for_timeout(200)
        body = await page.locator("body").inner_text()
        check("复习 0" in body and "新词 2" in body, "关掉会话后：今日分配 复习 0 + 新词 2（还差 2 个新词到目标 5）")

        print("== 3. 首页今日分配 ==")
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check("今日分配：复习 0 + 新词 2 个" in body, "首页显示今日分配 复习 0 + 新词 2 个")
        await page.screenshot(path=os.path.join(OUT, "18_home_plan.png"), full_page=True)

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
