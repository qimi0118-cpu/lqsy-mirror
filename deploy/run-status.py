#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取某次 Actions 运行的各步骤状态（从页面 embeddedData 里取，不消耗 API 配额）"""
import json
import re
import sys
import urllib.request

RUN = sys.argv[1] if len(sys.argv) > 1 else "49108808659"
URL = f"https://github.com/qimi0118-cpu/lqsy-mirror/actions/runs/{RUN}"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}

html = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=40).read().decode("utf-8", "ignore")
blobs = re.findall(r'<script type="application/json" data-target="react-app\.embeddedData">(.*?)</script>',
                   html, re.S)
print("嵌入式数据段:", len(blobs))
for blob in blobs:
    d = json.loads(blob)
    txt = json.dumps(d, ensure_ascii=False)
    if "jobs" not in txt:
        continue
    jobs = d.get("payload", {}).get("checkRunData", {}).get("jobs") or []
    if not jobs:
        # 结构可能不同，退化为搜索
        m = re.findall(r'"name":\s*"([^"]{2,60})",\s*"status":\s*"([A-Z_]+)"', txt)
        print("步骤扫描:", m[:20])
        continue
    for j in jobs:
        print(f"\n任务: {j.get('name')}  状态: {j.get('status')} / {j.get('conclusion')}")
        for s in j.get("steps", []):
            print(f"   - {s.get('name')[:42]:44} {s.get('status')}/{s.get('conclusion')}")
