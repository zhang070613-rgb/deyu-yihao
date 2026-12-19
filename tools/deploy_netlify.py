#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键部署到 Netlify（国内直连）：
  1. 把站点文件（index.html / css / js / audio）复制到 dist/
  2. 调用 netlify CLI 发布到站点 deyu-yihao
用法：python tools/deploy_netlify.py
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SITE_ID = "337edbc6-a177-4a58-ad42-6760ea126b3e"
URL = "https://deyu-yihao.netlify.app/"


def build_dist():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    shutil.copy2(os.path.join(ROOT, "index.html"), DIST)
    for d in ("css", "js", "audio"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(DIST, d))
    n = sum(len(f) for _, _, f in os.walk(DIST))
    print("dist ready:", n, "files")


def main():
    build_dist()
    cmd = "netlify deploy --prod --dir=dist --site " + SITE_ID
    print("running:", cmd)
    r = subprocess.run(cmd, cwd=ROOT, shell=True)
    if r.returncode != 0:
        print("deploy failed, exit", r.returncode)
        sys.exit(r.returncode)
    print("done ->", URL)


if __name__ == "__main__":
    main()
