#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在没有 API 配额时，从 Actions 页面 HTML 里提取运行状态"""
import json
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return r.read().decode("utf-8", "ignore")


print("== rate limit ==")
try:
    print(json.loads(get("https://api.github.com/rate_limit"))["resources"]["core"])
except Exception as e:  # noqa: BLE001
    print("  fail:", e)

print()
print("== actions 页面 ==")
url = "https://github.com/qimi0118-cpu/lqsy-mirror/actions"
try:
    html = get(url)
    print("页面长度:", len(html))
    for pat in ("conclusion", "workflow_run", "run_number", "镜像自动更新"):
        print(f"  含 {pat!r}: {pat in html}")
    # 尝试抓 embeddedData
    m = re.findall(r'<script type="application/json" data-target="react-app\.embeddedData">(.*?)</script>',
                   html, re.S)
    print("embeddedData 段数:", len(m))
    for blob in m:
        try:
            d = json.loads(blob)
        except Exception:
            continue
        txt = json.dumps(d, ensure_ascii=False)
        if "workflow" in txt.lower() or "run" in txt.lower():
            print("  片段:", txt[:1200])
            break
except Exception as e:  # noqa: BLE001
    print("  拉取失败:", type(e).__name__, str(e)[:150])
