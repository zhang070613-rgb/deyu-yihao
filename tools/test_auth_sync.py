# -*- coding: utf-8 -*-
# 账号登录 + 云同步 + 「我的」用户界面 端到端测试
# 需要先起本地静态站（127.0.0.1:8765），本脚本会自己起一个临时后端（127.0.0.1:8787 + 临时 SQLite）
import asyncio, json, os, subprocess, sys, tempfile, time, urllib.request
from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "http://127.0.0.1:8765/#/"
API = "http://127.0.0.1:8787"
OUT = os.path.join(os.environ.get("TEMP", "."), "deyu_shots_v2")
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def api_get_state(token):
    req = urllib.request.Request(API + "/api/state", headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def start_backend():
    tmp = tempfile.mkdtemp(prefix="dyu_auth_")
    env = dict(os.environ)
    env["DYU_PORT"] = "8787"
    env["DYU_DB"] = os.path.join(tmp, "dyu.db")
    env["DYU_ORIGINS"] = "http://127.0.0.1:8765,http://localhost:8765,https://zhang070613-rgb.github.io"
    proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "server", "dyu_server.py")], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            with urllib.request.urlopen(API + "/api/health", timeout=3):
                return proc
        except Exception:
            time.sleep(0.15)
    raise RuntimeError("local backend failed to start")


async def make_png(path, color=(255, 180, 0)):
    img = Image.new("RGB", (240, 160), color)
    img.save(path)


async def main():
    backend = start_backend()
    email = "sync%d@example.com" % int(time.time())
    password = "test123456"
    png = os.path.join(tempfile.mkdtemp(prefix="dyu_png_"), "avatar.png")
    await make_png(png)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        errs = []

        # ============ 设备 A（电脑） ============
        ctxA = await b.new_context(viewport={"width": 1440, "height": 960})
        A = await ctxA.new_page()
        A.on("pageerror", lambda e: errs.append("A PAGEERROR: " + str(e)))
        A.on("console", lambda m: errs.append("A CONSOLE: " + m.text) if m.type == "error" else None)
        await A.goto(BASE, wait_until="networkidle")
        await A.evaluate("localStorage.clear()")
        await A.reload(wait_until="networkidle")
        await A.wait_for_timeout(300)

        print("== 1. 顶部有登录入口；未登录时 我的 页显示 登录/注册 ==")
        check(await A.locator(".topbar .account-chip.login-chip").count() == 1, "顶栏右侧出现「登录」按钮")
        await A.click(".topbar .account-chip")
        await A.wait_for_timeout(300)
        check("#/account" in A.url and "登录 / 注册" in await A.locator("h1").inner_text(), "点登录 → #/account 登录/注册页")
        check(await A.locator("#auth-email").count() == 1 and await A.locator("#auth-password").count() == 1, "有邮箱、密码输入框")

        print("== 2. 先在本机学一点（1 个词背会）→ 注册 → 本机进度上传云端 ==")
        await A.goto(BASE + "memorize", wait_until="networkidle")
        await A.wait_for_timeout(250)
        await A.click('[data-action="start-memo"]')
        await A.wait_for_timeout(300)
        w0 = await A.evaluate("App.memo.queue[App.memo.idx]")
        await A.click(".memo-card"); await A.wait_for_timeout(150)
        await A.click('[data-action="rate-word"][data-val="know"]'); await A.wait_for_timeout(250)
        await A.goto(BASE + "account", wait_until="networkidle")
        await A.wait_for_timeout(250)
        await A.click('[data-action="auth-mode"][data-val="register"]')
        await A.wait_for_timeout(150)
        await A.fill("#auth-email", email)
        await A.fill("#auth-password", "123")
        await A.click('[data-action="auth-submit"]'); await A.wait_for_timeout(250)
        check("密码至少 6 位" in await A.locator("main").inner_text(), "密码太短给出提示（不发请求）")
        await A.fill("#auth-password", password)
        await A.click('[data-action="auth-submit"]')
        await A.wait_for_selector(".account-profile", timeout=8000)
        await A.wait_for_timeout(300)
        ae = await A.evaluate("({ auth: !!App.auth, ver: (JSON.parse(localStorage.getItem('deyu1_sync_v1')||'{}')).version, status: App.syncState.status })")
        check(ae["auth"] is True and ae["ver"] == 1 and ae["status"] == "ok", "注册成功：已登录 + 进度以 v1 上传：" + str(ae))
        token = await A.evaluate("App.auth.token")
        srv = api_get_state(token)
        check(srv["version"] == 1 and srv["state"]["vocab"].get(w0, {}).get("learned") is True, "云端已保存本机的背词进度（" + w0 + "）")
        check("已同步" in await A.locator("#sync-status").inner_text(), "同步状态显示：已同步")
        check("张家瑞" not in await A.locator("main").inner_text(), "资料还没填")

        print("== 3. 我的页：设置用户名称 / 称谓 / 上传头像 → 自动同步 ==")
        await A.fill("#profile-name", "张家瑞")
        await A.fill("#profile-nickname", "小瑞同学")
        await A.click('[data-action="save-profile"]')
        await A.wait_for_timeout(200)
        check(await A.input_value("#profile-name") == "张家瑞" and await A.input_value("#profile-nickname") == "小瑞同学", "保存后输入框保留资料")
        t = await A.evaluate("document.querySelector('.topbar .account-chip-name').innerText")
        check(t == "小瑞同学", "顶栏账号胶囊显示称谓：小瑞同学（称谓优先）")
        await A.set_input_files("#avatar-file", png)
        await A.wait_for_timeout(600)
        av = await A.evaluate("(DEYU.state.profile.avatar || '').slice(0, 30)")
        check(av.startswith("data:image/jpeg;base64,"), "上传头像 → 裁剪压缩成 192×192 JPEG dataURL")
        check(await A.locator(".account-avatar .avatar img").count() == 1, "我的页显示头像图片")
        check(await A.locator(".topbar .account-chip .avatar img").count() == 1, "顶栏胶囊也显示头像")
        # 等防抖自动上传（1.2s + 网络）
        await A.wait_for_timeout(2200)
        srv = api_get_state(token)
        prof = srv["state"].get("profile", {})
        check(srv["version"] >= 2 and prof.get("name") == "张家瑞" and prof.get("nickname") == "小瑞同学" and prof.get("avatar", "").startswith("data:image/jpeg"), "名称/称谓/头像已自动上传云端（v%d）" % srv["version"])
        await A.screenshot(path=os.path.join(OUT, "80_account_profile.png"), full_page=True)

        # ============ 设备 B（手机 / 全新浏览器） ============
        print("== 4. 设备 B（全新浏览器）登录同一邮箱 → 自动拉取云端进度与资料 ==")
        ctxB = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        B = await ctxB.new_page()
        B.on("pageerror", lambda e: errs.append("B PAGEERROR: " + str(e)))
        B.on("console", lambda m: errs.append("B CONSOLE: " + m.text) if m.type == "error" else None)
        await B.goto(BASE + "account", wait_until="networkidle")
        await B.wait_for_timeout(300)
        check(await B.evaluate("Object.keys(DEYU.state.vocab).length") == 0, "设备 B 一开始进度为空（手机进度为 0 的问题复现）")
        await B.fill("#auth-email", email)
        await B.fill("#auth-password", password)
        await B.click('[data-action="auth-submit"]')
        await B.wait_for_selector(".account-profile", timeout=8000)
        await B.wait_for_timeout(500)
        be = await B.evaluate("({ learned: DEYU.learnedCount(), name: DEYU.state.profile.name, nick: DEYU.state.profile.nickname, hasAv: (DEYU.state.profile.avatar||'').length > 100, w0: !!DEYU.state.vocab[%r] })" % w0)
        check(be["learned"] >= 1 and be["w0"] is True, "设备 B 登录后自动拿到云端背词进度（已背 %d 词）" % be["learned"])
        check(be["name"] == "张家瑞" and be["nick"] == "小瑞同学" and be["hasAv"], "设备 B 同步到头像 / 名称 / 称谓")
        check(await B.locator(".topbar .account-chip-name").inner_text() == "小瑞同学", "手机顶栏显示账号胶囊")
        sw = await B.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw[0] <= sw[1], "手机端 我的 页无横向溢出：" + str(sw))
        await B.screenshot(path=os.path.join(OUT, "81_account_mobile_b.png"), full_page=True)

        print("== 5. 手机（B）上学一点 → 自动上传 → 电脑（A）刷新拿到 ==")
        await B.goto(BASE + "practice", wait_until="networkidle")
        await B.wait_for_timeout(300)
        await B.click('.practice-go [data-action="start-practice"]')
        await B.wait_for_timeout(300)
        pword = await B.evaluate("App.practice.qs[0].wordId")
        await B.click(".quiz-kicker .star-btn.star-inline")
        await B.wait_for_timeout(2200)
        srv2 = api_get_state(token)
        check(pword in srv2["state"].get("starPractice", {}), "手机上加星（" + pword + "）已自动上传云端")
        await A.reload(wait_until="networkidle")
        await A.wait_for_timeout(1600)
        a2 = await A.evaluate("({ star: Object.keys(DEYU.state.starPractice || {}), ver: App.syncState.status })")
        check(pword in a2["star"], "电脑（A）重新打开自动拉到手机新增的星标进度")
        check(await A.locator(".topbar .account-chip-name").inner_text() == "小瑞同学", "电脑端资料保持同步")

        print("== 6. 冲突：新设备 C 本机已有进度再登录同一账号 → 弹窗选择 ==")
        ctxC = await b.new_context(viewport={"width": 1440, "height": 960})
        C = await ctxC.new_page()
        C.on("pageerror", lambda e: errs.append("C PAGEERROR: " + str(e)))
        await C.goto(BASE + "memorize", wait_until="networkidle")
        await C.evaluate("localStorage.clear()"); await C.reload(wait_until="networkidle"); await C.wait_for_timeout(250)
        await C.click('[data-action="start-memo"]'); await C.wait_for_timeout(300)
        cw = await C.evaluate("App.memo.queue[App.memo.idx]")
        await C.click(".memo-card"); await C.wait_for_timeout(150)
        await C.click('[data-action="rate-word"][data-val="know"]'); await C.wait_for_timeout(200)
        await C.goto(BASE + "account", wait_until="networkidle"); await C.wait_for_timeout(200)
        await C.fill("#auth-email", email); await C.fill("#auth-password", password)
        await C.click('[data-action="auth-submit"]')
        await C.wait_for_selector(".modal .modal-title", timeout=8000)
        mtxt = await C.locator(".modal").inner_text()
        check("云端和本机进度不一致" in mtxt and "用云端进度" in mtxt and "用本机进度" in mtxt, "本机有进度时弹窗让选云端 / 本机")
        await C.click('[data-action="sync-use-cloud"]')
        await C.wait_for_timeout(600)
        c2 = await C.evaluate("({ learned: DEYU.learnedCount(), star: Object.keys(DEYU.state.starPractice || {}), nick: DEYU.state.profile.nickname })")
        check(pword in c2["star"] and c2["nick"] == "小瑞同学", "选了「用云端进度」→ 设备 C 采用云端进度（覆盖本机）")

        print("== 7. 退出登录 & 重新登录（同账号自动用云端，不再弹窗） ==")
        await B.goto(BASE + "account", wait_until="networkidle"); await B.wait_for_timeout(250)
        await B.click('[data-action="logout"]'); await B.wait_for_timeout(150)
        await B.click('[data-action="modal-ok"]'); await B.wait_for_timeout(400)
        check(await B.evaluate("!!App.auth") is False and await B.locator("#auth-email").count() == 1, "退出登录 → 回到登录页")
        check(await B.evaluate("Object.keys(DEYU.state.vocab).length") >= 1, "退出后本机进度仍保留")
        await B.fill("#auth-email", email); await B.fill("#auth-password", password)
        await B.click('[data-action="auth-submit"]')
        await B.wait_for_selector(".account-profile", timeout=8000)
        await B.wait_for_timeout(600)
        check(await B.locator(".modal-mask").count() == 0, "重新登录同账号：不弹冲突窗，自动对齐云端")
        be2 = await B.evaluate("({ nick: DEYU.state.profile.nickname, star: Object.keys(DEYU.state.starPractice||{}) })")
        check(be2["nick"] == "小瑞同学" and pword in be2["star"], "重新登录后进度/资料与云端一致")

        print("== 8. 回归：未登录 我的页 + 手机端登录页布局 ==")
        ctxD = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        Dp = await ctxD.new_page()
        await Dp.goto(BASE + "account", wait_until="networkidle"); await Dp.wait_for_timeout(250)
        sw2 = await Dp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw2[0] <= sw2[1], "手机端 登录页 无横向溢出：" + str(sw2))
        await Dp.screenshot(path=os.path.join(OUT, "82_account_login_mobile.png"), full_page=True)
        await Dp.goto(BASE, wait_until="networkidle"); await Dp.wait_for_timeout(200)
        sw3 = await Dp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw3[0] <= sw3[1] and await Dp.locator(".topbar .account-chip.login-chip").count() == 1, "手机端首页顶栏有「登录」且不溢出")

        check(len(errs) == 0, "控制台无报错 " + str(errs[:3]))
        await b.close()
    backend.terminate()
    try:
        backend.wait(timeout=5)
    except Exception:
        backend.kill()
    print("\nRESULT:", "ALL PASS" if not FAIL else ("FAILED %d: %s" % (len(FAIL), FAIL)))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())
