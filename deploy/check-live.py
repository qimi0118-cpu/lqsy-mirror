#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
上线后自检：逐个 URL 检查关键文件是否可访问，并显示解析到的 IP（v4/v6）。

用法：
    python deploy/check-live.py https://lqsy-wiki.pages.dev https://xxx.netlify.app
    python deploy/check-live.py http://127.0.0.1:8765          # 本地预览也能测
"""
import sys
import socket
import ssl
import time
import urllib.parse
import urllib.request
import urllib.error

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}

PATHS = [
    ("/", "首页", "html"),
    ("/all.html", "全部条目", "html"),
    ("/search.html", "搜索页", "html"),
    ("/search-index.json", "搜索索引", "json"),
    ("/css/site.css", "样式", "css"),
    ("/404.html", "404 页", "html"),
    ("/no-such-page-xyz", "自定义 404（应为 404 + HTML）", "404"),
]


def resolve(host):
    out = []
    for fam, _, _, _, sockaddr in socket.getaddrinfo(host, None):
        ip = sockaddr[0]
        item = f"{ip} ({'v6' if ':' in ip else 'v4'})"
        if item not in out:
            out.append(item)
    return out


def get(base, path):
    url = base.rstrip("/") + urllib.parse.quote(path)
    t0 = time.time()
    try:
        ctx = ssl.create_default_context() if url.startswith("https") else None
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
            body = r.read(600)
            return r.status, r.headers.get("content-type", ""), body, int((time.time() - t0) * 1000)
    except urllib.error.HTTPError as e:
        try:
            body = e.read(600)
        except Exception:  # noqa: BLE001
            body = b""
        return e.code, e.headers.get("content-type", "") if e.headers else "", body, int((time.time() - t0) * 1000)
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}", b"", int((time.time() - t0) * 1000)


def main():
    urls = sys.argv[1:]
    if not urls:
        print(__doc__)
        return 1
    all_ok = True
    for base in urls:
        host = urllib.parse.urlparse(base).hostname
        print("=" * 70)
        print(f"目标 {base}")
        try:
            ips = resolve(host)
            v4 = [i for i in ips if "(v4)" in i]
            print(f"  解析: {', '.join(ips[:4])}{' …' if len(ips) > 4 else ''}")
            if ips and not v4:
                print("  注意: 只有 IPv6 地址，纯 IPv4 网络的朋友会打不开")
        except Exception as e:  # noqa: BLE001
            print(f"  !! DNS 解析失败: {e}")
            all_ok = False
            continue

        for path, label, kind in PATHS:
            status, ctype, body, ms = get(base, path)
            if kind == "404":
                ok = status == 404 and "html" in ctype
            else:
                ok = status == 200 and (kind in ctype if ctype else True)
                if ok and path == "/":
                    ok = b"<html" in body.lower()
            if not ok:
                all_ok = False
            print(f"  [{'OK  ' if ok else 'FAIL'}] {label:26} {str(status):5} {ms:5}ms  {ctype[:38]}")

    print("=" * 70)
    print("全部通过 ✅" if all_ok else "有失败项 ❌（看上面 FAIL 行）")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
