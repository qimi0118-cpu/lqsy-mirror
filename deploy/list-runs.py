#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出仓库最近的工作流运行（读页面嵌入数据，不占用 API 配额）"""
import json
import re
import urllib.request

URL = "https://github.com/qimi0118-cpu/lqsy-mirror/actions"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}

html = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=40).read().decode("utf-8", "ignore")
blobs = re.findall(r'<script type="application/json" data-target="react-app\.embeddedData">(.*?)</script>',
                   html, re.S)
for blob in blobs:
    d = json.loads(blob)
    runs = (d.get("payload", {}).get("allWorkflowRunsRoute", {}) or {}).get("workflowRuns")
    if not runs:
        continue
    for r in runs:
        st = r.get("state", {})
        tm = r.get("timing", {})
        print(f"#{r.get('runNumber')}  {st.get('status'):38} {tm.get('text'):20} "
              f"{r.get('createdAt', {}).get('timestamp')}  {r.get('description', {}).get('primaryText')}")
        print(f"     {r.get('runUrl')}")
    break
else:
    print("没找到运行列表")
