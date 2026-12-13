#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试：从机房 IP（经公共代理）访问 Fandom API 是否被拦"""
import json
import urllib.parse
import urllib.request

API = "https://lqsy.fandom.com/zh/api.php?action=query&meta=siteinfo&siprop=statistics&format=json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}

tests = [
    ("本地直连", API, None),
    ("jina.ai 代理", "https://r.jina.ai/" + API, None),
    ("allorigins 代理", "https://api.allorigins.win/raw?url=" + urllib.parse.quote(API, safe=""), None),
]

for name, url, _ in tests:
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=45) as r:
            body = r.read(400)
            print(f"{name:16} HTTP {r.status}  {body[:160]!r}")
    except Exception as e:  # noqa: BLE001
        print(f"{name:16} FAIL {type(e).__name__}: {str(e)[:150]}")
