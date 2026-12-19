import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 1) 空格不敏感判分：把带空格的真实答案去掉空格后输入，应全部判对
        g = await page.evaluate("""() => {
          const spaced = DEYU.words.filter(w => /\s/.test(w.answer)).slice(0, 30);
          return spaced.map(w => ({de: w.answer, input: w.answer.replace(/\s+/g, ''), ok: DEYU.gradeGerman(w, w.answer.replace(/\s+/g, '')).ok}));
        }""")
        print("space-insensitive grading sample:", g[:4], "... total", len(g), "all ok:", all(x["ok"] for x in g))
        assert len(g) > 5 and all(x["ok"] is True for x in g)

        # 2) 默写设置：每日默写题量自定义 + 今日进度
        print("setup heading counts:", await page.locator(".practice-today-row b").inner_text(), "/", (await page.locator(".practice-today-row").inner_text()).replace("\n", " "))
        dp = page.locator('.num-input[data-setting="dailyPractice"]')
        await dp.fill("3"); await dp.press("Enter"); await page.wait_for_timeout(300)
        print("dailyPractice:", await page.evaluate("DEYU.practiceToday()"))
        btn = await page.locator('[data-action="start-practice"]').inner_text()
        print("start button with target=3:", btn)
        await page.screenshot(path=os.path.join(OUT, "dictation_setup.png"), full_page=True)
        await page.click('[data-action="start-practice"]'); await page.wait_for_timeout(350)
        print("session count:", (await page.locator(".session-count").inner_text()).strip(), "| kicker:", await page.locator(".quiz-unit").inner_text())
        assert (await page.locator(".session-count").inner_text()).strip() == "1 / 3"
        # 做完 3 题（跳过）
        for i in range(3):
            await page.click('[data-action="skip-practice"]'); await page.wait_for_timeout(180)
            await page.click('[data-action="next-practice"]' if await page.locator('[data-action="next-practice"]').count() else '[data-action="next-practice"]')
            await page.wait_for_timeout(200)
        pd = await page.evaluate("DEYU.practiceToday()")
        print("after 3 skipped -> practiceToday:", pd)
        print("summary checkin card:", await page.locator(".checkin-card").count(), "| practice checkin btn:", await page.locator('[data-action="practice-check-in"]').count())
        print("summary text snippet:", (await page.locator(".result-wrap").inner_text())[:140].replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "dictation_summary.png"), full_page=True)
        assert pd["done"] == 3 and pd["doneFlag"] and await page.locator('[data-action="practice-check-in"]').count() == 1

        # 3) 默写打卡 → 叮 + 跳日历 + 显示默写打卡
        await page.evaluate("(() => { const o = AudioMgr.playDing; AudioMgr.playDing = function(){ window.__ding=(window.__ding||0)+1; return o.apply(this, arguments); }; })()")
        await page.click('[data-action="practice-check-in"]'); await page.wait_for_timeout(500)
        print("after practice checkin: hash=", await page.evaluate("location.hash"), "| ding=", await page.evaluate("window.__ding||0"), "| today checked=", await page.locator(".cal-day.today.checked").count())
        print("calendar detail:", (await page.locator(".cal-detail").inner_text()).replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "dictation_calendar.png"), full_page=True)
        assert "默写已打卡" in await page.locator(".cal-detail").inner_text() and "墨墨背词已打卡" not in await page.locator(".cal-detail").inner_text()

        # 4) 默写打卡不应让首页误以为墨墨已打卡
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(250)
        home_txt = await page.locator(".today-card").inner_text()
        print("home after practice checkin:", home_txt.replace("\n", " / ")[:160], "| contains 今日已打卡:", "今日已打卡" in home_txt)
        assert "今日已打卡" not in home_txt

        # 5) 再做墨墨打卡：两枚章都出现在日历
        await page.evaluate("(() => { DEYU.state.settings.dailyLearn = 0; DEYU.save(); })()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        print("home after dailyLearn=0 memo checkin button:", await page.locator('.today-card [data-action="check-in"]').count())
        await page.click('.today-card [data-action="check-in"]'); await page.wait_for_timeout(500)
        print("calendar detail both:", (await page.locator(".cal-detail").inner_text()).replace("\n", " / "))
        assert "墨墨背词已打卡" in await page.locator(".cal-detail").inner_text() and "默写已打卡" in await page.locator(".cal-detail").inner_text()

        # 6) 墨墨背词 setup: 仍正常显示 打卡/自由复习
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.wait_for_timeout(250)
        print("memo setup split buttons:", await page.locator(".memo-split .btn").all_inner_texts())
        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
