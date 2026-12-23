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

        # 1) 词库清洗自检
        audit = await page.evaluate("""() => {
          const ws = DEYU.words;
          const bad = ws.filter(w => { const t = [String(w.de||'').replace(/,\\s*\\.\\.\\.leute/g, ''), w.bare, w.answer].join(' | '); return /[\\[\\]()=]|\\bX\\b|\\.\\.\\.|\\+[A-Za-z]/.test(t); }).map(w => ({id:w.id, de:w.de, answer:w.answer}));
          const placeholder = ws.filter(w => w.placeholder).map(w => w.id);
          const pick = (fn) => { const w = ws.find(fn); return w ? {id:w.id, de:w.de, answer:w.answer, alts:w.alts, speak:w.speak, pluralFull:w.pluralFull, placeholder:w.placeholder} : null; };
          return {
            total: ws.length, bad: bad, placeholder: placeholder,
            computer: pick(w => w.noun === 'Computer'), familie: pick(w => w.noun === 'Familie'),
            handy: pick(w => w.noun === 'Handy'), telefon: pick(w => w.noun === 'Telefon'),
            geschaeftsmann: pick(w => w.noun === 'Geschäftsmann'), eltern: pick(w => w.noun === 'Eltern'),
            okay: pick(w => w.bare === 'okay'), deutsch: pick(w => w.bare === 'Deutsch'),
            chinesisch: pick(w => w.bare === 'Chinesisch'), englisch: pick(w => w.bare === 'Englisch'),
            sampleSentences: ['u1-04','u1-13','u1-15','u1-18','u1-30','u1-37','u2-30','u2-31','u2-32','u3-03','u3-06','u3-08','u6-14','u6-15'].map(id => { const w=ws.find(x=>x.id===id); return w?{id, de:w.de, zh:w.zh}:null; })
          };
        }""")
        print("total words:", audit["total"], "| suspicious:", audit["bad"], "| placeholder:", audit["placeholder"])
        print("Computer:", audit["computer"]); print("Familie:", audit["familie"]); print("Telefon:", audit["telefon"])
        print("Geschäftsmann:", audit["geschaeftsmann"]); print("Eltern:", audit["eltern"]); print("okay:", audit["okay"])
        print("Deutsch:", audit["deutsch"]); print("Chinesisch:", audit["chinesisch"]); print("Englisch:", audit["englisch"])
        print("simplified sentences:")
        for s in audit["sampleSentences"]:
            print("  ", s)
        assert not audit["bad"] and not audit["placeholder"]
        assert audit["computer"]["de"] == "der Computer, -" and audit["computer"]["speak"] == "der Computer"
        assert audit["telefon"]["de"] == "das Telefon, -e" and audit["telefon"]["answer"] == "das Telefon"
        assert audit["geschaeftsmann"]["placeholder"] is False and audit["geschaeftsmann"]["pluralFull"] == "die Geschäftsleute"
        assert audit["geschaeftsmann"]["de"] == "der Geschäftsmann, ...leute"
        assert audit["eltern"]["de"] == "die Eltern"
        assert audit["deutsch"]["de"] == "Deutsch" and audit["deutsch"]["answer"] == "Deutsch" and "das Deutsch" in audit["deutsch"]["alts"]
        assert all(s and "..." not in s["de"] and "X" not in s["de"] for s in audit["sampleSentences"])

        # 2) 每个单元所有内容都能用于所有题型
        stats = await page.evaluate("""() => {
          const out = [];
          for (const u of DEYU.units) {
            const total = u.count;
            for (const mode of ['listen-de','listen-zh','zh-de','mixed']) {
              const us = DEYU.unitStats('u' + u.unit, mode);
              const ids = u.words.map(w => w.id);
              const qs = DEYU.buildPracticeQuestions(ids, mode, 500);
              out.push({ unit: u.name, mode, total, statsTotal: us.total, usable: us.usable, skipped: us.skipped, qLen: qs.length,
                ok: us.total === total && us.usable === total && (us.skipped || 0) === 0 && us.words + us.sentences === total && qs.length === total });
            }
          }
          return out;
        }""")
        bad = [s for s in stats if not s["ok"]]
        print("all unit×mode usable:", len(stats), "combos, bad:", bad)
        assert not bad

        # 3) 判分自检
        gr = await page.evaluate("""() => {
          const find = (pred) => DEYU.words.find(pred);
          const g = (w, s) => { const r = DEYU.gradeGerman(w, s); return {ok:r.ok, note:r.note}; };
          const comp = find(w => w.noun === 'Computer'); const deut = find(w => w.bare === 'Deutsch');
          const buch = find(w => w.id === 'u1-04'); const mann = find(w => w.noun === 'Mann');
          return {
            computerBase: g(comp, 'der Computer'), computerNoSpace: g(comp, 'derComputer'), computerNoArticle: g(comp, 'Computer'),
            deut: g(deut, 'Deutsch'), deutMitDas: g(deut, 'das Deutsch'),
            buchNoSpace: g(buch, 'DasisteinBuch'), buchMid: g(buch, 'Das ist ein Bu ch'),
            mannPlural: g(mann, 'der Mann, -̈er')
          };
        }""")
        print("grading checks:", gr)
        assert gr["computerBase"]["ok"] and gr["computerNoSpace"]["ok"] and gr["computerNoArticle"]["ok"]
        assert gr["deut"]["ok"] and gr["deutMitDas"]["ok"] and "通常不加冠词" in gr["deutMitDas"]["note"]
        assert gr["buchNoSpace"]["ok"] and not gr["buchMid"]["ok"] and gr["mannPlural"]["ok"]

        # 4) UI：单元题量统计显示（预备一 全部可默写 45，跳过 0）
        await page.click('[data-action="set-scope"][data-val="u1"]'); await page.wait_for_timeout(250)
        u = await page.evaluate("""() => { const t=document.querySelector('.unit-stats'); return {nums:[...t.querySelectorAll('.us-nums > div')].map(d=>d.innerText.replace(/\\n/g,' ')), note:t.querySelector('.us-note').innerText}; }""")
        print("U1 stats UI:", u)
        print("start button:", await page.locator('[data-action="start-practice"]').inner_text())
        await page.screenshot(path=os.path.join(OUT, "simplified_setup_u1.png"), full_page=True)
        assert u["nums"][0].startswith("45") and u["nums"][3].startswith("0") and u["nums"][4].startswith("45")
        assert "全部可默写，无需跳过" in u["note"]

        # 5) 实际开一轮：unit1 listen-de 每日20 → 20题，且题库里能包含长句/原来跳过的词
        dp = page.locator('.num-input[data-setting="dailyPractice"]')
        await dp.fill("20"); await dp.press("Enter"); await page.wait_for_timeout(250)
        # 检查 listen-de 的题池覆盖 unit1 全部 45 个 id
        cover = await page.evaluate("(() => { const ids=DEYU.units[0].words.map(w=>w.id); const qs=DEYU.buildPracticeQuestions(ids,'listen-de',500); return new Set(qs.map(q=>q.wordId)).size; })()")
        print("listen-de unit1 covers all ids:", cover)
        assert cover == 45

        # 6) 移动端
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = await m.new_page()
        await mp.goto(BASE + "practice", wait_until="networkidle")
        await mp.wait_for_timeout(300)
        sw = await mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("mobile scrollWidth/innerWidth:", sw)
        await mp.screenshot(path=os.path.join(OUT, "simplified_setup_mobile.png"), full_page=True)
        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
