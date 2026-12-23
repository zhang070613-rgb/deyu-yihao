# -*- coding: utf-8 -*-
# 后端接口自测：python server/test_server.py（会起一个临时端口 + 临时 SQLite，不碰线上数据）
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 18787
BASE = "http://127.0.0.1:%d" % PORT
ORIGIN = "https://zhang070613-rgb.github.io"
FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def call(method, path, body=None, token=None, origin=ORIGIN):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    if origin:
        req.add_header("Origin", origin)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read().decode("utf-8")
            return r.status, json.loads(raw), dict(r.headers)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        return e.code, json.loads(raw), dict(e.headers)


def main():
    tmpdir = tempfile.mkdtemp(prefix="dyu_test_")
    env = dict(os.environ)
    env["DYU_PORT"] = str(PORT)
    env["DYU_DB"] = os.path.join(tmpdir, "test.db")
    env["DYU_ORIGINS"] = ORIGIN + ",http://127.0.0.1:8765"
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "dyu_server.py")], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        # 等服务器起来
        for _ in range(50):
            try:
                code, body, _ = call("GET", "/api/health")
                if code == 200:
                    break
            except Exception:
                time.sleep(0.1)
        else:
            raise RuntimeError("server did not start")
        print("== 健康检查 / CORS ==")
        code, body, hdrs = call("GET", "/api/health")
        check(code == 200 and body.get("ok") is True, "GET /api/health → ok")
        check(hdrs.get("Access-Control-Allow-Origin") == ORIGIN, "允许 GitHub Pages 来源跨域")
        code, _, hdrs = call("GET", "/api/health", origin="https://evil.example")
        check(hdrs.get("Access-Control-Allow-Origin") is None, "陌生来源不给 CORS 头")

        print("== 注册校验 ==")
        code, body, _ = call("POST", "/api/register", {"email": "not-an-email", "password": "123456"})
        check(code == 400 and body.get("error") == "invalid_email", "非法邮箱 → invalid_email")
        code, body, _ = call("POST", "/api/register", {"email": "a@b.com", "password": "123"})
        check(code == 400 and body.get("error") == "weak_password", "密码太短 → weak_password")
        email = "zhang%d@example.com" % int(time.time() * 1000)
        state0 = {"v": 1, "vocab": {"u1-01": {"seen": True, "learned": True}}, "profile": {"name": "家瑞", "nickname": "小张", "avatar": ""}}
        code, body, _ = call("POST", "/api/register", {"email": email.upper(), "password": "abc123456", "state": state0})
        check(code == 200 and body.get("token") and body["user"]["email"] == email.lower(), "注册成功（邮箱自动转小写）并带初始进度")
        token = body["token"]
        code, body, _ = call("POST", "/api/register", {"email": email, "password": "abc123456"})
        check(code == 409 and body.get("error") == "email_taken", "重复注册 → email_taken")

        print("== 登录 ==")
        code, body, _ = call("POST", "/api/login", {"email": email, "password": "wrong-pass"})
        check(code == 401 and body.get("error") == "bad_credentials", "密码错 → bad_credentials")
        code, body, _ = call("POST", "/api/login", {"email": email, "password": "abc123456"})
        check(code == 200 and body.get("token"), "登录成功拿到 token")
        token = body["token"]
        code, body, _ = call("GET", "/api/me", token=token)
        check(code == 200 and body["user"]["email"] == email, "GET /api/me 返回用户")
        code, body, _ = call("GET", "/api/state", token="bad-token")
        check(code == 401, "坏 token → 401")

        print("== 读 / 写进度 + 版本冲突 ==")
        code, body, _ = call("GET", "/api/state", token=token)
        check(code == 200 and body["version"] == 1 and body["state"]["profile"]["name"] == "家瑞", "注册时带的进度已保存（version 1）")
        state1 = dict(state0); state1["vocab"] = {"u1-01": {"seen": True, "learned": True}, "u1-02": {"seen": True, "learned": True}}
        state1["profile"] = {"name": "张家瑞", "nickname": "瑞瑞", "avatar": "data:image/jpeg;base64,AAAA"}
        code, body, _ = call("PUT", "/api/state", {"state": state1, "baseVersion": 1}, token=token)
        check(code == 200 and body["version"] == 2, "PUT 进度（baseVersion=1）→ version 2")
        code, body, _ = call("GET", "/api/state", token=token)
        check(body["version"] == 2 and body["state"]["profile"]["nickname"] == "瑞瑞" and "u1-02" in body["state"]["vocab"], "GET 读回最新进度 + 资料")
        # 另一台设备拿着旧版本 1 来写 → 409 + 云端最新版返回
        code, body, _ = call("PUT", "/api/state", {"state": {"v": 1, "stale": True}, "baseVersion": 1}, token=token)
        check(code == 409 and body.get("error") == "conflict" and body["version"] == 2 and body["state"]["profile"]["name"] == "张家瑞", "旧版本写入 → 409 并带回云端最新进度")

        print("== 退出登录 ==")
        code, body, _ = call("POST", "/api/logout", token=token)
        check(code == 200, "logout ok")
        code, _, _ = call("GET", "/api/me", token=token)
        check(code == 401, "退出后旧 token 失效")

        # 第二个用户数据互不影响
        email2 = "other%d@example.com" % int(time.time() * 1000)
        code, b2, _ = call("POST", "/api/register", {"email": email2, "password": "xyz123456"})
        t2 = b2["token"]
        code, st2, _ = call("GET", "/api/state", token=t2)
        check(code == 200 and st2["state"] is None and st2["version"] == 0, "另一账号进度为空（互不串）")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
    print("\nRESULT:", "ALL PASS" if not FAIL else "FAILED %d: %s" % (len(FAIL), FAIL))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    main()
