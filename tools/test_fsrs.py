import asyncio, os, json, time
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
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        print("FSRS loaded:", await page.evaluate("!!window.FSRS"), "| scheduler:", await page.evaluate("!!DEYU.fsrsScheduler"))
        print("setup text sample:", (await page.locator(".page-sub").inner_text())[:80])
        await page.screenshot(path=os.path.join(OUT, "fsrs_setup.png"), full_page=True)

        # dailyLearn = 3
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("3"); await inp.press("Enter"); await page.wait_for_timeout(300)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(350)
        print("session:", (await page.locator(".session-count").inner_text()).strip(), "| queue:", await page.evaluate("App.memo.queue"))
        ids = await page.evaluate("App.memo.queue.slice(0,3)")

        # 1) word0 -> 认识 (Good)
        await page.click(".memo-card"); await page.wait_for_timeout(120)
        await page.screenshot(path=os.path.join(OUT, "fsrs_card_back.png"))
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        s0 = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {stability:+p.fsrs.stability.toFixed(3), difficulty:+p.fsrs.difficulty.toFixed(2), days:p.fsrs.scheduled_days, state:p.fsrs.state, dueInH: Math.round((p.fsrs.due-Date.now())/3600000), repeat:p.repeatToday, lastDay:p.lastDay}; })(%r)" % ids[0])
        print("KNOW (new, Good):", s0, "| progress:", (await page.locator(".session-count").inner_text()).strip())

        # 2) word1 -> 模糊 (Hard)
        await page.click(".memo-card"); await page.wait_for_timeout(120)
        await page.click('[data-action="rate-word"][data-val="fuzzy"]'); await page.wait_for_timeout(250)
        s1a = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {stability:+p.fsrs.stability.toFixed(3), difficulty:+p.fsrs.difficulty.toFixed(2), days:p.fsrs.scheduled_days, dueInH: Math.round((p.fsrs.due-Date.now())/3600000), repeat:p.repeatToday}; })(%r)" % ids[1])
        print("FUZZY (new, Hard):", s1a, "| progress:", (await page.locator(".session-count").inner_text()).strip(), "| tail requeued:", await page.evaluate("App.memo.queue[App.memo.queue.length-1]===%r" % ids[1]))

        # 3) word2 -> 忘记 (Again)
        await page.click(".memo-card"); await page.wait_for_timeout(120)
        await page.click('[data-action="rate-word"][data-val="forget"]'); await page.wait_for_timeout(250)
        s2a = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {stability:+p.fsrs.stability.toFixed(3), difficulty:+p.fsrs.difficulty.toFixed(2), days:p.fsrs.scheduled_days, dueInH: Math.round((p.fsrs.due-Date.now())/3600000), repeat:p.repeatToday}; })(%r)" % ids[2])
        print("FORGET (new, Again):", s2a, "| progress:", (await page.locator(".session-count").inner_text()).strip(), "| tail:", await page.evaluate("App.memo.queue[App.memo.queue.length-1]===%r" % ids[2]))

        # 4) same-day repeats: next should be word1 then word2; rate know
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        print("next card after requeues is word1?", cur == ids[1])
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(220)
        s1b = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {stability:+p.fsrs.stability.toFixed(3), days:p.fsrs.scheduled_days, repeat:p.repeatToday, firstRating:p.firstRatingToday}; })(%r)" % ids[1])
        print("same-day KNOW on fuzzy word:", s1b, "| progress:", (await page.locator(".session-count").inner_text()).strip())
        cur = await page.evaluate("App.memo.queue[App.memo.idx]")
        print("next card is word2?", cur == ids[2])
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        s2b = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {stability:+p.fsrs.stability.toFixed(3), days:p.fsrs.scheduled_days, repeat:p.repeatToday, debt:p.debt, firstRating:p.firstRatingToday}; })(%r)" % ids[2])
        print("same-day KNOW #1 on forget word (debt 2->1):", s2b, "| progress:", (await page.locator(".session-count").inner_text()).strip())
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(250)
        s2c = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {stability:+p.fsrs.stability.toFixed(3), days:p.fsrs.scheduled_days, repeat:p.repeatToday, debt:p.debt}; })(%r)" % ids[2])
        print("same-day KNOW #2 on forget word (debt 1->0):", s2c, "| summary visible:", await page.locator(".result-wrap").count())
        print("same-day did NOT change long-term (word1, word2):", s1a["stability"] == s1b["stability"] and s2a["stability"] == s2b["stability"] == s2c["stability"])
        print("summary visible:", await page.locator(".result-wrap").count(), "| tiles:", await page.locator(".memo-summary-nums div").count())
        await page.screenshot(path=os.path.join(OUT, "fsrs_summary.png"), full_page=True)

        # 5) 熟知 (suspend)
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        inp = page.locator('.num-input[data-setting="dailyLearn"]')
        await inp.fill("2"); await inp.press("Enter"); await page.wait_for_timeout(250)
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        w0 = await page.evaluate("App.memo.queue[0]")
        await page.click(".memo-card"); await page.wait_for_timeout(120)
        await page.screenshot(path=os.path.join(OUT, "fsrs_buttons.png"))
        await page.click('.rate-suspend'); await page.wait_for_timeout(250)
        print("suspend confirm modal:", await page.locator(".modal").count())
        await page.click('[data-action="modal-ok"]'); await page.wait_for_timeout(300)
        sus = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {suspended:p.suspended, repeat:p.repeatToday, mastered:DEYU.isMastered(p)}; })(%r)" % w0)
        print("after suspend:", sus, "| progress:", (await page.locator(".session-count").inner_text()).strip())
        # finish remaining word know
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(200)
        print("suspended excluded from queue:", await page.evaluate("(id => !DEYU.buildMemorizeQueue('all').ids.includes(id))( %r )" % w0))

        # 6) daily plan = reviews + new (复习优先)
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.evaluate("""() => {
          DEYU.state.settings.dailyLearn = 5; DEYU.state.settings.dailyNew = 5;
          const now = Date.now(), y = DEYU.dateKey(new Date(now - 86400000*2));
          ['u1-05','u1-06'].forEach((id,i) => {
            DEYU.state.vocab[id] = { seen:true, right:2, wrong:0, last: now-86400000*2, firstDay:y, lastDay:y, repeatToday:false, suspended:false,
              fsrs:{ due: now - 3600000*(i+1), stability: 2, difficulty: 5, scheduled_days: 2, reps: 2, lapses: 0, learning_steps: 0, state: 2, last_review: now-86400000*2 }, due: now - 3600000*(i+1) };
          });
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        mc = await page.evaluate("DEYU.memoCounts('all')")
        q = await page.evaluate("DEYU.buildMemorizeQueue('all')")
        print("plan with dailyLearn=5, due=2 -> counts:", {k: mc[k] for k in ["due","newRemaining","newDone","dailyLearn"]}, "| queue len:", len(q["ids"]), "| first two are due:", q["ids"][:2] == ["u1-05","u1-06"])
        await page.screenshot(path=os.path.join(OUT, "fsrs_plan.png"), full_page=True)

        # 7) old state migration (fixed stage -> FSRS)
        old = {"v":1,"vocab":{"u1-01":{"stage":7,"box":4,"due":int(time.time()*1000)+7*86400000,"seen":True,"right":4,"wrong":0,"last":int(time.time()*1000),"firstDay":"2026-12-19"}},"wrongVocab":{},"wrongGrammar":{},"grammar":{},"daily":{},"exams":[],"settings":{"dailyLearn":30,"dailyNew":30,"practiceCount":10,"examCount":20,"scope":"all","mode":"listen-de","rate":0.9}}
        await page.evaluate("s => localStorage.setItem('deyu1_state_v1', JSON.stringify(s))", old)
        await page.reload(wait_until="networkidle")
        mig = await page.evaluate("(() => { const p=DEYU.state.vocab['u1-01']; return {fsrs:!!p.fsrs, stability:p.fsrs.stability, state:p.fsrs.state, dueDays: Math.round((p.fsrs.due-Date.now())/86400000), mastered:DEYU.isMastered(p), dl:DEYU.dailyLearn()}; })()")
        print("old state migration:", mig)
        print("ERRORS:", errs[:10])
        await b.close()


asyncio.run(main())
