#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
德语一号 · 账号 + 进度同步小后端
- 纯 Python 标准库（无第三方依赖）：ThreadingHTTPServer + SQLite
- 邮箱 + 密码注册登录（PBKDF2 加盐哈希），登录发 Bearer token（存哈希，60 天有效）
- GET/PUT /api/state：整份学习进度 JSON（前端 deyu1_state_v1）+ version 乐观锁（冲突返回 409 + 云端最新版）
- 只允许白名单 Origin（GitHub Pages 在线站 + 本机测试）跨域
- 生产环境由 nginx 做 HTTPS（Let's Encrypt IP 证书）反代到 127.0.0.1:8787

运行：python3 dyu_server.py   （环境变量：DYU_PORT / DYU_DB / DYU_ORIGINS / DYU_HOST）
"""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DYU_DATA_DIR", os.path.join(ROOT, "data"))
DB_PATH = os.environ.get("DYU_DB", os.path.join(DATA_DIR, "dyu.db"))
HOST = os.environ.get("DYU_HOST", "127.0.0.1")
PORT = int(os.environ.get("DYU_PORT", "8787"))
ALLOW_ORIGINS = [o.strip() for o in os.environ.get(
    "DYU_ORIGINS",
    "https://zhang070613-rgb.github.io,http://127.0.0.1:8765,http://localhost:8765",
).split(",") if o.strip()]
TOKEN_DAYS = 60
MAX_BODY = 4 * 1024 * 1024  # 4MB 够存整份进度 JSON
PBKDF2_ROUNDS = 200_000
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
DAY_MS = 86400 * 1000

_db_lock = threading.Lock()
_rate_lock = threading.Lock()
_rate = {}  # ip -> [timestamps]  —— 登录/注册限速（每 5 分钟最多 20 次）


def now_ms():
    return int(time.time() * 1000)


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    with _db_lock:
        conn = get_db()
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            pw_hash TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS progress (
            user_id INTEGER PRIMARY KEY,
            state_json TEXT NOT NULL,
            version INTEGER NOT NULL DEFAULT 1,
            updated_at INTEGER NOT NULL
        );
        """)
        conn.commit()
        conn.close()


def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)
    return salt.hex() + ":" + dk.hex()


def verify_password(password, stored):
    try:
        salt_hex, dk_hex = stored.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)
        return secrets.compare_digest(dk.hex(), dk_hex)
    except Exception:
        return False


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def norm_email(email):
    return str(email or "").strip().lower()


def rate_ok(scope, ip, limit=20, window=300):
    now = time.time()
    with _rate_lock:
        key = (scope, ip)
        arr = [t for t in _rate.get(key, []) if now - t < window]
        if len(arr) >= limit:
            _rate[key] = arr
            return False
        arr.append(now)
        _rate[key] = arr
        return True


class Handler(BaseHTTPRequestHandler):
    server_version = "DyuSync/1.0"
    protocol_version = "HTTP/1.1"

    # ---------- 基础 ----------
    def _origin(self):
        origin = self.headers.get("Origin", "")
        if origin in ALLOW_ORIGINS:
            return origin
        return ""

    def _cors_headers(self):
        origin = self._origin()
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._cors_headers()
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _err(self, code, err, message):
        self._send(code, {"error": err, "message": message})

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except Exception:
            length = 0
        if length <= 0:
            return {}
        if length > MAX_BODY:
            raise ValueError("too_large")
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("bad_json")
        return data

    def _client_ip(self):
        # 经过本机 nginx 反代时信任它写进来的 X-Real-IP，这样限速才是按真实客户端 IP 算的
        ip = self.client_address[0]
        if ip in ("127.0.0.1", "::1"):
            fwd = (self.headers.get("X-Real-IP") or "").strip()
            if fwd and len(fwd) <= 64:
                return fwd
        return ip

    def _auth_user(self):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return None
        token = auth[7:].strip()
        if not token:
            return None
        th = hash_token(token)
        conn = get_db()
        try:
            row = conn.execute(
                "SELECT s.user_id, s.expires_at, u.email, u.created_at FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
                (th,),
            ).fetchone()
            if not row:
                return None
            if row["expires_at"] < now_ms():
                conn.execute("DELETE FROM sessions WHERE token_hash = ?", (th,))
                conn.commit()
                return None
            return {"id": row["user_id"], "email": row["email"], "created_at": row["created_at"]}
        finally:
            conn.close()

    def _issue_token(self, user_id):
        token = secrets.token_urlsafe(32)
        now = now_ms()
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (hash_token(token), user_id, now, now + TOKEN_DAYS * DAY_MS),
            )
            conn.commit()
        finally:
            conn.close()
        return token

    # ---------- 路由 ----------
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self._cors_headers()
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/health":
            return self._send(200, {"ok": True, "time": now_ms()})
        if path == "/api/me":
            user = self._auth_user()
            if not user:
                return self._err(401, "unauthorized", "未登录或登录已过期")
            return self._send(200, {"user": user})
        if path == "/api/state":
            user = self._auth_user()
            if not user:
                return self._err(401, "unauthorized", "未登录或登录已过期")
            conn = get_db()
            try:
                row = conn.execute("SELECT state_json, version, updated_at FROM progress WHERE user_id = ?", (user["id"],)).fetchone()
            finally:
                conn.close()
            if not row:
                return self._send(200, {"state": None, "version": 0, "updated_at": 0})
            return self._send(200, {"state": json.loads(row["state_json"]), "version": row["version"], "updated_at": row["updated_at"]})
        return self._err(404, "not_found", "接口不存在")

    def do_POST(self):
        path = self.path.split("?")[0]
        if path == "/api/register":
            return self._register()
        if path == "/api/login":
            return self._login()
        if path == "/api/logout":
            return self._logout()
        return self._err(404, "not_found", "接口不存在")

    def do_PUT(self):
        path = self.path.split("?")[0]
        if path == "/api/state":
            return self._put_state()
        return self._err(404, "not_found", "接口不存在")

    # ---------- 接口实现 ----------
    def _register(self):
        ip = self._client_ip()
        if not rate_ok("register", ip, 10, 3600):
            return self._err(429, "rate_limited", "注册太频繁，请稍后再试")
        try:
            data = self._read_json()
        except ValueError as e:
            if str(e) == "too_large":
                return self._err(413, "too_large", "提交内容过大")
            return self._err(400, "bad_json", "请求格式不对")
        email = norm_email(data.get("email"))
        password = str(data.get("password") or "")
        if not EMAIL_RE.match(email) or len(email) > 120:
            return self._err(400, "invalid_email", "邮箱格式不对")
        if len(password) < 6 or len(password) > 100:
            return self._err(400, "weak_password", "密码至少 6 位")
        state = data.get("state")
        if state is not None and not isinstance(state, dict):
            return self._err(400, "bad_state", "进度数据格式不对")
        pw_hash = hash_password(password)
        now = now_ms()
        with _db_lock:
            conn = get_db()
            try:
                exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
                if exists:
                    return self._err(409, "email_taken", "这个邮箱已经注册过了，直接登录即可")
                cur = conn.execute("INSERT INTO users (email, pw_hash, created_at) VALUES (?, ?, ?)", (email, pw_hash, now))
                user_id = cur.lastrowid
                if state is not None:
                    conn.execute(
                        "INSERT INTO progress (user_id, state_json, version, updated_at) VALUES (?, ?, 1, ?)",
                        (user_id, json.dumps(state, ensure_ascii=False), now),
                    )
                conn.commit()
            finally:
                conn.close()
        token = self._issue_token(user_id)
        return self._send(200, {"token": token, "user": {"id": user_id, "email": email, "created_at": now}})

    def _login(self):
        ip = self._client_ip()
        if not rate_ok("login", ip, 20, 300):
            return self._err(429, "rate_limited", "登录尝试太频繁，请过几分钟再试")
        try:
            data = self._read_json()
        except ValueError:
            return self._err(400, "bad_json", "请求格式不对")
        email = norm_email(data.get("email"))
        password = str(data.get("password") or "")
        if not email or not password:
            return self._err(400, "missing_fields", "请填邮箱和密码")
        conn = get_db()
        try:
            row = conn.execute("SELECT id, email, pw_hash, created_at FROM users WHERE email = ?", (email,)).fetchone()
        finally:
            conn.close()
        if not row or not verify_password(password, row["pw_hash"]):
            return self._err(401, "bad_credentials", "邮箱或密码不对")
        token = self._issue_token(row["id"])
        return self._send(200, {"token": token, "user": {"id": row["id"], "email": row["email"], "created_at": row["created_at"]}})

    def _logout(self):
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            th = hash_token(auth[7:].strip())
            conn = get_db()
            try:
                conn.execute("DELETE FROM sessions WHERE token_hash = ?", (th,))
                conn.commit()
            finally:
                conn.close()
        return self._send(200, {"ok": True})

    def _put_state(self):
        user = self._auth_user()
        if not user:
            return self._err(401, "unauthorized", "未登录或登录已过期")
        try:
            data = self._read_json()
        except ValueError as e:
            if str(e) == "too_large":
                return self._err(413, "too_large", "进度数据过大")
            return self._err(400, "bad_json", "请求格式不对")
        state = data.get("state")
        try:
            base_version = int(data.get("baseVersion") or 0)
        except Exception:
            base_version = -1
        if not isinstance(state, dict) or base_version < 0:
            return self._err(400, "bad_state", "进度数据格式不对")
        now = now_ms()
        with _db_lock:
            conn = get_db()
            try:
                row = conn.execute("SELECT state_json, version, updated_at FROM progress WHERE user_id = ?", (user["id"],)).fetchone()
                if not row:
                    if base_version != 0:
                        return self._err(409, "conflict", "云端进度已变化，请刷新后重试")
                    conn.execute(
                        "INSERT INTO progress (user_id, state_json, version, updated_at) VALUES (?, ?, 1, ?)",
                        (user["id"], json.dumps(state, ensure_ascii=False), now),
                    )
                    conn.commit()
                    return self._send(200, {"version": 1, "updated_at": now})
                if row["version"] != base_version:
                    return self._send(409, {
                        "error": "conflict",
                        "message": "云端进度已更新",
                        "version": row["version"],
                        "updated_at": row["updated_at"],
                        "state": json.loads(row["state_json"]),
                    })
                new_version = row["version"] + 1
                conn.execute(
                    "UPDATE progress SET state_json = ?, version = ?, updated_at = ? WHERE user_id = ?",
                    (json.dumps(state, ensure_ascii=False), new_version, now, user["id"]),
                )
                conn.commit()
                return self._send(200, {"version": new_version, "updated_at": now})
            finally:
                conn.close()

    def log_message(self, fmt, *args):
        # 生产环境 Nginx 有访问日志，这里精简输出
        pass


def main():
    init_db()
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print("dyu_server listening on http://%s:%d  db=%s" % (HOST, PORT, DB_PATH), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
