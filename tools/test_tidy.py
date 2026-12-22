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
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(300)
        await page.click(".practice-more summary"); await page.wait_for_timeout(150)
        await page.click('[data-action="set-practice-scope"][data-val="u1"]'); await page.wait_for_timeout(250)
        txt = await page.locator("main").inner_text()
        nums = await page.locator(".us-nums > div").all_inner_texts()
        print("has 需跳过:", "需跳过" in txt, "| tiles:", [n.replace("\n", " ") for n in nums])
        print("note:", await page.locator(".us-note").inner_text())
        print("panels:", await page.locator("main .panel").count(), "| start btn:", await page.locator('[data-action="start-practice"]').inner_text())
        await page.screenshot(path=os.path.join(OUT, "tidy_practice_desktop.png"), full_page=True)
        assert "需跳过" not in txt and len(nums) == 4
        assert nums[0].startswith("246") and nums[3].startswith("246")
        assert "全部词库 246 题 · 按单元顺序排好" in txt and "预备一 45" in txt and "预备六 68" in txt
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        await mp.goto(BASE + "practice", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("mobile scroll:", sw)
        await mp.screenshot(path=os.path.join(OUT, "tidy_practice_mobile.png"), full_page=True)
        print("ERRORS:", errs[:5])
        await b.close()


asyncio.run(main())
