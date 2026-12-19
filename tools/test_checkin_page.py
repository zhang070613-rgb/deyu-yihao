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
        await page.goto(BASE + "memorize", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")

        # 场景：dailyLearn=2，1 个到期复习 + 1 个新词；另埋 1 个“会话中途刚到期”的词（模拟多出来的复习任务）
        await page.evaluate("""() => {
          DEYU.state.settings.dailyLearn = 2; DEYU.state.settings.dailyNew = 2;
          const now = Date.now(), yday = DEYU.dayKey(new Date(now - 86400000*2));
          const mk = (id, due) => ({ seen:true, right:2, wrong:0, last: now-86400000*2, firstDay:yday, lastDay:yday, repeatToday:false, suspended:false, debt:0, debtDay:yday,
            fsrs:{ due: due, stability: 2, difficulty: 5, scheduled_days: 2, reps: 2, lapses: 0, learning_steps: 0, state: 2, last_review: now-86400000*2 }, due: due });
          DEYU.state.vocab['u1-05'] = mk('u1-05', now - 3600000);
          DEYU.state.vocab['u1-07'] = mk('u1-07', now + 3600000); // 现在还没到期
          DEYU.save();
        }""")
        await page.reload(wait_until="networkidle")
        await page.click('[data-action="start-memo"]'); await page.wait_for_timeout(300)
        print("queue:", await page.evaluate("App.memo.queue"))
        # 第一张：认识
        await page.click(".memo-card"); await page.wait_for_timeout(90)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(220)
        # 模拟 u1-07 在会话中途到期
        await page.evaluate("(() => { const p=DEYU.state.vocab['u1-07']; p.due = Date.now()-1000; p.fsrs.due = p.due; DEYU.save(); })()")
        # 第二张：认识 → 背完
        await page.click(".memo-card"); await page.wait_for_timeout(90)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(300)
        txt = await page.locator(".result-wrap").inner_text()
        mc = await page.evaluate("(() => { const m=DEYU.memoCounts('all'); return {due:m.due, doneToday:m.doneToday, newRemaining:m.newRemaining, dl:m.dailyLearn}; })()")
        print("after completion counts:", mc)
        print("check-in page title:", (await page.locator(".result-wrap h2").inner_text()), "| checkin card:", await page.locator(".checkin-card").count(), "| check-in btn:", await page.locator('.checkin-card [data-action="check-in"]').count())
        print("stray due note present:", "另有 1 个词刚到复习时间" in txt, "| free review btn before check-in:", await page.locator('[data-action="start-free-review"]').count())
        await page.screenshot(path=os.path.join(OUT, "checkin_page_before.png"), full_page=True)
        assert await page.locator(".checkin-card").count() == 1
        assert await page.locator('[data-action="start-free-review"]').count() == 0

        # 打卡（拦截 playDing 计数）
        await page.evaluate("(() => { const o = AudioMgr.playDing; AudioMgr.playDing = function(){ window.__ding=(window.__ding||0)+1; return o.apply(this, arguments); }; })()")
        await page.click('.checkin-card [data-action="check-in"]'); await page.wait_for_timeout(350)
        print("after checkin: ding=", await page.evaluate("window.__ding||0"), "| checked card:", await page.locator(".checkin-card.done").count(), "| free review btn:", await page.locator('[data-action="start-free-review"]').count())
        print("actions text:", (await page.locator(".result-actions").inner_text()).replace("\n", " / "))
        await page.screenshot(path=os.path.join(OUT, "checkin_page_after.png"), full_page=True)
        assert await page.locator(".checkin-card.done").count() == 1
        assert await page.locator('[data-action="start-free-review"]').count() == 1

        # 自由复习：不改 FSRS 状态
        await page.click('[data-action="start-free-review"]'); await page.wait_for_timeout(350)
        print("free session note:", await page.locator(".session-note").inner_text() if await page.locator(".session-note").count() else "NONE", "| free flag:", await page.evaluate("App.memo.free"))
        fid = await page.evaluate("App.memo.queue[0]")
        before = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {due:p.due, stab:p.fsrs.stability, lastDay:p.lastDay, debt:p.debt, doneToday:DEYU.memoCounts('all').doneToday}; })(%r)" % fid)
        await page.click(".memo-card"); await page.wait_for_timeout(100)
        await page.click('[data-action="rate-word"][data-val="know"]'); await page.wait_for_timeout(220)
        after = await page.evaluate("(id => { const p=DEYU.state.vocab[id]; return {due:p.due, stab:p.fsrs.stability, lastDay:p.lastDay, debt:p.debt, doneToday:DEYU.memoCounts('all').doneToday}; })(%r)" % fid)
        print("free review does not change FSRS:", before == after, "| before:", before, "| after:", after)
        print("free progress:", (await page.locator(".session-count").inner_text()).strip())
        await page.screenshot(path=os.path.join(OUT, "free_review.png"))

        print("ERRORS:", errs[:8])
        await b.close()


asyncio.run(main())
