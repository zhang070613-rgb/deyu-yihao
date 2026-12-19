import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


async def stats(page):
    return await page.evaluate("""() => {
      const t = document.querySelector('.unit-stats');
      if (!t) return null;
      return { nums: [...t.querySelectorAll('.us-nums > div')].map(d => d.innerText.replace(/\\n/g, ' ')), note: t.querySelector('.us-note').innerText, title: t.querySelector('.us-title').innerText };
    }""")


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

        # 1) 界面上只有“每日默写题量”一个自定义输入，不再有“本轮默写题数”
        ninputs = await page.locator('.num-input').count()
        has_pc = await page.locator('.num-input[data-setting="practiceCount"]').count()
        bodytxt = await page.locator("main").inner_text()
        print("num inputs:", ninputs, "| practiceCount input:", has_pc, "| has 本轮默写题数 text:", "本轮默写题数" in bodytxt, "| has 每日默写题量:", "每日默写题量" in bodytxt)
        assert has_pc == 0 and "本轮默写题数" not in bodytxt and "每日默写题量" in bodytxt

        # 2) 默认：预备一 + 听音写词；统计数字核对
        await page.select_option('.num-input[data-setting="dailyPractice"]', "") if False else None
        dp = page.locator('.num-input[data-setting="dailyPractice"]')
        await dp.fill("20"); await dp.press("Enter"); await page.wait_for_timeout(250)
        await page.click('[data-action="set-scope"][data-val="u1"]'); await page.wait_for_timeout(250)
        # 确保题型是听音写词（默认可能就是，点一下刷新）
        await page.click('[data-action="set-practice-mode"][data-val="listen-de"]'); await page.wait_for_timeout(250)
        s1 = await stats(page)
        print("U1 listen-de:", s1)
        print("start button:", await page.locator('[data-action="start-practice"]').inner_text())
        assert s1["nums"][0].startswith("45") and s1["nums"][1].startswith("31") and s1["nums"][2].startswith("14") and s1["nums"][3].startswith("7") and s1["nums"][4].startswith("38")
        assert "单词 31 + 句子/短语 14 = 共 45 题" in s1["note"] and "需跳过 7 题" in s1["note"] and "实际可默写 38 题" in s1["note"]
        assert "本轮 20 题" in await page.locator('[data-action="start-practice"]').inner_text()
        await page.screenshot(path=os.path.join(OUT, "unitstats_u1_listende.png"), full_page=True)

        # 3) 切题型到听音写中文：超长句也能练，只剩占位句跳过
        await page.click('[data-action="set-practice-mode"][data-val="listen-zh"]'); await page.wait_for_timeout(250)
        s2 = await stats(page)
        print("U1 listen-zh:", s2["nums"], "|", s2["note"])
        assert s2["nums"][3].startswith("6") and s2["nums"][4].startswith("39")

        # 4) 切到预备五：26 个单词、0 句、0 跳过
        await page.click('[data-action="set-scope"][data-val="u5"]'); await page.wait_for_timeout(250)
        s3 = await stats(page)
        print("U5 listen-zh:", s3["nums"], "|", s3["note"])
        assert s3["nums"][0].startswith("26") and s3["nums"][1].startswith("26") and s3["nums"][2].startswith("0") and s3["nums"][3].startswith("0") and s3["nums"][4].startswith("26")
        assert "全部可默写，无需跳过" in s3["note"]

        # 5) 每日目标 30 > 该单元可默写 26：按钮显示本轮 26 题 + 提示
        await dp.fill("30"); await dp.press("Enter"); await page.wait_for_timeout(300)
        btn = await page.locator('[data-action="start-practice"]').inner_text()
        print("U5 daily=30 start button:", btn)
        print("plan note:", await page.locator(".hint-line").first.inner_text())
        assert "本轮 26 题" in btn
        assert "只能出 26 题" in await page.locator(".hint-line").first.inner_text()

        # 6) 所有单元 × 题型的数字自洽性检查
        audit = await page.evaluate("""() => {
          const out = [];
          for (const u of DEYU.units) for (const mode of ['listen-de','listen-zh','zh-de','mixed']) {
            const us = DEYU.unitStats('u' + u.unit, mode);
            out.push({unit: u.name, mode, total: us.total, words: us.words, sentences: us.sentences, skipped: us.skipped, usable: us.usable, placeholder: us.placeholder, longSent: us.longSent,
              okSum: us.words + us.sentences === us.total, okUsable: us.usable + us.skipped === us.total});
          }
          return out;
        }""")
        bad = [a for a in audit if not (a["okSum"] and a["okUsable"])]
        print("audit combos:", len(audit), "| inconsistent:", bad)
        assert not bad
        # 统计一下各单元听音写词 vs 听音写中文 的可用数
        for u in ["u1","u2","u3","u4","u5","u6"]:
            pass
        print("audit sample U1:", [a for a in audit if a["unit"].endswith("一")])

        # 7) 真跑一题：开始默写（本轮 26 题）→ 进度显示 已完成 0 / 26；一次答对 → 1 / 26
        await page.click('[data-action="start-practice"]'); await page.wait_for_timeout(350)
        print("session count:", (await page.locator(".session-count").inner_text()).strip(), "| planTotal:", await page.evaluate("App.practice.planTotal"))
        assert (await page.locator(".session-count").inner_text()).strip() == "已完成 0 / 26"
        q = await page.evaluate("(() => { const st=App.practice; const q=st.qs[st.idx]; const w=DEYU.byId[q.wordId]; return {mode:q.mode, ans:w.answer, zh:w.zhAlts[0]}; })()")
        await page.fill("#practice-input", q["zh"] if q["mode"] == "listen-zh" else q["ans"])
        await page.keyboard.press("Enter"); await page.wait_for_timeout(250)
        print("after first correct:", (await page.locator(".session-count").inner_text()).strip(), "| practiceToday:", await page.evaluate("DEYU.practiceToday()"))
        assert (await page.locator(".session-count").inner_text()).strip() == "已完成 1 / 26"

        # 8) 移动端统计显示不溢出
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        await mp.goto(BASE + "practice", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("mobile scrollWidth/innerWidth:", sw)
        await mp.screenshot(path=os.path.join(OUT, "unitstats_mobile.png"), full_page=True)

        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
