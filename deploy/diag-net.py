#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断：源站直连 / 走本机代理，哪个能通"""
import socket
import ssl
import time
import urllib.request
import urllib.error

HOST = "lqsy.fandom.com"
URL = "https://lqsy.fandom.com/zh/api.php?action=query&meta=siteinfo&siprop=statistics&format=json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}


def try_direct(timeout=10):
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=timeout) as r:
            return f"OK {r.status} {len(r.read())}B", int((time.time() - t0) * 1000)
    except Exception as e:  # noqa: BLE001
        return f"FAIL {type(e).__name__}: {str(e)[:110]}", int((time.time() - t0) * 1000)


def try_proxy(proxy, timeout=10):
    t0 = time.time()
    op = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    try:
        with op.open(urllib.request.Request(URL, headers=UA), timeout=timeout) as r:
            return f"OK {r.status} {len(r.read())}B", int((time.time() - t0) * 1000)
    except Exception as e:  # noqa: BLE001
        return f"FAIL {type(e).__name__}: {str(e)[:110]}", int((time.time() - t0) * 1000)


print("DNS:", end=" ")
try:
    infos = socket.getaddrinfo(HOST, 443)
    print(sorted({i[4][0] for i in infos})[:6])
except Exception as e:  # noqa: BLE001
    print("fail", e)

for i in range(2):
    msg, ms = try_direct(12)
    print(f"直连 第{i+1}次: {ms:5}ms  {msg}")

for proxy in ("http://127.0.0.1:7897", "socks5://127.0.0.1:7897"):
    msg, ms = try_proxy(proxy.replace("socks5", "http"), 12)
    print(f"代理 {proxy}: {ms:5}ms  {msg}")
