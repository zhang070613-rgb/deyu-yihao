# -*- coding: utf-8 -*-
# 拼写差一点提示（少写/多写/写错哪个字母）+ 听写打卡自动路由 #/autocheckin/practice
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
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)

        print("== 1. 判分：正确拼写 vs 少一个 c ==")
        r = await page.evaluate("""() => {
          const w = DEYU.byId['u2-29'];
          const g = s => { const r = DEYU.gradeGerman(w, s); return { ok: r.ok, note: r.note }; };
          return {
            word: w.answer,
            correct: g('Oh, Entschuldigung!'),
            nocomma: g('oh entschuldigung'),
            typo: g('Oh, Entshuldigung!'),
            typok: g('Oh, Entschuldigunk!'),
            typoextra: g('Oh, Entschuldigunggg!')
          };
        }""")
        check(r["correct"]["ok"] is True and r["nocomma"]["ok"] is True, "写对「Oh, Entschuldigung!」（含无逗号/小写）判对")
        check(r["typo"]["ok"] is False and "少写了「c」" in r["typo"]["note"], "写「Entshuldigung」（漏 c）判错并明确指出：少写了「c」 → " + r["typo"]["note"])
        check("正确拼写：Oh, Entschuldigung!" in r["typo"]["note"], "提示仍给出正确拼写 Oh, Entschuldigung!")
        check(r["typok"]["ok"] is False and "把「g」写成了「k」" in r["typok"]["note"], "Entschuldigunk 提示：把「g」写成了「k」 → " + r["typok"]["note"])
        check(r["typoextra"]["ok"] is False and "多写了「gg」" in r["typoextra"]["note"], "多写 gg 提示：多写了「gg」 → " + r["typoextra"]["note"])

        print("== 2. 听写打卡自动路由 #/autocheckin/practice ==")
        # 2a. 今日默写没做完 → 不能打卡
        await page.evaluate("""() => {
          const S = DEYU.state; const tk = DEYU.todayKey();
          S.settings.dailyPractice = 20;
          S.practiceDaily = {}; S.practiceDaily[tk] = { done: 3, correct: 2 };
          S.checkins = {};
          DEYU.save();
        }""")
        await page.goto(BASE + "autocheckin/practice", wait_until="networkidle")
        await page.wait_for_timeout(400)
        chk = await page.evaluate("DEYU.state.checkins[DEYU.todayKey()]")
        check(not (chk and chk.get("practice")), "默写没做完（3/20）→ 不会打卡")
        check("#/calendar" in page.url, "没做完也跳到打卡日历提示")

        # 2b. 今日默写做完了 → 自动打卡成功
        await page.evaluate("""() => {
          const S = DEYU.state; const tk = DEYU.todayKey();
          S.practiceDaily = {}; S.practiceDaily[tk] = { done: 20, correct: 17 };
          S.checkins = {};
          DEYU.save();
        }""")
        await page.goto(BASE + "autocheckin/practice", wait_until="networkidle")
        await page.wait_for_timeout(450)
        chk = await page.evaluate("DEYU.state.checkins[DEYU.todayKey()]")
        check(chk and chk.get("practice") is True and chk.get("practiceCount") == 20 and chk.get("practiceCorrect") == 17, "做完 20/20 → 自动写入听写打卡：" + str(chk))
        check("#/calendar" in page.url, "打卡后跳到打卡日历")
        check(await page.locator(".cal-block.k-practice .cal-day.checked.today").count() == 1, "听写日历今天的格子变绿（已打卡）")
        check(await page.locator(".cal-block.k-memo .cal-day.checked.today").count() == 0, "墨墨日历不受影响（没打墨墨卡）")

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
