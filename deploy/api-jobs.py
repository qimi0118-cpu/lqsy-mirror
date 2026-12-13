#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 GitHub API 读取某次运行的 jobs/steps（配额恢复后可用）"""
import json
import sys
import urllib.request

RUN = sys.argv[1] if len(sys.argv) > 1 else "49108808659"
UA = {"User-Agent": "mirror-audit", "Accept": "application/vnd.github+json"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


print("配额:", get("https://api.github.com/rate_limit")["resources"]["core"])
d = get(f"https://api.github.com/repos/qimi0118-cpu/lqsy-mirror/actions/runs/{RUN}/jobs")
print("job 数:", d.get("total_count"))
for j in d.get("jobs", []):
    print(f"\n任务 {j['name']}  {j['status']}/{j['conclusion']}  {j['started_at']} → {j['completed_at']}")
    for s in j.get("steps", []):
        print(f"   [{s['conclusion']:8}] {s['name'][:46]:48} {s['started_at']} → {s['completed_at']}")
