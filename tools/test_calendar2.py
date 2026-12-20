# -*- coding: utf-8 -*-
# 打卡日历 v2：墨墨/听写两个日历分开 + 统计板块显示两个 + 默认本月 + 查看全年
import asyncio, os, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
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
        await page.goto(BASE + "calendar", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")

        print("== 1. 打完卡后跳日历：默认本月 + 两个日历分开 ==")
        await page.goto(BASE + "autocheckin", wait_until="networkidle")   # 自动完成今天的墨墨打卡并跳 #/calendar
        await page.wait_for_timeout(400)
        check("#/calendar" in page.url, "打完卡跳到 #/calendar")
        # 给听写注入今天的打卡 + 往月/往日的记录，区分两种日历
        await page.evaluate("""() => {
          const S = DEYU.state;
          const tk = DEYU.todayKey();
          const ymd = tk.split('-'); const y = +ymd[0], m = +ymd[1];
          const k2 = y + '-' + String(m - 1).padStart(2, '0') + '-10';
          const km = y + '-' + String(m).padStart(2, '0') + '-01';
          S.checkins[tk] = Object.assign(S.checkins[tk] || {}, { practice: true, practiceTs: Date.now(), practiceCount: 20, practiceCorrect: 17 });
          S.practiceDaily = S.practiceDaily || {};
          S.practiceDaily[tk] = { done: 20, correct: 17 };
          S.checkins[km] = Object.assign(S.checkins[km] || {}, { memo: true, ts: Date.now() - 86400000, words: 30, newWords: 21 });
          S.dayDone = S.dayDone || {};
          S.dayDone[km] = { 'u1-01': true, 'u1-02': true };
          S.checkins[k2] = { memo: true, ts: Date.now() - 3 * 86400000, words: 15, newWords: 9, practice: true, practiceTs: Date.now() - 3 * 86400000, practiceCount: 10, practiceCorrect: 8 };
          S.practiceDaily[k2] = { done: 10, correct: 8 };
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(350)
        check(await page.locator(".cal-block.k-memo").count() == 1 and await page.locator(".cal-block.k-practice").count() == 1, "打卡页有两个日历：墨墨背词 + 听写默写")
        nm = await page.locator(".cal-block.k-memo .cal-month").count()
        np = await page.locator(".cal-block.k-practice .cal-month").count()
        check(nm == 1 and np == 1, "第一眼只看本月：墨墨 %d 个月卡 / 听写 %d 个月卡（不是全年 12 个）" % (nm, np))
        txtM = await page.locator(".cal-block.k-memo .cal-block-title").inner_text()
        txtP = await page.locator(".cal-block.k-practice .cal-block-title").inner_text()
        check("墨墨背词 · 打卡日历" in txtM and "月 · 已打卡" in txtM, "墨墨日历标题+本月统计：" + txtM.replace("\n", " "))
        check("听写默写 · 打卡日历" in txtP and "月 · 已打卡" in txtP, "听写日历标题+本月统计：" + txtP.replace("\n", " "))
        today = await page.evaluate("DEYU.todayKey()")
        memo_today_checked = await page.locator('.cal-block.k-memo .cal-day.checked.today').count()
        prac_today_checked = await page.locator('.cal-block.k-practice .cal-day.checked.today').count()
        check(memo_today_checked == 1 and prac_today_checked == 1, "今天在两个日历里都是已打卡")
        bgM = await page.evaluate("getComputedStyle(document.querySelector('.cal-block.k-memo .cal-day.checked')).backgroundColor")
        bgP = await page.evaluate("getComputedStyle(document.querySelector('.cal-block.k-practice .cal-day.checked')).backgroundColor")
        check(bgM == bgP == "rgb(88, 204, 2)", "听写日历和墨墨日历都是绿色（%s / %s）" % (bgM, bgP))
        dM = await page.locator(".cal-block.k-memo .cal-detail").inner_text()
        dP = await page.locator(".cal-block.k-practice .cal-detail").inner_text()
        check("已打卡" in dM and "背词完成" in dM, "墨墨详情显示背词打卡信息")
        check("已打卡" in dP and "默写完成 20 题" in dP and "85%" in dP, "听写详情显示默写打卡信息（20 题 85%）")
        # 本月 1 号：只有墨墨打卡，听写没有（两个日历数据分开）
        day1 = today[:8] + "01"
        await page.click('.cal-block.k-memo .cal-day[data-val="%s"]' % day1)
        await page.wait_for_timeout(200)
        check(day1.replace("-", " / ") in await page.locator(".cal-block.k-memo .cal-detail").inner_text(), "点墨墨日历 1 号 → 墨墨详情切到 1 号")
        check(day1.replace("-", " / ") not in await page.locator(".cal-block.k-practice .cal-detail").inner_text(), "听写日历详情不受影响（仍是今天）")
        check("打卡时间" in await page.locator(".cal-block.k-memo .cal-detail").inner_text() or "当天完成" in await page.locator(".cal-block.k-memo .cal-detail").inner_text(), "墨墨 1 号显示当天背词记录")
        await page.screenshot(path=os.path.join(OUT, "27_calendar_month.png"), full_page=True)

        print("== 2. 查看全年 / 只看本月 ==")
        await page.click('.cal-block.k-memo [data-action="cal-show-year"]')
        await page.wait_for_timeout(250)
        nm2 = await page.locator(".cal-block.k-memo .cal-month").count()
        np2 = await page.locator(".cal-block.k-practice .cal-month").count()
        check(nm2 == 12 and np2 == 1, "墨墨点「查看全年」→ 12 个月卡；听写仍只本月（互不影响）")
        check(await page.locator('.cal-block.k-memo [data-action="cal-show-month"]').count() == 1, "全年视图有「只看本月」按钮")
        await page.screenshot(path=os.path.join(OUT, "28_calendar_year.png"), full_page=True)
        await page.click('.cal-block.k-memo [data-action="cal-show-month"]')
        await page.wait_for_timeout(250)
        check(await page.locator(".cal-block.k-memo .cal-month").count() == 1, "点「只看本月」→ 回到 1 个月卡")

        print("== 3. 上月 / 下月 / 回到本月 ==")
        cur_m = int(today[5:7])
        await page.click('.cal-block.k-practice [data-action="cal-nav-month"][data-val="-1"]')
        await page.wait_for_timeout(200)
        prevM = (cur_m - 2) % 12 + 1
        sub = await page.locator(".cal-block.k-practice .cal-block-title").inner_text()
        check((str(prevM) + " 月") in sub, "听写日历点『上月』→ 显示 %d 月" % prevM)
        await page.click('.cal-block.k-practice [data-action="cal-this-month"]')
        await page.wait_for_timeout(200)
        sub = await page.locator(".cal-block.k-practice .cal-block-title").inner_text()
        check((str(cur_m) + " 月") in sub, "点『回到本月』→ 回到 %d 月" % cur_m)

        print("== 4. 统计板块显示两个日历 ==")
        await page.goto(BASE + "stats", wait_until="networkidle")
        await page.wait_for_timeout(350)
        check(await page.locator(".cal-block.k-memo").count() == 1 and await page.locator(".cal-block.k-practice").count() == 1, "统计页显示墨墨 + 听写两个打卡日历")
        check(await page.locator(".cal-block.k-memo .cal-month").count() == 1 and await page.locator(".cal-block.k-practice .cal-month").count() == 1, "统计页日历默认也是本月")
        await page.click('.cal-block.k-practice [data-action="cal-show-year"]')
        await page.wait_for_timeout(250)
        check(await page.locator(".cal-block.k-practice .cal-month").count() == 12, "统计页听写日历点「查看全年」→ 12 个月卡")
        await page.screenshot(path=os.path.join(OUT, "29_stats_calendars.png"), full_page=True)

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
