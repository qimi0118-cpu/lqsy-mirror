#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓最后一次运行的页面，找失败诊断信息"""
import json
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode("utf-8", "ignore")


html = get("https://github.com/qimi0118-cpu/lqsy-mirror/actions")
blobs = re.findall(r'<script type="application/json" data-target="react-app\.embeddedData">(.*?)</script>',
                   html, re.S)
run_id = None
for b in blobs:
    d = json.loads(b)
    runs = (d.get("payload", {}).get("allWorkflowRunsRoute", {}) or {}).get("workflowRuns") or []
    if runs:
        r = runs[0]
        run_id = r.get("id")
        print(f"最新运行 #{r.get('runNumber')} id={run_id} {r.get('state', {}).get('status')} {r.get('timing', {}).get('text')}")
        break

if not run_id:
    raise SystemExit("找不到最新运行")

url = f"https://github.com/qimi0118-cpu/lqsy-mirror/actions/runs/{run_id}"
page = get(url)
print("页面长度:", len(page))
for kw in ("失败诊断", "token 长度", "抓取日志末尾", "发布日志末尾", "NETLIFY", "Site not found",
           "Missing", "401", "403", "npm error", "netlify-cli"):
    print(f"   {kw!r}: {page.count(kw)}")

txt = re.sub(r"<script.*?</script>", " ", page, flags=re.S)
txt = re.sub(r"<[^>]+>", "\n", txt)
lines = [l.strip() for l in txt.split("\n") if l.strip()]
for l in lines:
    if any(k in l for k in ("诊断", "token 长度", "日志末尾", "NETLIFY", "错误", "失败")):
        print("  |", l[:160])
