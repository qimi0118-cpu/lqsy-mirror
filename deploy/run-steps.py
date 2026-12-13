#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析运行页面里的 react-partial.embeddedData，输出步骤与失败注解"""
import json
import re
import sys
import urllib.request

RUN = sys.argv[1] if len(sys.argv) > 1 else "49108808659"
URL = f"https://github.com/qimi0118-cpu/lqsy-mirror/actions/runs/{RUN}"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}

html = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=40).read().decode("utf-8", "ignore")
blocks = re.findall(r'<script type="application/json" data-target="react-partial\.embeddedData">(.*?)</script>',
                    html, re.S)


def walk(obj, path=""):
    """找出所有含 steps 的 dict"""
    if isinstance(obj, dict):
        if isinstance(obj.get("steps"), list) and obj["steps"]:
            yield obj
        for k, v in obj.items():
            yield from walk(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")


found = 0
for b in blocks:
    try:
        d = json.loads(b)
    except Exception:  # noqa: BLE001
        continue
    for job in walk(d):
        found += 1
        print(f"任务: {job.get('name')}  conclusion={job.get('conclusion')} status={job.get('status')}")
        for s in job["steps"]:
            mark = {"success": "OK  ", "failure": "FAIL", "skipped": "SKIP"}.get(s.get("conclusion"), "....")
            print(f"  [{mark}] {str(s.get('name'))[:44]:46} {s.get('conclusion')}")
if not found:
    print("未解析到步骤信息；页面块数:", len(blocks))
