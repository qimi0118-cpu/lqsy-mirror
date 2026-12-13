#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核对：线上站点是否已由 CI 重新发布 + GitHub Actions 运行状态"""
import json
import time
import urllib.request

SITE = "https://lqsy-wiki.netlify.app"
UA = {"User-Agent": "Mozilla/5.0 mirror-check", "Accept": "application/vnd.github+json"}


def fetch(url, timeout=30):
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return r.status, r.read(), int((time.time() - t0) * 1000)
    except Exception as e:  # noqa: BLE001
        return getattr(e, "code", None), str(e).encode(), int((time.time() - t0) * 1000)


print("== 线上站点特征 ==")
s, body, ms = fetch(SITE + "/search-titles.json")
print(f"search-titles.json : {s}  {ms} ms  {len(body)} B   (200=新版构建已上线)")

s2, body2, ms2 = fetch(SITE + "/search-index.json", timeout=90)
entity = b"&#160;" in body2 or b"&#91;" in body2
print(f"search-index.json  : {s2}  {ms2} ms  {len(body2)} B")
print(f"  含未解码 HTML 实体 : {entity}   (False=实体修复版已上线)")
if s2 == 200:
    try:
        idx = json.loads(body2)
        print(f"  条目数            : {len(idx)}")
    except Exception as e:  # noqa: BLE001
        print("  解析失败:", e)

print()
print("== GitHub Actions ==")
try:
    d = json.loads(fetch("https://api.github.com/repos/qimi0118-cpu/lqsy-mirror/actions/runs?per_page=3")[1])
    print("运行总数:", d.get("total_count"))
    for r in d.get("workflow_runs", [])[:3]:
        print(f"  #{r['run_number']}  {r['status']}/{r['conclusion']}  "
              f"event={r['event']}  {r['created_at']}")
        print(f"      {r['html_url']}")
except Exception as e:  # noqa: BLE001
    print("GitHub API 访问失败:", type(e).__name__, str(e)[:160])
