#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把整站（index.html + css + js + audio）发布到 Netlify 站点 deyu-yihao（https://deyu-yihao.netlify.app/）。

背景：2026-12-31 起 Netlify 与 GitHub Pages（zhang070613-rgb.github.io/deyu-yihao/）两边
都直接发布整站（不再是跳转页）。两边的学习进度靠站内邮箱登录 + 云同步打通
（后端在 Oracle 东京 VPS，CORS 白名单同时放行两个域名）。

用法：python tools/deploy_netlify.py
依赖：netlify CLI 已登录（netlify status 能看到账号）
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SITE_ID = "337edbc6-a177-4a58-ad42-6760ea126b3e"
SITE_FILES = ["index.html", "css", "js", "audio", ".nojekyll"]


def build_dist():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    for name in SITE_FILES:
        src = os.path.join(ROOT, name)
        if not os.path.exists(src):
            continue
        dst = os.path.join(DIST, name)
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    print("dist ready:", DIST)


def main():
    build_dist()
    cmd = "netlify deploy --prod --dir=dist --site " + SITE_ID
    print("running:", cmd)
    r = subprocess.run(cmd, cwd=ROOT, shell=True)
    if r.returncode != 0:
        print("deploy failed, exit", r.returncode)
        sys.exit(r.returncode)
    print("done -> https://deyu-yihao.netlify.app/")


if __name__ == "__main__":
    main()
