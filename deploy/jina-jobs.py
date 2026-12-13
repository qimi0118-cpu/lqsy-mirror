#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通过文本代理读取 GitHub Actions 运行详情（绕过本机 API 配额）"""
import json
import re
import sys
import urllib.request

RUN = sys.argv[1] if len(sys.argv) > 1 else "49110134684"
url = f"https://r.jina.ai/https://api.github.com/repos/qimi0118-cpu/lqsy-mirror/actions/runs/{RUN}/jobs"

raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                             timeout=90).read().decode("utf-8", "ignore")
i = raw.find("{")
data = json.loads(raw[i:])

for j in data["jobs"]:
    print(f"任务 {j['name']}  {j['status']}/{j['conclusion']}  "
          f"{j['started_at']} → {j['completed_at']}")
    for s in j["steps"]:
        print(f"  [{s['conclusion']:7}] {s['name'][:40]:42} {s['started_at']} → {s['completed_at']}")
