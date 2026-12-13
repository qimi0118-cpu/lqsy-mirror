#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取某次运行的页面，找出失败的步骤与关键报错文本"""
import re
import sys
import urllib.request

RUN = sys.argv[1] if len(sys.argv) > 1 else "49108808659"
URL = f"https://github.com/qimi0118-cpu/lqsy-mirror/actions/runs/{RUN}"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}

html = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=40).read().decode("utf-8", "ignore")
print("页面大小:", len(html))

text = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
text = re.sub(r"<style.*?</style>", " ", text, flags=re.S)
text = re.sub(r"<[^>]+>", "\n", text)
lines = [l.strip() for l in text.split("\n") if l.strip()]

KEY = ("失败", "错误", "Error", "error", "Failure", "failure", "cancelled",
       "安装", "抓取", "生成", "校验", "打包", "发布", "冒烟", "汇总", "记录")
seen = []
for i, l in enumerate(lines):
    if any(k in l for k in KEY) and len(l) < 160:
        if l not in seen:
            seen.append(l)
for l in seen[:60]:
    print(" ", l)
