import asyncio, os, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960}, accept_downloads=True)
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(BASE, wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 首页 CTA 直接开始墨墨背词
        await page.click('.hero [data-action="start-memo"]')
        await page.wait_for_timeout(500)
        print("home CTA -> memo bare:", await page.locator(".memo-bare").count(), "| url:", await page.evaluate("location.hash"))
        # 背一个词
        await page.click(".memo-card"); await page.wait_for_timeout(250)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        print("vocab progress after 1:", await page.evaluate("Object.keys(DEYU.state.vocab).length"))
        await page.click('[data-action="close-memo"]'); await page.wait_for_timeout(250)

        # 首页 听写练习 CTA 跳转
        await page.goto(BASE, wait_until="networkidle")
        await page.click('.hero-cta a[href="#/practice"]'); await page.wait_for_timeout(300)
        print("hero practice link ->", await page.evaluate("location.hash"), "| h1:", await page.locator("h1").inner_text())

        # 听音写中文：正确/中文释义判分
        await page.click('[data-action="set-practice-mode"][data-val="listen-zh"]')
        await page.click('[data-action="start-practice"]'); await page.wait_for_timeout(400)
        q = await page.evaluate("(() => { const st=App.practice; const q=st.qs[st.idx]; return {mode:q.mode, w:DEYU.byId[q.wordId]}; })()")
        alt = q["w"]["zhAlts"][0]
        await page.fill("#practice-input", alt)
        await page.keyboard.press("Enter"); await page.wait_for_timeout(300)
        print("listen-zh answer typed:", alt, "-> ok?:", await page.locator(".feedback.ok").count())
        await page.click('[data-action="close-practice"]'); await page.wait_for_timeout(200)

        # 导出（此时 vocab=1）
        await page.goto(BASE + "stats", wait_until="networkidle")
        async with page.expect_download() as dl_info:
            await page.click('[data-action="export-data"]')
        dl = await dl_info.value
        path = os.path.join(OUT, "backup2.json")
        await dl.save_as(path)
        data = json.load(open(path, encoding="utf-8"))
        print("export vocab count:", len(data.get("vocab", {})), "| daily:", data.get("daily"))
        # 清空 + 刷新 + 导入
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.goto(BASE + "stats", wait_until="networkidle")
        await page.set_input_files("#import-file", path)
        await page.wait_for_timeout(700)
        print("after import vocab:", await page.evaluate("Object.keys(DEYU.state.vocab).length"), "| stats num:", await page.locator(".stat-num").first.inner_text())
        print("ERRORS:", errs)
        await b.close()


asyncio.run(main())
