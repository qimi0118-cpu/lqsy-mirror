#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""查看原站最近编辑（用于确认镜像是否抓到了最新改动）"""
import json
import sys
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}
limit = sys.argv[1] if len(sys.argv) > 1 else "12"
q = urllib.parse.urlencode({
    "action": "query", "list": "recentchanges", "rclimit": limit,
    "rcprop": "title|timestamp|user|comment", "rctype": "edit|new",
    "format": "json", "formatversion": "2",
})
url = "https://lqsy.fandom.com/zh/api.php?" + q


def fetch():
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read())
    except Exception:  # noqa: BLE001
        op = urllib.request.build_opener(urllib.request.ProxyHandler(
            {"http": "http://127.0.0.1:7897", "https": "http://127.0.0.1:7897"}))
        return json.loads(op.open(urllib.request.Request(url, headers=UA), timeout=30).read())


d = fetch()
for rc in d["query"]["recentchanges"]:
    print(f"{rc.get('timestamp')} | {rc.get('user'):14} | {rc.get('title')[:40]:42} | {(rc.get('comment') or '')[:30]}")
