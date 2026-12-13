#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测索引传输体积与耗时（模拟浏览器带 gzip）"""
import time
import urllib.parse
import urllib.request
import gzip

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}
BASE = "https://lqsy-wiki.netlify.app"


def fetch(path, gzip_ok=False):
    h = dict(UA)
    if gzip_ok:
        h["Accept-Encoding"] = "gzip, deflate, br"
    url = BASE + urllib.parse.quote(path)
    t0 = time.time()
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        enc = r.headers.get("content-encoding", "-")
        cl = r.headers.get("content-length", "?")
    ms = int((time.time() - t0) * 1000)
    body = gzip.decompress(raw) if enc == "gzip" else raw
    return ms, len(raw), len(body), enc, cl


print("== search-index.json ==")
for i in range(3):
    ms, sent, got, enc, cl = fetch("/search-index.json", gzip_ok=True)
    print(f"  第{i+1}次: {ms}ms  传输 {sent/1024:.0f} KB  解压 {got/1024:.0f} KB  enc={enc}  cl={cl}")

print("== 首页 ==")
for i in range(2):
    ms, sent, got, enc, cl = fetch("/index.html", gzip_ok=True)
    print(f"  第{i+1}次: {ms}ms  传输 {sent/1024:.1f} KB  enc={enc}")

print("== 带空格的标题页 ==")
for p in ["/「 唐夫人-上官隽卿」.html", "/「唐夫人-上官隽卿」.html"]:
    try:
        ms, sent, got, enc, cl = fetch(p, gzip_ok=True)
        print(f"  {ms}ms {sent/1024:.1f}KB  {p}")
    except Exception as e:  # noqa: BLE001
        print(f"  FAIL {e}  {p}")
