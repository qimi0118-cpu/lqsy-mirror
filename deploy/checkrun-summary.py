#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取 check-run 的 output.summary（工作流写进 STEP_SUMMARY 的失败诊断）"""
import json
import sys
import urllib.request

SHA = sys.argv[1] if len(sys.argv) > 1 else "3edeb841a1aa1223683a4172ecfaa2e67390ada8"
url = f"https://r.jina.ai/https://api.github.com/repos/qimi0118-cpu/lqsy-mirror/commits/{SHA}/check-runs"

raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                             timeout=90).read().decode("utf-8", "ignore")
data = json.loads(raw[raw.find("{"):])
print("check runs:", data.get("total_count"))
for cr in data.get("check_runs", []):
    out = cr.get("output") or {}
    print("=" * 60)
    print("名称:", cr.get("name"), "| 结论:", cr.get("conclusion"))
    print("标题:", out.get("title"))
    summ = out.get("summary") or ""
    print("摘要长度:", len(summ))
    if summ:
        print("-" * 60)
        print(summ[:2500])
