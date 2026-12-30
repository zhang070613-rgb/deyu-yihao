# -*- coding: utf-8 -*-
"""14 单元（预备 1–6 + 正式 Lektion 1–8）自测：数据 / 首页 / 墨墨 / 听写 / 考试范围 / 判分。"""
import asyncio, os
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8765/#/"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots")


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        raise AssertionError(msg)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 960})
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto(BASE, wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 1) 数据
        meta = await page.evaluate("""() => ({
            total: DEYU.words.length,
            metaTotal: DEYU_META.total,
            units: DEYU_UNITS.map(u => ({unit: u.unit, name: u.name, de: u.de, stage: u.stage, count: u.count})),
            dupIds: (() => { const s = new Set(), d = []; DEYU.words.forEach(w => { if (s.has(w.id)) d.push(w.id); s.add(w.id); }); return d; })(),
            badIds: DEYU.words.filter(w => !/^u\\d+-\\d+$/.test(w.id) || !w.audio).length,
            emptyAns: DEYU.words.filter(w => !w.answer || !w.zh).length
        })""")
        print("meta:", meta["total"], meta["metaTotal"], "units", len(meta["units"]))
        check(meta["total"] == 1101 and meta["metaTotal"] == 1101, "总词数 1101")
        check(len(meta["units"]) == 14, "14 个单元")
        counts = [u["count"] for u in meta["units"]]
        check(counts == [45, 39, 20, 48, 26, 68, 79, 75, 125, 83, 146, 134, 126, 87], "各单元词数 " + str(counts))
        check(sum(counts) == 1101, "分单元合计 = 1101")
        stages = [u["stage"] for u in meta["units"]]
        check(stages == ["vorkurs"] * 6 + ["lektion"] * 8, "stage 分段 6 预备 + 8 正式")
        check(meta["units"][6]["de"] == "Lektion 1" and meta["units"][13]["de"] == "Lektion 8", "Lektion 编号")
        check(not meta["dupIds"], "word id 无重复")
        check(meta["badIds"] == 0 and meta["emptyAns"] == 0, "id/audio/answer/zh 齐全")

        # 2) 首页
        body = await page.locator("body").inner_text()
        check("预备 6 单元 + 正式 8 单元 · 共 1101 词" in body, "首页 hero 文案")
        check("6 个单元 · 246 词" in body, "预备单元分区 6 个单元 · 246 词")
        check("8 个单元 · 855 词" in body, "正式单元分区 8 个单元 · 855 词")
        cards = page.locator(".unit-card")
        check(await cards.count() == 14, "首页 14 张单元卡")
        badges = await page.evaluate("Array.from(document.querySelectorAll('.unit-card .unit-badge')).map(e=>e.textContent)")
        check(badges == ["01", "02", "03", "04", "05", "06", "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8"], "单元徽标 " + str(badges))
        names = await page.evaluate("Array.from(document.querySelectorAll('.unit-card .unit-name')).map(e=>e.textContent)")
        check(names[6:] == ["第一单元", "第二单元", "第三单元", "第四单元", "第五单元", "第六单元", "第七单元", "第八单元"], "正式单元名")
        dek = await page.evaluate("Array.from(document.querySelectorAll('.unit-card .unit-de')).map(e=>e.textContent)")
        check("Lektion 1 · 79 词" == dek[6] and "Lektion 8 · 87 词" == dek[13], "Lektion 卡片副标题")
        await page.screenshot(path=os.path.join(OUT, "home_14units.png"), full_page=True)

        # 3) 墨墨背词页
        await page.goto(BASE + "memorize", wait_until="networkidle")
        mu = page.locator(".mu-card")
        check(await mu.count() == 14, "墨墨页 14 个单元按钮")
        mub = await page.evaluate("Array.from(document.querySelectorAll('.mu-card .mu-badge')).map(e=>e.textContent)")
        check(mub == ["01", "02", "03", "04", "05", "06", "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8"], "墨墨徽标")
        mut = await page.evaluate("Array.from(document.querySelectorAll('.mu-card .mu-top b')).map(e=>e.textContent)")
        check(mut[0] == "预备一" and mut[6] == "第一单元" and mut[13] == "第八单元", "墨墨单元标题")
        mun = await page.evaluate("Array.from(document.querySelectorAll('.mu-card .mu-num')).map(e=>e.textContent)")
        check(mun[6] == "0 / 79" and mun[13] == "0 / 87", "墨墨单元进度 " + str(mun[6:8]))
        mbody = await page.evaluate("document.body.textContent")
        check("总进度 X / 1101" in mbody, "墨墨规则说明动态总词数")
        await page.screenshot(path=os.path.join(OUT, "memo_14units.png"), full_page=True)

        # 4) 听写页
        await page.goto(BASE + "practice", wait_until="networkidle")
        pbody = await page.evaluate("document.body.textContent")
        check("全部词库 1101 题" in pbody, "听写总览 1101 题")
        chain = await page.evaluate("Array.from(document.querySelectorAll('.us-chain-item')).map(e=>e.textContent)")
        check(len(chain) == 14 and chain[0] == "预备一 45" and chain[6] == "L1 79" and chain[13] == "L8 87", "听写顺序链 " + str(chain[:2] + chain[-2:]))
        check("按 预备一 → L8 的单元顺序" in pbody, "听写说明动态范围")
        pu = await page.locator(".mu-card").count()
        check(pu == 14, "听写页 14 个单元按钮")
        await page.screenshot(path=os.path.join(OUT, "practice_14units.png"), full_page=True)

        # 5) 考试范围 + 语法点映射
        ex = await page.evaluate("""() => {
            const out = {};
            for (let i = 7; i <= 14; i++) {
                const g = DEYU.getScopeGrammarQuestions('u' + i);
                out['u' + i] = g.length;
            }
            return { g: out, mixU9: DEYU.buildExamQuestions('u9', 20, 'mixed').reduce((a,q)=>{a[q.kind]=(a[q.kind]||0)+1;return a;}, {}) };
        }""")
        print("grammar pool per new unit:", ex["g"])
        check(all(v > 0 for v in ex["g"].values()), "正式单元都有语法题池")
        check(ex["mixU9"].get("vocab", 0) == 10 and ex["mixU9"].get("grammar", 0) == 10, "u9 混合卷 10 词汇 + 10 语法 " + str(ex["mixU9"]))
        await page.goto(BASE + "exam", wait_until="networkidle")
        pills = await page.evaluate("Array.from(document.querySelectorAll('.pill[data-action=\\\"set-scope\\\"]')).map(e=>e.textContent)")
        check(pills == ["全部单元", "预备一", "预备二", "预备三", "预备四", "预备五", "预备六", "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8"], "范围胶囊 " + str(pills))
        await page.click('.pill[data-val="u12"]')
        await page.wait_for_timeout(300)
        ebody = await page.evaluate("document.body.textContent")
        check("词汇来自 第六单元（134 词）" in ebody, "考试范围显示 Lektion 6 134 词")
        await page.screenshot(path=os.path.join(OUT, "exam_scope_L6.png"), full_page=True)

        # 6) 判分：新词库里的难点
        res = await page.evaluate("""() => {
            const w = id => DEYU.byId[id];
            const cases = [
                ['u9-31', 'nachgehen'], ['u9-31', 'nach gehen'], ['u9-31', 'nach/gehen'], ['u9-31', 'nach', false],
                ['u7-20', 'der Doktor'], ['u7-20', 'Doktor'], ['u7-20', 'der Doktor, ...toren'],
                ['u7-21', 'der Professor'], ['u7-21', 'der Professor, ...soren'],
                ['u11-101', 'der Liter'], ['u11-101', 'das Liter'], ['u11-101', 'Liter'],
                ['u11-43', 'die Cola'], ['u11-43', 'das Cola'], ['u11-43', 'Cola'],
                ['u12-43', 'der Joghurt'], ['u12-43', 'das Joghurt'],
                ['u12-70', 'die Nächste'], ['u12-70', 'der Nächste'], ['u12-70', 'Nächste'],
                ['u12-120', 'die Deutsche'], ['u12-120', 'der Deutsche'],
                ['u11-99', 'der Emmentaler'], ['u11-99', 'Emmentaler'],
                ['u11-07', 'mögen'], ['u8-34', 'Pause machen'], ['u8-34', 'eine Pause machen'],
                ['u11-113', 'was'], ['u11-113', 'etwas'],
                ['u13-32', 'aufhören'], ['u12-26', 'mittagessen'], ['u12-26', 'mittag essen'],
                ['u14-36', 'drauflosreden'], ['u14-36', 'drauflos reden'],
                ['u13-87', 'ankommen'], ['u13-88', 'ankommen auf'],
            ];
            return cases.map(([id, inp, expect]) => {
                const ww = w(id);
                const r = ww ? DEYU.gradeGerman(ww, inp) : {ok:'missing'};
                return {id, de: ww && ww.de, inp, ok: r.ok, expect: expect === undefined ? true : expect};
            });
        }""")
        for c in res:
            print("   ", c["id"], c["de"], "|", c["inp"], "->", c["ok"], "(expect", c["expect"], ")")
        check(all(c["ok"] == c["expect"] for c in res), "难点判分全部符合预期")

        # 7) 复数
        pl = await page.evaluate("""() => ['u11-104','u11-29','u12-24','u13-119','u14-79','u11-116','u12-6'.replace('6','06'),'u8-68','u7-19','u6-17','u2-35','u6-68'].map(id => [id, DEYU.byId[id].noun, DEYU.byId[id].plural])""")
        print("plurals:", pl)
        check(dict((a, c) for a, _, c in pl) == {
            "u11-104": "Äpfel", "u11-29": "Kaufhäuser", "u12-24": "Mägen", "u13-119": "Bäume",
            "u14-79": "Kindergärten", "u11-116": "Gläser", "u12-06": "Orangensäfte",
            "u8-68": "Großväter", "u7-19": "Sportplätze", "u6-17": "Ärzte", "u2-35": "Häuser", "u6-68": "Fußbälle"
        }, "复数变音正确")

        # 8) 默写顺序跨单元：u10 最后一个词后面接 u11 第一个
        cross = await page.evaluate("""() => {
            const ws = DEYU.words;
            const lastU10 = ws.filter(w => w.unit === 10).slice(-1)[0].id;
            DEYU.jumpPracticePos(lastU10);
            const idx = DEYU.practicePosIndex();
            const qs = DEYU.buildPracticeDailyQuestions('listen-de', 3, idx);
            return { lastU10, qs: qs.map(q => q.wordId), pos: DEYU.practicePosInfo() };
        }""")
        print("cross-unit:", cross)
        check(cross["qs"][0] == cross["lastU10"] and cross["qs"][1] == "u11-01", "默写跨单元自动接下一单元")

        # 9) 移动端不溢出
        m = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        mp = await m.new_page()
        await mp.goto(BASE, wait_until="networkidle")
        ov = await mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        check(ov, "移动端首页不横向溢出")
        await mp.goto(BASE + "memorize", wait_until="networkidle")
        ov2 = await mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        check(ov2, "移动端墨墨页不横向溢出")
        await mp.screenshot(path=os.path.join(OUT, "mobile_memo_14units.png"), full_page=True)

        check(not errs, "无页面/控制台报错 " + str(errs[:3]))
        print("ALL PASS")
        await b.close()


asyncio.run(main())
