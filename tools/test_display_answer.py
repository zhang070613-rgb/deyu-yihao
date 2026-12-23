import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(BASE + "practice", wait_until="networkidle")
        await page.wait_for_timeout(300)

        res = await page.evaluate("""() => {
          const out = { total: 0, failDe: [], failAnswer: [], failAlt: [], mein: {} };
          for (const w of DEYU.words) {
            out.total++;
            if (!DEYU.gradeGerman(w, w.de).ok) out.failDe.push({id:w.id, de:w.de, answer:w.answer, alts:w.alts});
            if (!DEYU.gradeGerman(w, w.answer).ok) out.failAnswer.push({id:w.id, answer:w.answer});
            for (const a of (w.alts || [])) if (!DEYU.gradeGerman(w, a).ok) out.failAlt.push({id:w.id, alt:a});
          }
          const mein = DEYU.words.find(w => w.de === 'mein, meine');
          if (mein) {
            const g = (s) => { const r = DEYU.gradeGerman(mein, s); return {ok:r.ok, note:r.note}; };
            out.mein = {data:{de:mein.de, answer:mein.answer, alts:mein.alts}, de:g('mein, meine'), noSpace:g('mein,meine'), onlyMein:g('mein'), onlyMeine:g('meine'), wrong:g('mein, dein')};
          }
          const ihr = DEYU.words.find(w => w.de === 'Ihr, Ihre');
          if (ihr) out.ihr = {de: DEYU.gradeGerman(ihr, 'Ihr, Ihre').ok, answer: DEYU.gradeGerman(ihr, ihr.answer).ok};
          return out;
        }""")
        print("total words:", res["total"])
        print("fail typing w.de:", res["failDe"][:10], "count", len(res["failDe"]))
        print("fail typing w.answer:", res["failAnswer"][:10], "count", len(res["failAnswer"]))
        print("fail typing alts:", res["failAlt"][:10], "count", len(res["failAlt"]))
        print("mein, meine:", res["mein"])
        print("Ihr, Ihre:", res.get("ihr"))
        assert not res["failDe"] and not res["failAnswer"] and not res["failAlt"]
        assert res["mein"]["de"]["ok"] and res["mein"]["noSpace"]["ok"] and res["mein"]["onlyMein"]["ok"] and res["mein"]["onlyMeine"]["ok"] and not res["mein"]["wrong"]["ok"]

        # UI 实测：强制当前题为 mein, meine，输入原样点击检查 → 应该答对
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(250)
        await page.click(".practice-more summary"); await page.wait_for_timeout(150)
        await page.click('[data-action="set-practice-mode"][data-val="zh-de"]')
        await page.click('[data-action="start-practice"]'); await page.wait_for_timeout(300)
        await page.evaluate("""() => {
          const w = DEYU.words.find(x => x.de === 'mein, meine');
          App.practice.qs[App.practice.idx] = { wordId: w.id, mode: 'zh-de' };
        }""")
        # 触发重新渲染：切换提示按钮会 render
        await page.click('[data-action="show-hint"]'); await page.wait_for_timeout(200)
        await page.fill("#practice-input", "mein, meine")
        await page.keyboard.press("Enter"); await page.wait_for_timeout(300)
        fb = await page.locator(".feedback").inner_text()
        print("UI feedback:", fb.replace("\n", " / ")[:160])
        print("session count:", (await page.locator(".session-count").inner_text()).strip())
        assert "答对了" in fb and "还需" not in fb and "欠" not in fb and "已完成 1 /" in await page.locator(".session-count").inner_text()
        print("ERRORS:", errs[:5])
        await b.close()


asyncio.run(main())
