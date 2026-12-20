# -*- coding: utf-8 -*-
# 背词规则完备性测试：
#  - 新词首次反馈：认识→7天后；模糊/忘记→第二天；熟知→永不复习
#  - 到期复习词卡片标「复习词」、新词标「新词」
#  - 到期复习词点模糊/忘记 → 第二天再复习；点认识 → FSRS 拉长间隔
#  - 今日目标自动分配：复习优先 + 剩余给新词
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


async def tag(page):
    return (await page.locator(".memo-card-tag").inner_text()).strip()


async def shift_days(page, days):
    """把所有时间戳和日期往前拨 days 天，模拟过了 days 天。"""
    await page.evaluate("""(days) => {
      const S = DEYU.state; const D = 86400000 * days;
      const yk = DEYU.dayKey(new Date(Date.now() - D));
      Object.keys(S.vocab).forEach(id => {
        const p = S.vocab[id];
        if (!p) return;
        if (typeof p.last === 'number') p.last -= D;
        if (p.fsrs) {
          p.fsrs.due -= D;
          if (p.fsrs.last_review) p.fsrs.last_review -= D;
        }
        p.lastDay = yk; p.firstDay = yk; p.debtDay = yk; p.repeatToday = false;
      });
      S.mainDaily = {}; S.dayDone = {}; S.checkins = {}; S.daily = {};
      DEYU.save();
    }""", days)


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

        print("== 第 1 天：背 5 个新词（3 认识、1 模糊、1 忘记）+ 1 个熟知 ==")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("6")
        await inp.press("Enter")
        await page.wait_for_timeout(200)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        check(await tag(page) == "新词", "新词卡片左上角标「新词」")
        await page.screenshot(path=os.path.join(OUT, "19_new_card_tag.png"), full_page=True)
        plan = {"u1-01": "know", "u1-02": "know", "u1-03": "know", "u1-04": "fuzzy", "u1-05": "forget", "u1-06": "suspend"}
        rated = set()
        for _ in range(50):
            if await page.locator(".result-wrap").count():
                break
            cur = await page.evaluate("App.memo.queue[App.memo.idx]")
            val = plan[cur] if cur not in rated else "know"
            rated.add(cur)
            if val == "suspend":
                await page.click(".memo-card"); await page.wait_for_timeout(60)
                await page.click(".rate-suspend"); await page.wait_for_timeout(150)
                await page.click('[data-action="modal-ok"]'); await page.wait_for_timeout(150)
            else:
                await flip_rate(page, val)
        check(await page.locator(".result-wrap").count() == 1, "6 个词全部背完出结算页")
        rtxt = await page.locator(".result-wrap").inner_text()
        check("本次完成：复习 0 个 + 新词 6 个" in rtxt, "结算写明：本次完成 复习 0 + 新词 6")
        st = await page.evaluate("""() => {
          const m = {};
          DEYU.words.slice(0,6).forEach(w => { const p = DEYU.state.vocab[w.id]; m[w.id] = { first: p.firstRatingToday, due: p.fsrs.due, days: p.fsrs.scheduled_days, reps: p.fsrs.reps, susp: p.suspended }; });
          const n4 = new Date(); n4.setHours(4,0,0,0); if (n4.getTime() <= Date.now()) n4.setDate(n4.getDate()+1);
          return { m, next4: n4.getTime() };
        }""")
        for wid in ["u1-01", "u1-02", "u1-03"]:
            d = abs(st["m"][wid]["due"] - (st["next4"] + 6 * 86400000)) < 3000
            check(st["m"][wid]["first"] == "know" and d and st["m"][wid]["days"] == 7, "%s 认识 → 7 天后复习" % wid)
        for wid in ["u1-04", "u1-05"]:
            d = abs(st["m"][wid]["due"] - st["next4"]) < 3000
            check(st["m"][wid]["first"] in ("fuzzy", "forget") and d and st["m"][wid]["days"] == 1, "%s %s → 第二天复习" % (wid, st["m"][wid]["first"]))
        check(st["m"]["u1-06"]["susp"] is True, "u1-06 熟知 → 永不复习")

        print("== 第 2 天：昨天模糊/忘记的 2 个作为复习词出现；目标 5 → 复习 2 + 新词 3 ==")
        await shift_days(page, 1)
        await page.evaluate("DEYU.state.settings.dailyLearn = 5; DEYU.save();")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)
        body = await page.locator("body").inner_text()
        check("复习 2" in body and "新词 3" in body and "共 5 词 · 目标 5 词/天" in body, "今日分配：复习 2 + 新词 3，共 5 词 · 目标 5 词/天")
        check(await page.evaluate("DEYU.planToday().dueReview.join(',')") == "u1-04,u1-05", "到期复习只有 u1-04、u1-05（昨天模糊/忘记的；认识的要 7 天后、熟知永不）")
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        q = await page.evaluate("App.memo.queue.slice()")
        check(q == ["u1-04", "u1-05", "u1-07", "u1-08", "u1-09"], "队列 = 复习 2 个在前 + 新词 3 个在后：" + str(q))
        check(await tag(page) == "复习词", "到期复习词卡片标「复习词」")
        await page.screenshot(path=os.path.join(OUT, "20_review_card_tag.png"), full_page=True)

        # u1-04 复习点模糊 → 欠 2 次认识；u1-05 复习点认识；然后新词 3 个认识
        await flip_rate(page, "fuzzy")        # u1-04 模糊（欠2，会排到本单元最后）
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-05", "u1-04 模糊后排到本单元最后，下一张 u1-05")
        check(await tag(page) == "复习词", "u1-05 也是复习词标记")
        await flip_rate(page, "know")          # u1-05 复习认识
        # 下一张 u1-07 新词
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        check(cur == "u1-07" and await tag(page) == "新词", "复习完 2 个 → 新词 u1-07，卡片标「新词」")
        await flip_rate(page, "know")          # u1-07
        await flip_rate(page, "know")          # u1-08
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        check(cur == "u1-09" and await tag(page) == "新词", "接着新词 u1-09（标「新词」）")
        await flip_rate(page, "know")          # u1-09
        # 本单元新词背完 → 巩固还欠账的 u1-04（单元内趁热）
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        check(cur == "u1-04" and await tag(page) == "复习词", "本单元背完 → 巩固还欠账的 u1-04（复习词标记）")
        await flip_rate(page, "know")          # u1-04 欠 2->1
        await flip_rate(page, "know")          # u1-04 欠 1->0 完成（今天第一次反馈=模糊 → 明天再复习）
        check(await page.locator(".result-wrap").count() == 1, "第 2 天 5 个词背完出结算")
        rtxt = await page.locator(".result-wrap").inner_text()
        check("本次完成：复习 2 个 + 新词 3 个" in rtxt, "结算写明：本次完成 复习 2 + 新词 3")
        await page.screenshot(path=os.path.join(OUT, "21_day2_summary.png"), full_page=True)

        d2 = await page.evaluate("""() => {
          const out = {};
          ["u1-04","u1-05","u1-07"].forEach(id => { const p = DEYU.state.vocab[id]; out[id] = { due: p.fsrs.due, days: p.fsrs.scheduled_days, reps: p.fsrs.reps }; });
          const n4 = new Date(); n4.setHours(4,0,0,0); if (n4.getTime() <= Date.now()) n4.setDate(n4.getDate()+1);
          return { out, next4: n4.getTime() };
        }""")
        print("  day2 due:", d2["out"])
        check(abs(d2["out"]["u1-04"]["due"] - d2["next4"]) < 3000 and d2["out"]["u1-04"]["days"] == 1, "复习词 u1-04 今天点了模糊 → 明天再复习")
        check(d2["out"]["u1-05"]["days"] > 1, "复习词 u1-05 点认识 → FSRS 拉长间隔（%s 天）" % d2["out"]["u1-05"]["days"])
        check(d2["out"]["u1-07"]["days"] == 7, "新词 u1-07 认识 → 7 天后")
        await page.click('[data-action="close-memo"]')
        await page.wait_for_timeout(200)
        body = await page.locator("body").inner_text()
        check("复习 0" in body and "新词 0" in body and "共 0 词 · 目标 5 词/天" in body, "今日目标完成：复习 0 + 新词 0（0 / 5 已达成）")

        print("== 第 3 天：昨天复习点模糊的 u1-04 到期复习；昨天认识的 u1-05/新词 u1-07 不到期 ==")
        await shift_days(page, 1)
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)
        due = await page.evaluate("DEYU.planToday().dueReview.join(',')")
        check(due == "u1-04", "第 3 天到期复习只有 u1-04：" + due)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(250)
        check(await tag(page) == "复习词" and await page.evaluate("App.memo.queue[0]") == "u1-04", "第 3 天第 1 张是 u1-04，标「复习词」")
        await page.screenshot(path=os.path.join(OUT, "22_day3_review.png"), full_page=True)

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
