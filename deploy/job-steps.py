#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从运行页面找 job id，再抓 job 页面，提取失败步骤与注解"""
import json
import re
import sys
import urllib.request

RUN = sys.argv[1] if len(sys.argv) > 1 else "49108808659"
BASE = f"https://github.com/qimi0118-cpu/lqsy-mirror/actions/runs/{RUN}"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode("utf-8", "ignore")


html = get(BASE)
ids = sorted(set(re.findall(r"/job/(\d+)", html)))
print("job ids:", ids)

for jid in ids:
    for suffix in ("", "?check_suite_focus=true"):
        try:
            jh = get(f"https://github.com/qimi0118-cpu/lqsy-mirror/actions/runs/{RUN}/job/{jid}{suffix}")
        except Exception as e:  # noqa: BLE001
            print(" job 页失败:", e)
            continue
        blocks = re.findall(r'<script type="application/json" data-target="react-partial\.embeddedData">(.*?)</script>',
                           jh, re.S)
        print(f"\n== job {jid} 页面块 {len(blocks)} ==")
        found = False
        for b in blocks:
            try:
                d = json.loads(b)
            except Exception:  # noqa: BLE001
                continue
            for m in re.finditer(r'"name":\s*"([^"]{2,60})"[^{}]{0,200}?"conclusion":\s*"([A-Z_]+)"', b):
                print(f"   {m.group(1)[:44]:46} {m.group(2)}")
                found = True
        if not found:
            txt = re.sub(r"<[^>]+>", " ", jh)
            for kw in ("failure", "error", "403", "429"):
                n = txt.lower().count(kw)
                if n:
                    print(f"   关键词 {kw}: {n}")
        break
