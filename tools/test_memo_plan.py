# -*- coding: utf-8 -*-
# 今日计划自动分配（复习 + 新词）+ 新词第二天必复习（艾宾浩斯/墨墨式）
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
    await page.wait_for_timeout(60)
    await page.click('[data-action="rate-word"][data-val="%s"]' % val)
    await page.wait_for_timeout(110)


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

        print("== 1. 今天背 5 个新词 → 每个词的第一次复习安排在明天凌晨 4 点 ==")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("5")
        await inp.press("Enter")
        await page.wait_for_timeout(200)
        body = await page.locator("body").inner_text()
        check("复习 0" in body and "新词 5" in body, "无到期复习 → 今日分配：复习 0 + 新词 5")
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        ctx = await page.locator(".memo-ctx").inner_text()
        check("新词" in ctx and "今日目标 0 / 5" in ctx, "新词会话顶部标「新词」：" + ctx.replace("\n", " "))
        for _ in range(5):
            await flip_rate(page, "know")
        dues = await page.evaluate("""() => {
          return DEYU.words.slice(0,5).map(w => {
            const p = DEYU.state.vocab[w.id];
            return { id: w.id, due: p.fsrs.due, days: p.fsrs.scheduled_days, reps: p.fsrs.reps };
          });
        }""")
        print("  dues:", dues[:2])
        all_next_4am = await page.evaluate("""() => {
          const exp = new Date(); exp.setHours(4,0,0,0); if (exp.getTime() <= Date.now()) exp.setDate(exp.getDate()+1);
          return DEYU.words.slice(0,5).every(w => {
            const p = DEYU.state.vocab[w.id];
            return Math.abs(p.fsrs.due - exp.getTime()) < 2000 && p.fsrs.scheduled_days === 1 && p.fsrs.reps === 1;
          });
        }""")
        check(all_next_4am, "5 个新词 fsrs.due 都是「明天凌晨 4:00」、scheduled_days=1、reps=1")
        await page.wait_for_timeout(200)
        await page.screenshot(path=os.path.join(OUT, "14_day1_summary.png"), full_page=True)

        print("== 2. 模拟到第二天：5 个词应全部到期复习，目标 8 → 自动分配 复习5 + 新词3 ==")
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
          S.settings.dailyLearn = 8;
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)
        body = await page.locator("body").inner_text()
        check("复习 5" in body and "新词 3" in body and "共 8 词 · 目标 8 词/天" in body, "今日分配：复习 5 + 新词 3，共 8 词 · 目标 8 词/天")
        check("现在背到：预备单元一 · 第 6 / 45 词" in body, "顺序进度 预备一 第 6 词（前 5 个已背）")
        await page.screenshot(path=os.path.join(OUT, "15_day2_setup_plan.png"), full_page=True)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        q = await page.evaluate("App.memo.queue.slice()")
        check(q[:5] == ["u1-01", "u1-02", "u1-03", "u1-04", "u1-05"] and q[5:] == ["u1-06", "u1-07", "u1-08"], "队列 = 到期复习 5 个在前 + 新词 3 个在后：" + str(q))
        ctx = await page.locator(".memo-ctx").inner_text()
        check("复习" in ctx and "新词" not in ctx, "第 1 个是复习词（顶部标「复习」）：" + ctx.replace("\n", " "))
        await page.screenshot(path=os.path.join(OUT, "16_day2_session_review.png"), full_page=True)
        # 5 个复习词全部认识 → 然后进入新词
        for _ in range(5):
            await flip_rate(page, "know")
        ctx = await page.locator(".memo-ctx").inner_text()
        check("新词" in ctx and "第 6 / 45 词" in ctx and "今日目标 5 / 8" in ctx, "复习完 5 个 → 自动接新词 u1-06：" + ctx.replace("\n", " "))
        await page.screenshot(path=os.path.join(OUT, "17_day2_session_new.png"), full_page=True)
        await flip_rate(page, "know")
        main_done = await page.evaluate("DEYU.mainDoneToday()")
        check(main_done == 6, "今日目标完成 6（复习 5 + 新词 1）")
        # 复习过的 u1-01 下次间隔应 > 1 天（FSRS 接手）
        dues2 = await page.evaluate("""() => {
          const p = DEYU.state.vocab['u1-01'];
          return { days: p.fsrs.scheduled_days, reps: p.fsrs.reps, due: p.fsrs.due, now: Date.now() };
        }""")
        print("  u1-01 after review:", dues2)
        check(dues2["reps"] == 2 and dues2["days"] > 1, "u1-01 复习后由 FSRS 接手：reps=2、间隔 %s 天 > 1" % dues2["days"])
        await page.click('[data-action="close-memo"]')
        await page.wait_for_timeout(200)
        body = await page.locator("body").inner_text()
        check("复习 0" in body and "新词 2" in body, "关掉会话后：今日分配 复习 0 + 新词 2（还差 2 个新词到目标 8）")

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
