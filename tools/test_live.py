import asyncio, os
from playwright.async_api import async_playwright

URL = os.environ.get("SITE_URL", "https://deyu-yihao.netlify.app/")
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs, bad = [], []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_timeout(600)
        print("LIVE title:", await page.title())
        print("h1:", await page.locator("h1").first.inner_text(), "| units:", await page.locator(".unit-card").count(), "| gmini:", await page.locator(".g-mini").count())
        await page.click('.hero [data-action="start-memo"]')
        await page.wait_for_timeout(600)
        print("memo bare:", await page.locator(".memo-bare").inner_text(), "| url:", page.url)
        await page.click(".memo-card")
        await page.wait_for_timeout(500)
        print("revealed zh:", await page.locator(".memo-zh").inner_text())
        await page.click('[data-action="rate-word"][data-val="know"]')
        await page.wait_for_timeout(300)
        # check an audio file directly
        resp = await page.evaluate("fetch('audio/u1-01.mp3').then(r=>r.status)")
        print("audio fetch status:", resp)
        await page.goto(URL + "#/practice", wait_until="networkidle")
        await page.click('[data-action="set-practice-mode"][data-val="listen-de"]')
        await page.click('[data-action="start-practice"]')
        await page.wait_for_timeout(800)
        print("live practice orb:", await page.locator(".audio-orb").count())
        await page.screenshot(path=os.path.join(OUT, "live_practice.png"))
        print("ERRORS:", errs[:8])
        print("HTTP>=400:", bad[:8])
        await b.close()


asyncio.run(main())
