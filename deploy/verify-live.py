#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""内容级验收：中文文件名页面、搜索索引完整性、首页关键内容、CCA 声明"""
import sys
import json
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}


def get(base, path):
    url = base.rstrip("/") + urllib.parse.quote(path)
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            return r.status, r.read(), int((time.time() - t0) * 1000)
    except Exception as e:  # noqa: BLE001
        return getattr(e, "code", None), str(e).encode(), int((time.time() - t0) * 1000)


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "https://lqsy-wiki.netlify.app"
    print(f"验收 {base}\n" + "-" * 60)

    cases = [
        "/「乱琼碎玉·目录」.html",
        "/「丹堂堂主-花惜」.html",
        "/「司璘&容显允」.html",
        "/「 唐夫人-上官隽卿」.html",   # 标题里「后面有一个空格
        "/「乱琼碎玉-活动部」.html",
    ]
    ok_all = True
    for c in cases:
        s, b, ms = get(base, c)
        txt = b.decode("utf-8", "ignore")
        ok = s == 200 and "html" in txt.lower()[:400] and "site-footer" in txt
        ok_all &= ok
        print(f"[{'OK  ' if ok else 'FAIL'}] {s} {ms:5}ms {len(b):7}B  {c}")
        if not ok:
            print("       URL:", base + urllib.parse.quote(c))
            print("       返回前 200 字:", txt[:200].replace("\n", " "))

    s, b, ms = get(base, "/search-index.json")
    try:
        idx = json.loads(b.decode("utf-8"))
        good = isinstance(idx, list) and len(idx) > 200 and all({"t", "u", "x"} <= set(i) for i in idx[:20])
        ok_all &= good and s == 200
        print(f"[{'OK  ' if good else 'FAIL'}] {s} {ms:5}ms 搜索索引 {len(idx)} 条，首条 {idx[0]['t']}")
        miss = [i["u"] for i in idx[:400] if not i["u"].endswith(".html")]
        if miss:
            print("       有页面 u 不是 html:", miss[:3])
    except Exception as e:  # noqa: BLE001
        ok_all = False
        print(f"[FAIL] 索引解析失败 {s} {e}")

    s, b, ms = get(base, "/")
    html = b.decode("utf-8", "ignore")
    checks = {
        "首页含「乱琼碎玉」": "乱琼碎玉" in html,
        "引用了 css/site.css": "css/site.css" in html,
        "有搜索表单": 'name="q"' in html,
        "有 CC BY-SA 署名": "CC BY-SA" in html,
        "链接指向原站": "lqsy.fandom.com" in html,
        "没有残留 /zh/wiki/ 内部链接": 'href="/zh/wiki/' not in html,
    }
    for k, v in checks.items():
        print(f"[{'OK  ' if v else 'FAIL'}] {k}")
        ok_all &= v

    print("-" * 60)
    print("内容验收通过 ✅" if ok_all else "有项目未通过 ❌")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
