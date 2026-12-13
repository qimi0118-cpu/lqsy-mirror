#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 dist/ 静态站：内部链接、资源、索引、页面标题"""
import os
import re
import json
import sys
import urllib.parse
from lxml import html as LH

DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist")
errors, warnings = [], []
counts = {"pages": 0, "links": 0, "external": 0, "assets": 0, "anchors": 0}

files = set()
for root, dirs, fs in os.walk(DIST):
    for f in fs:
        rel = os.path.relpath(os.path.join(root, f), DIST).replace("\\", "/")
        files.add(rel)

def target_ok(base_file, href):
    """检查相对链接在 dist 内是否存在"""
    href = href.split("#")[0]
    if not href:
        return True
    path = urllib.parse.unquote(href)
    if path.startswith("/"):
        cand = path.lstrip("/")
    else:
        base_dir = os.path.dirname(base_file)
        cand = os.path.normpath(os.path.join(base_dir, path)).replace("\\", "/")
    if cand in ("", "."):
        return True
    if cand in files:
        return True
    if cand.endswith("/") and cand + "index.html" in files:
        return True
    if os.path.isdir(os.path.join(DIST, cand)) and os.path.exists(os.path.join(DIST, cand, "index.html")):
        return True
    return False

html_files = sorted(f for f in files if f.endswith(".html"))
for f in html_files:
    counts["pages"] += 1
    with open(os.path.join(DIST, f), "rb") as fh:
        raw = fh.read()
    try:
        doc = LH.fromstring(raw)
    except Exception as e:  # noqa: BLE001
        errors.append(f"[parse] {f}: {e}")
        continue

    t = doc.findtext(".//title")
    if not t or not t.strip():
        errors.append(f"[title] {f}: 空标题")

    for a in doc.iter("a"):
        href = a.get("href")
        if href is None:
            continue
        counts["links"] += 1
        if href.startswith("#"):
            counts["anchors"] += 1
            continue
        if re.match(r"^(https?:|mailto:|javascript:|tel:)", href):
            counts["external"] += 1
            if not a.get("target"):
                warnings.append(f"[ext] {f}: 外链无 target {href[:60]}")
            continue
        if not target_ok(f, href):
            errors.append(f"[link] {f}: 死链 -> {href[:90]}")

    for el in doc.iter():
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag in ("img", "script", "link", "source"):
            u = el.get("src") or el.get("href")
            if not u or u.startswith(("http", "data:", "#", "mailto:")):
                continue
            counts["assets"] += 1
            if not target_ok(f, u):
                errors.append(f"[asset] {f}: 缺失 -> {u}")

    body = raw.decode("utf-8", "ignore")
    if "/zh/wiki/" in body:
        leftovers = len(re.findall(r'href="/zh/wiki/', body))
        if leftovers:
            errors.append(f"[rewrite] {f}: 残留 {leftovers} 个 /zh/wiki/ 链接")

# 搜索索引
idx_path = os.path.join(DIST, "search-index.json")
try:
    with open(idx_path, encoding="utf-8") as fh:
        idx = json.load(fh)
    counts["index"] = len(idx)
    urls = set(i["u"] for i in idx)
    for u in urls:
        if u not in files:
            errors.append(f"[index] 索引指向不存在页面: {u}")
    empty = sum(1 for i in idx if not i["x"].strip())
    if empty:
        warnings.append(f"[index] {empty} 条正文为空（可能是纯目录页）")
except Exception as e:  # noqa: BLE001
    errors.append(f"[index] 读取失败: {e}")

print("统计:", json.dumps(counts, ensure_ascii=False))
print(f"\n错误 {len(errors)} 条, 警告 {len(warnings)} 条")
for e in errors[:40]:
    print("  E", e)
for w in warnings[:15]:
    print("  W", w)
sys.exit(1 if errors else 0)
