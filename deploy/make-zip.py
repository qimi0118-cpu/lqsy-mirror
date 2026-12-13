#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 dist/ 打成可上传的 zip（保留隐藏文件，根目录直接是 index.html）"""
import os
import sys
import zipfile
import hashlib

base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dist = os.path.join(base, "dist")
out = os.path.join(base, "lqsy-wiki-mirror.zip")

if not os.path.exists(os.path.join(dist, "index.html")):
    print("!! dist/index.html 不存在，先运行 python mirror.py build")
    sys.exit(1)

if os.path.exists(out):
    os.remove(out)

n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, dirs, files in os.walk(dist):
        for f in files:
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, dist).replace("\\", "/"))
            n += 1

size = os.path.getsize(out) / 1048576
sha = hashlib.sha256(open(out, "rb").read()).hexdigest()[:12]
print(f"打包完成: {n} 个文件, {size:.2f} MB, sha256 {sha}")
print(f"输出: {out}")
