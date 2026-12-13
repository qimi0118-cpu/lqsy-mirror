#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描运行页面里的报错标记"""
import re
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}

for rid in ("49108808659", "49108580736"):
    url = f"https://github.com/qimi0118-cpu/lqsy-mirror/actions/runs/{rid}"
    html = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read().decode("utf-8", "ignore")
    print("==", rid, "len", len(html))
    for pat in ("::error", "Error:", "error:", "Traceback", "403", "Forbidden",
                '"conclusion"', "failure", "annotations"):
        print(f"   {pat!r}: {html.count(pat)}")
    tags = re.findall(r'data-target="(react-[^"]*embeddedData)"', html)
    print("   embeddedData 块:", tags)
