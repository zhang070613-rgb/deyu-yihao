#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Netlify 站点（deyu-yihao.netlify.app）现在只做一件事：
自动跳转到唯一主站 GitHub Pages（https://zhang070613-rgb.github.io/deyu-yihao/），
保证两个域名下是同一份学习进度（localStorage 按域名隔离，不能分两处存）。

用法：python tools/deploy_netlify.py
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SITE_ID = "337edbc6-a177-4a58-ad42-6760ea126b3e"
TARGET = "https://zhang070613-rgb.github.io/deyu-yihao/"

REDIRECT_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>德语一号 · 正在前往主站</title>
<meta http-equiv="refresh" content="0;url=__TARGET__">
<script>
(function () {
  var target = "__TARGET__" + (location.search || "") + (location.hash || "");
  location.replace(target);
})();
</script>
<style>
  body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; display: grid; place-items: center;
    min-height: 100vh; margin: 0; background: #fff; color: #1d1d1f; text-align: center; }
  a { color: #0071e3; font-weight: 600; }
</style>
</head>
<body>
  <div>
    <p>正在前往「德语一号」主站…</p>
    <p><a href="__TARGET__">点这里如果没自动跳转</a></p>
  </div>
</body>
</html>
"""


def build_dist():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    with open(os.path.join(DIST, "index.html"), "w", encoding="utf-8") as f:
        f.write(REDIRECT_HTML.replace("__TARGET__", TARGET))
    print("dist ready: redirect to", TARGET)


def main():
    build_dist()
    cmd = "netlify deploy --prod --dir=dist --site " + SITE_ID
    print("running:", cmd)
    r = subprocess.run(cmd, cwd=ROOT, shell=True)
    if r.returncode != 0:
        print("deploy failed, exit", r.returncode)
        sys.exit(r.returncode)
    print("done -> Netlify now redirects to", TARGET)


if __name__ == "__main__":
    main()
