# -*- coding: utf-8 -*-
# 墨墨背词 v2 全流程自测：总进度 / 今日目标 / 顺序背 / 单元单独背 / 新欠账规则 / 刷新 / 手机端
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


async def flip_rate(page, val, confirm_suspend=False):
    await page.click(".memo-card")
    await page.wait_for_timeout(80)
    if confirm_suspend:
        await page.click(".rate-suspend")
        await page.wait_for_timeout(150)
        await page.click('[data-action="modal-ok"]')
    else:
        await page.click('[data-action="rate-word"][data-val="%s"]' % val)
    await page.wait_for_timeout(160)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)

        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)

        print("== 1. 初始页面（空进度） ==")
        body = await page.locator("body").inner_text()
        check("0" in body and "/ 1100 词 已背" in body, "总进度显示 0 / 1100 词 已背")
        check("现在背到：预备单元一 · 第 1 / 45 词" in body, "显示现在背到 预备单元一 · 第 1 / 45 词")
        check(await page.locator('[data-action="start-memo"]').count() == 1, "有「开始背」按钮")
        check(await page.locator('[data-action="start-unit-memo"]').count() == 14, "旁边单元列表有 14 个单元")
        check(await page.locator(".memo-rules summary").count() == 1, "规则说明默认折叠")
        await page.screenshot(path=os.path.join(OUT, "01_setup_empty.png"), full_page=True)

        # 设置今日目标 3
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("3")
        await inp.press("Enter")
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check("/ 3 词 · 今日已背" in body and "0" in body, "今日目标改成 3 后显示 0 / 3 词")

        print("== 2. 开始背：顺序 + 单元显示 + 新欠账规则 ==")
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(300)
        ctx_txt = await page.locator(".memo-ctx").inner_text()
        check("预备单元一" in ctx_txt and "第 1 / 45 词" in ctx_txt and "今日目标 0 / 3" in ctx_txt, "会话顶部显示单元+词位+今日目标：" + ctx_txt.replace("\n", " "))
        q = await page.evaluate("App.memo.queue.slice()")
        check(q == ["u1-01", "u1-02", "u1-03"], "主流程队列=单元顺序前 3 个新词 " + str(q))
        await page.screenshot(path=os.path.join(OUT, "02_session_front.png"), full_page=True)

        # 词1：认识 → 直接完成
        await flip_rate(page, "know")
        p1 = await page.evaluate("DEYU.state.vocab['u1-01']")
        check(p1["debt"] == 0 and p1["learned"] is True, "u1-01 认识→直接完成 learned=true")
        check("已完成 1 / 3" in await page.locator(".session-count").inner_text(), "进度 1 / 3")
        # 词2：模糊 → 欠 2
        await flip_rate(page, "fuzzy")
        p2 = await page.evaluate("DEYU.state.vocab['u1-02']")
        check(p2["debt"] == 2 and not p2["learned"], "u1-02 模糊→欠 2 次认识，未完成")
        check("已完成 1 / 3" in await page.locator(".session-count").inner_text(), "模糊后进度不动 1 / 3")
        # 词3：忘记 → 欠 3
        await flip_rate(page, "forget")
        p3 = await page.evaluate("DEYU.state.vocab['u1-03']")
        check(p3["debt"] == 3 and not p3["learned"], "u1-03 忘记→欠 3 次认识，未完成")
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-02", "下一张排回 u1-02")
        # u1-02 认识 x2 → 完成
        await flip_rate(page, "know")
        p2 = await page.evaluate("DEYU.state.vocab['u1-02']")
        check(p2["debt"] == 1 and not p2["learned"], "u1-02 认识①→欠 1")
        # 此时 queue 应是 u1-03 再来
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-03", "下一张 u1-03")
        await flip_rate(page, "know")
        p3 = await page.evaluate("DEYU.state.vocab['u1-03']")
        check(p3["debt"] == 2 and not p3["learned"], "u1-03 认识①→欠 2")
        check(await page.evaluate("App.memo.queue[App.memo.idx]") == "u1-02", "下一张 u1-02")
        await flip_rate(page, "know")
        p2 = await page.evaluate("DEYU.state.vocab['u1-02']")
        check(p2["debt"] == 0 and p2["learned"] is True, "u1-02 认识②→欠 0 完成")
        check("已完成 2 / 3" in await page.locator(".session-count").inner_text(), "进度 2 / 3")
        await flip_rate(page, "know")
        await flip_rate(page, "know")
        p3 = await page.evaluate("DEYU.state.vocab['u1-03']")
        check(p3["debt"] == 0 and p3["learned"] is True, "u1-03 认识③→欠 0 完成")

        print("== 3. 结算 + 打卡 ==")
        await page.wait_for_timeout(250)
        rtxt = await page.locator(".result-wrap").inner_text()
        check("今日目标完成" in rtxt, "结算标题：今日目标完成")
        check("3" in rtxt and "/ 3 词 · 今日目标" in rtxt, "结算显示 3 / 3 词 · 今日目标")
        check(await page.locator('.result-wrap [data-action="check-in"]').count() == 1, "出现打卡按钮")
        await page.screenshot(path=os.path.join(OUT, "03_summary.png"), full_page=True)
        await page.click('.result-wrap [data-action="check-in"]')
        await page.wait_for_timeout(400)
        check("#/calendar" in page.url, "打卡后跳到日历")
        await page.screenshot(path=os.path.join(OUT, "04_calendar.png"), full_page=True)
        chk = await page.evaluate("DEYU.state.checkins[DEYU.todayKey()]")
        check(chk and chk.get("memo") is True and chk.get("words") == 3, "打卡记录 words=3：" + str(chk))

        print("== 4. 回到墨墨页：今日已打卡 + 总进度 3/1100 ==")
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(300)
        body = await page.locator("body").inner_text()
        check("3" in body and "/ 1100 词 已背" in body, "总进度 3 / 1100")
        check("现在背到：预备单元一 · 第 4 / 45 词" in body, "现在背到 预备单元一 · 第 4 / 45 词")
        check("今日已打卡" in body and "3" in body and "3 词 · 今日已背" in body, "今日目标 3 / 3 已打卡")
        await page.screenshot(path=os.path.join(OUT, "05_setup_daydone.png"), full_page=True)

        print("== 5. 单元单独背（预备单元三）：计入总进度、不占今日目标 ==")
        await page.click('[data-action="start-unit-memo"][data-val="3"]')
        await page.wait_for_timeout(300)
        ctx_txt = await page.locator(".memo-ctx").inner_text()
        check("预备单元三" in ctx_txt and "第 1 / 20 词" in ctx_txt and "单独背" in ctx_txt, "单元单独背显示：" + ctx_txt.replace("\n", " "))
        q = await page.evaluate("App.memo.queue.slice()")
        check(len(q) == 20 and q[0] == "u3-01", "单元队列=预备三全部 20 词")
        await page.screenshot(path=os.path.join(OUT, "06_unit_session.png"), full_page=True)
        await flip_rate(page, "know")
        p = await page.evaluate("DEYU.state.vocab['u3-01']")
        check(p["learned"] is True, "单独背 u3-01 完成 learned=true")
        main_done = await page.evaluate("DEYU.mainDoneToday()")
        check(main_done == 3, "今日目标完成数仍是 3（单独背不占目标）")
        await page.click('[data-action="close-memo"]')
        await page.wait_for_timeout(250)
        body = await page.locator("body").inner_text()
        check("4" in body and "/ 1100 词 已背" in body, "总进度变 4 / 1100")
        check("现在背到：预备单元一 · 第 4 / 45 词" in body, "主流程位置仍在 预备单元一 第 4 词")
        await page.screenshot(path=os.path.join(OUT, "07_setup_after_unit.png"), full_page=True)

        print("== 6. 模拟『昨天背完预备一，其中 7 个选了模糊/忘记』：今天应只安排这 7 个复习 ==")
        await page.evaluate("""() => {
          const S = DEYU.state;
          const y = DEYU.dayKey(new Date(Date.now() - 86400000));
          DEYU.words.forEach(w => {
            if (w.unit === 1) {
              const p = S.vocab[w.id] || (S.vocab[w.id] = {});
              const missed = ["u1-39","u1-40","u1-41","u1-42","u1-43","u1-44","u1-45"].indexOf(w.id) >= 0;
              Object.assign(p, { seen: true, learned: true, last: Date.now() - 86400000, firstDay: y, lastDay: y, firstRatingToday: missed ? "fuzzy" : "know", repeatToday: false, suspended: false, debt: 0, debtDay: y });
            }
          });
          S.settings.scope = "u1";
          S.settings.dailyLearn = 45;
          S.mainDaily = {};
          S.dayDone = {};
          S.checkins = {};
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)
        body = await page.locator("body").inner_text()
        check(await page.evaluate("DEYU.learnedCount()") == 46 and "/ 1100 词 已背" in body, "总进度 46 / 1100（昨天 45 + 之前单独背的 u3-01，保留）")
        check("现在背到：预备单元二 · 第 1 / 39 词" in body, "顺序进度接到 预备单元二 · 第 1 / 39 词")
        check("复习 7" in body and "新词 38" in body and "共 45 词 · 目标 45 词/天" in body, "今日分配：复习 7（昨天模糊/忘记的）+ 新词 38 = 45")
        check(await page.evaluate("DEYU.words.slice(0,3).every(w => DEYU.state.vocab[w.id].fsrs.due - Date.now() > 5*86400000)"), "昨天选「认识」的词 7 天后才到期（今天不复习）")
        check("/ 45 词 · 今日已背" in body, "今日已背 0 / 45（今天已刷新）")
        await page.screenshot(path=os.path.join(OUT, "08_next_day_rollover.png"), full_page=True)
        await page.click('[data-action="start-memo"]')
        await page.wait_for_timeout(300)
        ctx_txt = await page.locator(".memo-ctx").inner_text()
        check("预备单元一" in ctx_txt and "第 39 / 45 词" in ctx_txt and "复习" in ctx_txt, "开始背 → 先复习昨天模糊/忘记的词：" + ctx_txt.replace(chr(10), " "))
        q = await page.evaluate("App.memo.queue.slice()")
        check(q[:7] == ["u1-39","u1-40","u1-41","u1-42","u1-43","u1-44","u1-45"] and q[7] == "u2-01" and len(q) == 45, "队列 = 7 个到期复习在前 + 预备二 38 个新词在后")
        await flip_rate(page, "know")
        ctx_txt = await page.locator(".memo-ctx").inner_text()
        check("第 40 / 45 词" in ctx_txt and "今日目标 1 / 45" in ctx_txt and "复习" in ctx_txt, "第二张显示 预备一 第 40 / 45 词 今日 1/45：" + ctx_txt.replace(chr(10), " "))
        await page.click('[data-action="close-memo"]')
        await page.wait_for_timeout(200)

        print("== 7. 首页数字自洽 ==")
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(300)
        body = await page.locator("body").inner_text()
        check("/ 45 词（今日目标）" in body and "1" in body, "首页今日 1 / 45 词")
        check("总进度已背 46 / 1100 词" in body, "首页总进度已背 46 / 1100")
        check("现在背到 预备单元二 · 第 1 词" in body, "首页显示现在背到 预备单元二 第 1 词")
        check("今日分配：复习 6 + 新词 38 个" in body, "首页今日分配 复习 6 + 新词 38 个")
        await page.screenshot(path=os.path.join(OUT, "09_home.png"), full_page=True)

        print("== 8. 手机端 390px 不溢出 ==")
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844})
        p2 = await ctx2.new_page()
        p2.on("pageerror", lambda e: errs.append("PAGEERROR(m): " + str(e)))
        p2.on("console", lambda m: errs.append("CONSOLE(m): " + m.text) if m.type == "error" else None)
        await p2.goto(BASE + "memorize", wait_until="networkidle")
        await p2.wait_for_timeout(300)
        sw = await p2.evaluate("document.documentElement.scrollWidth")
        check(sw <= 392, "手机 setup 无横向溢出 scrollWidth=%d" % sw)
        await p2.screenshot(path=os.path.join(OUT, "10_mobile_setup.png"), full_page=True)
        await p2.click('[data-action="start-memo"]')
        await p2.wait_for_timeout(300)
        sw = await p2.evaluate("document.documentElement.scrollWidth")
        check(sw <= 392, "手机会话无横向溢出 scrollWidth=%d" % sw)
        await p2.screenshot(path=os.path.join(OUT, "11_mobile_session.png"), full_page=True)

        print("== 9. 报错检查 ==")
        check(len(errs) == 0, "控制台无报错 " + str(errs[:5]))
        await b.close()

    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
