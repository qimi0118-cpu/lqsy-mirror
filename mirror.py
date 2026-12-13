#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
乱琼碎玉 Wiki 静态镜像生成器
源站: https://lqsy.fandom.com/zh/wiki/乱琼碎玉_Wiki  (CC-BY-SA)

用法:
    python mirror.py fetch    # 抓取页面 + 图片到 cache/
    python mirror.py build    # 从 cache 生成静态站 dist/
    python mirror.py all      # 两步一起
"""
import os
import sys
import json
import re
import hashlib
import time
import urllib.request
import urllib.parse
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

import lxml.html
from html import unescape as html_unescape

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, "cache")
DIST = os.path.join(BASE, "dist")
API = "https://lqsy.fandom.com/zh/api.php"
SITE = "https://lqsy.fandom.com"
SITE_NAME = "乱琼碎玉 Wiki"
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

# ---------------------------------------------------------------- 基础工具

def ensure_dirs():
    for d in (CACHE, os.path.join(CACHE, "api"), os.path.join(CACHE, "pages"),
              os.path.join(CACHE, "img"), DIST, os.path.join(DIST, "css"),
              os.path.join(DIST, "js"), os.path.join(DIST, "images")):
        os.makedirs(d, exist_ok=True)


def sha1(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


# 为 False 时忽略已有 API 缓存，强制向源站重新请求（更新镜像时用）
CACHE_READ = True
# 并发数：源站对短时间大量请求会限流，默认 2，可用环境变量 MIRROR_WORKERS 调整
WORKERS = int(os.environ.get("MIRROR_WORKERS", "2"))


def http_get(url, timeout=60, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 502, 503, 504):
                ra = (e.headers or {}).get("Retry-After") if e.headers else None
                wait = int(ra) if ra and str(ra).isdigit() else 2 ** i
                wait = min(wait, 30)
            else:
                wait = 1.0 + i
            time.sleep(wait)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def api(**params):
    params.setdefault("format", "json")
    params.setdefault("formatversion", "2")
    key = sha1(json.dumps(params, sort_keys=True, ensure_ascii=False))
    p = os.path.join(CACHE, "api", key + ".json")
    if CACHE_READ and os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    url = API + "?" + urllib.parse.urlencode(params)
    try:
        raw = http_get(url)
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read()[:300].decode("utf-8", "ignore")
        except Exception:  # noqa: BLE001
            pass
        raise RuntimeError(
            f"源站返回 HTTP {e.code}：{url[:130]}\n响应片段: {body!r}") from e
    data = json.loads(raw.decode("utf-8"))
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return data


# ---------------------------------------------------------------- 抓取

def get_titles():
    titles, cont = [], {}
    while True:
        d = api(action="query", list="allpages", apnamespace=0, aplimit=500,
                apfilterredir="nonredirects", **cont)
        titles += [p["title"] for p in d["query"]["allpages"]]
        if "continue" in d:
            cont = d["continue"]
        else:
            break
    return titles


def get_redirects(titles):
    """批量查询: 哪些页面是重定向, 指向哪里"""
    redirs = {}
    for i in range(0, len(titles), 50):
        chunk = titles[i:i + 50]
        d = api(action="query", titles="|".join(chunk), redirects=1)
        for r in d.get("query", {}).get("redirects", []):
            redirs[r["from"]] = r["to"]
    return redirs


def get_redirect_titles():
    out, cont = [], {}
    while True:
        d = api(action="query", list="allpages", apnamespace=0, aplimit=500,
                apfilterredir="redirects", **cont)
        out += [p["title"] for p in d["query"]["allpages"]]
        if "continue" in d:
            cont = d["continue"]
        else:
            break
    return out


def fetch_page(title, reuse=False):
    key = sha1(title)
    out = os.path.join(CACHE, "pages", key + ".json")
    if reuse and os.path.exists(out):
        return
    d = api(action="parse", page=title, prop="text|displaytitle", disablelimitreport=1,
            disableeditsection=1)
    p = d.get("parse", {})
    rec = {
        "title": p.get("title", title),
        "displaytitle": p.get("displaytitle", title),
        "text": p.get("text", ""),
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False)


def fetch_images(urls):
    mapping = {}
    mp_path = os.path.join(CACHE, "images.json")
    if os.path.exists(mp_path):
        with open(mp_path, encoding="utf-8") as f:
            mapping = json.load(f)
    todo = [u for u in urls if u not in mapping]
    print(f"[img] 需下载 {len(todo)} / 共 {len(urls)}")

    def one(u):
        ext = os.path.splitext(urllib.parse.urlparse(u).path)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"):
            ext = ".png"
        name = sha1(u)[:16] + ext
        path = os.path.join(CACHE, "img", name)
        if not os.path.exists(path):
            data = http_get(u)
            with open(path, "wb") as f:
                f.write(data)
        return u, "images/" + name

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(one, u): u for u in todo}
        for fut in as_completed(futs):
            try:
                u, rel = fut.result()
                mapping[u] = rel
            except Exception as e:  # noqa: BLE001
                print("  ! img fail", futs[fut][:80], e)
    with open(mp_path, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=1)
    return mapping


IMG_RE = re.compile(r'(?:src|data-src)="(https?://[^"]*(?:wikia\.nocookie\.net|images\.wikia\.com)[^"]*)"')


def cmd_fetch(reuse=False):
    global CACHE_READ
    CACHE_READ = reuse
    ensure_dirs()
    print("[1/4] 取页面列表 …")
    titles = get_titles()
    redir_titles = get_redirect_titles()
    print(f"      正文 {len(titles)} 页, 重定向 {len(redir_titles)} 页, 并发 {WORKERS}")
    all_titles = titles + redir_titles

    print(f"[2/4] 拉取正文 …（{'复用缓存，只补缺页' if reuse else '强制刷新全部页面'}）")
    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(fetch_page, t, reuse): t for t in all_titles}
        for fut in as_completed(futs):
            done += 1
            if fut.exception():
                print("  ! page fail", futs[fut], fut.exception())
            if done % 25 == 0:
                print(f"      {done}/{len(all_titles)}  {time.time()-t0:.0f}s")
    print(f"      完成 {done} 页, {time.time()-t0:.0f}s")

    print("[3/4] 收集图片地址 …")
    urls = set()
    for fn in os.listdir(os.path.join(CACHE, "pages")):
        with open(os.path.join(CACHE, "pages", fn), encoding="utf-8") as f:
            txt = f.read()
        for m in IMG_RE.finditer(txt):
            urls.add(m.group(1).replace("\\/", "/"))
    print(f"      共 {len(urls)} 张图")

    print("[4/4] 下载图片 …")
    fetch_images(sorted(urls))

    # 重定向表
    redirs = get_redirects(redir_titles) if redir_titles else {}
    with open(os.path.join(CACHE, "redirects.json"), "w", encoding="utf-8") as f:
        json.dump(redirs, f, ensure_ascii=False, indent=1)
    with open(os.path.join(CACHE, "titles.json"), "w", encoding="utf-8") as f:
        json.dump({"pages": titles, "redirects": redir_titles}, f, ensure_ascii=False, indent=1)
    print("完成抓取。")


# ---------------------------------------------------------------- 构建

FORBID = {
    "/": "／", "\\": "＼", ":": "：", "*": "＊", "?": "？", '"': "＂",
    "<": "＜", ">": "＞", "|": "｜", "#": "＃", "%": "％",
}


def slugify(title):
    s = title
    for a, b in FORBID.items():
        s = s.replace(a, b)
    s = s.strip().strip(".")
    s = re.sub(r"\s+", " ", s)
    return s[:120] or "untitled"


def load_pages():
    pages = {}
    for fn in os.listdir(os.path.join(CACHE, "pages")):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(CACHE, "pages", fn), encoding="utf-8") as f:
            rec = json.load(f)
        pages[rec["title"]] = rec
    return pages


def clean_display(s):
    return re.sub(r"<[^>]+>", "", s or "")


def build_path_map(titles, main_title):
    path_map, used = {}, set()
    for t in titles:
        if t == main_title:
            path_map[t] = "index.html"
            used.add("index.html")
            continue
        s = slugify(t)
        base, n = s, 1
        while base.lower() + ".html" in used:
            n += 1
            base = f"{s}-{n}"
        path_map[t] = base + ".html"
        used.add(base.lower() + ".html")
    return path_map


def rewrite_links(root, path_map, orig_url):
    """把站内 /zh/wiki/ 链接改成相对文件名"""
    for a in root.iter("a"):
        href = a.get("href") or ""
        if not href or href.startswith("#"):
            continue
        if href.startswith("/zh/wiki/"):
            rest = href[len("/zh/wiki/"):]
            frag = ""
            if "#" in rest:
                rest, frag = rest.split("#", 1)
                frag = "#" + frag
            rest = rest.split("?")[0]
            title = urllib.parse.unquote(rest).replace("_", " ").strip()
            if title in path_map:
                a.set("href", path_map[title] + frag)
            else:
                a.set("href", SITE + href)
                a.set("target", "_blank")
                a.set("rel", "noopener")
        elif href.startswith("/"):
            a.set("href", SITE + href)
            a.set("target", "_blank")
            a.set("rel", "noopener")
        elif not href.startswith(("http://", "https://", "mailto:", "javascript:")):
            # 相对链接(如 ?action=edit / ./foo): 解析到原站条目地址
            a.set("href", urllib.parse.urljoin(orig_url, href))
            a.set("target", "_blank")
            a.set("rel", "noopener")
        if (a.get("href") or "").startswith("http") and not a.get("target"):
            a.set("target", "_blank")
            a.set("rel", "noopener noreferrer")


def rewrite_images(root, img_map):
    for el in root.iter():
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag in ("img", "source"):
            for attr in ("src", "data-src"):
                v = el.get(attr)
                if v and v in img_map:
                    el.set("src", img_map[v])
                    if el.get("data-src"):
                        del el.attrib["data-src"]
            for attr in ("srcset", "data-srcset"):
                if el.get(attr):
                    del el.attrib[attr]
            if el.get("class"):
                el.set("class", re.sub(r"\b(lazyload|lazy|image-thumbnail)\b", "", el.get("class")).strip() or "")


def strip_noise(root):
    for el in list(root.iter("span")):
        cls = el.get("class") or ""
        if "mw-editsection" in cls:
            p = el.getparent()
            if p is not None:
                p.remove(el)
    for path in (".//script", ".//style"):
        for el in root.findall(path):
            el.getparent().remove(el)


PAGE_TMPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:site_name" content="乱琼碎玉 Wiki 镜像">
<meta property="og:title" content="{title}">
<link rel="icon" href="{base}images/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{base}css/site.css">
</head>
<body>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{base}index.html"><span class="brand-cn">乱琼碎玉</span><span class="brand-en">Wiki 镜像</span></a>
    <form class="search" action="{base}search.html" method="get" role="search">
      <input type="search" name="q" placeholder="搜索条目…" aria-label="搜索条目" autocomplete="off">
      <button type="submit" aria-label="搜索">搜索</button>
    </form>
    <nav class="header-nav">
      <a href="{base}all.html">全部条目</a>
      <a href="{orig}" target="_blank" rel="noopener">原站 ↗</a>
    </nav>
  </div>
</header>
<main class="wrap" id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p>本页内容来自 <a href="{orig}" target="_blank" rel="noopener">乱琼碎玉 Wiki</a>（Fandom），
       以 <a href="https://creativecommons.org/licenses/by-sa/3.0/deed.zh" target="_blank" rel="noopener">CC BY-SA 3.0</a> 许可转载。
       版权归原作者及社区贡献者所有。</p>
    <p class="muted">这是一个非官方静态镜像站，仅用于阅读与存档；编辑请前往原站。镜像由社区成员维护。</p>
  </div>
</footer>
</body>
</html>
"""


def cmd_build():
    ensure_dirs()
    with open(os.path.join(CACHE, "titles.json"), encoding="utf-8") as f:
        tl = json.load(f)
    titles = tl["pages"]
    redir_titles = tl.get("redirects", [])
    pages = load_pages()
    main_title = "乱琼碎玉 Wiki" if "乱琼碎玉 Wiki" in pages else titles[0]

    all_titles = [t for t in titles if t in pages]
    path_map = build_path_map(all_titles, main_title)

    with open(os.path.join(CACHE, "images.json"), encoding="utf-8") as f:
        img_map = json.load(f)

    # 复制图片
    n_img = 0
    for url, rel in img_map.items():
        src = os.path.join(CACHE, "img", os.path.basename(rel))
        dst = os.path.join(DIST, rel)
        if os.path.exists(src):
            with open(src, "rb") as fi, open(dst, "wb") as fo:
                fo.write(fi.read())
            n_img += 1

    # 首页特殊处理
    index_titles = set()

    def render(title):
        rec = pages[title]
        raw = rec["text"]
        orig = SITE + "/zh/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
        try:
            root = lxml.html.fragment_fromstring(raw, create_parent="div")
        except Exception:  # noqa: BLE001
            root = lxml.html.fragment_fromstring(
                "<div><p>（页面解析失败）</p></div>", create_parent="div")
        strip_noise(root)
        rewrite_links(root, path_map, orig)
        rewrite_images(root, img_map)
        body_html = lxml.html.tostring(root, encoding="unicode", method="html")
        disp = clean_display(rec.get("displaytitle")) or title
        desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw))[:150].strip()
        is_main = title == main_title
        return disp, desc, body_html, orig, is_main

    # 正文页
    for title in all_titles:
        disp, desc, body, orig, is_main = render(title)
        if is_main:
            tmpl_body = f'<article class="page page-main">{body}</article>'
            title_html = f"{SITE_NAME} · 镜像站"
        else:
            tmpl_body = (f'<article class="page">'
                         f'<h1 class="page-title">{disp}</h1>'
                         f'<div class="page-tools"><a href="{orig}" target="_blank" rel="noopener">查看原站条目 ↗</a></div>'
                         f'{body}</article>')
            title_html = f"{disp} - {SITE_NAME} 镜像"
        html = PAGE_TMPL.format(title=title_html, desc=desc.replace('"', "'"),
                                base="", body=tmpl_body, orig=orig)
        with open(os.path.join(DIST, path_map[title]), "w", encoding="utf-8") as f:
            f.write(html)
        index_titles.add(title)

    # 重定向页
    redirs = {}
    rp = os.path.join(CACHE, "redirects.json")
    if os.path.exists(rp):
        with open(rp, encoding="utf-8") as f:
            redirs = json.load(f)
    n_redir = 0
    for r_from, r_to in redirs.items():
        if r_from in path_map:
            continue
        target = path_map.get(r_to)
        orig = SITE + "/zh/wiki/" + urllib.parse.quote(r_from.replace(" ", "_"))
        if target:
            body = (f'<article class="page"><h1 class="page-title">{r_from}</h1>'
                    f'<p>此页是重定向页，内容位于 <a href="{target}">{r_to}</a>。</p></article>')
        else:
            body = (f'<article class="page"><h1 class="page-title">{r_from}</h1>'
                    f'<p>此页是重定向页，指向 <a href="{orig}" target="_blank" rel="noopener">{r_to}</a>。</p></article>')
        fname = slugify(r_from) + ".html"
        if os.path.exists(os.path.join(DIST, fname)):
            continue
        html = PAGE_TMPL.format(title=f"{r_from} - {SITE_NAME} 镜像", desc="重定向",
                                base="", body=body, orig=orig)
        with open(os.path.join(DIST, fname), "w", encoding="utf-8") as f:
            f.write(html)
        n_redir += 1

    # 全部条目页 + 搜索索引
    items = []
    for t in sorted(all_titles):
        rec = pages[t]
        text = re.sub(r"<[^>]+>", " ", rec["text"])
        text = html_unescape(text)
        text = re.sub(r"\[[0-9]{1,3}\]", " ", text)
        text = re.sub(r"\s+", " ", text)
        text = text.strip()
        items.append({
            "t": clean_display(rec.get("displaytitle")) or t,
            "u": path_map[t],
            "x": text[:4000],
        })
    with open(os.path.join(DIST, "search-index.json"), "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, separators=(",", ":"))
    # 轻量标题索引：搜索页先秒出标题匹配，全文索引在后台补上
    with open(os.path.join(DIST, "search-titles.json"), "w", encoding="utf-8") as f:
        json.dump([{"t": it["t"], "u": it["u"]} for it in items], f,
                  ensure_ascii=False, separators=(",", ":"))

    rows = "\n".join(
        f'<li><a href="{it["u"]}">{it["t"]}</a></li>' for it in items)
    all_body = (f'<article class="page"><h1 class="page-title">全部条目</h1>'
                f'<p class="muted">共 {len(items)} 条。按住 Ctrl/⌘ + F 也可在页面内查找。</p>'
                f'<p><a class="btn" href="search.html">全文搜索 →</a> '
                f'<a class="btn" href="index.html">返回首页</a></p>'
                f'<ul class="index-list">{rows}</ul></article>')
    with open(os.path.join(DIST, "all.html"), "w", encoding="utf-8") as f:
        f.write(PAGE_TMPL.format(title=f"全部条目 - {SITE_NAME} 镜像", desc="全部条目列表",
                                 base="", body=all_body, orig=SITE))

    # 搜索页
    search_body = """<article class="page">
<h1 class="page-title">搜索</h1>
<form class="search-page" action="search.html" method="get" role="search">
  <input type="search" name="q" id="q" placeholder="输入关键词，如：花惜、临安、丹堂" aria-label="搜索关键词" autocomplete="off">
  <button type="submit">搜索</button>
</form>
<p class="muted" id="hint">正在载入索引…</p>
<div id="results"></div>
</article>
<script src="js/search.js" defer></script>"""
    with open(os.path.join(DIST, "search.html"), "w", encoding="utf-8") as f:
        f.write(PAGE_TMPL.format(title=f"搜索 - {SITE_NAME} 镜像", desc="站内搜索",
                                 base="", body=search_body, orig=SITE))

    # CSS / JS / favicon
    with open(os.path.join(DIST, "css", "site.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    with open(os.path.join(DIST, "js", "search.js"), "w", encoding="utf-8") as f:
        f.write(SEARCH_JS)
    with open(os.path.join(DIST, "images", "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON)

    # 404 页（Cloudflare Pages / GitHub Pages 自动使用）
    notfound_body = (f'<article class="page"><h1 class="page-title">页面不存在</h1>'
                     f'<p>你要找的条目不在镜像里。可能是链接拼写有误，或该页在原站已被删除／重命名。</p>'
                     f'<form class="search-page" action="search.html" method="get" role="search">'
                     f'<input type="search" name="q" placeholder="换个关键词试试…" aria-label="搜索">'
                     f'<button type="submit">搜索</button></form>'
                     f'<p><a class="btn" href="index.html">返回首页</a> '
                     f'<a class="btn" href="all.html">全部条目</a> '
                     f'<a class="btn" href="{SITE}" target="_blank" rel="noopener">前往原站</a></p>'
                     f'</article>')
    with open(os.path.join(DIST, "404.html"), "w", encoding="utf-8") as f:
        f.write(PAGE_TMPL.format(title=f"页面不存在 - {SITE_NAME} 镜像", desc="404",
                                 base="", body=notfound_body, orig=SITE))

    # 托管平台配置：Cloudflare Pages 读取 _headers；静态主机通用 robots.txt
    with open(os.path.join(DIST, "_headers"), "w", encoding="utf-8") as f:
        f.write(
            "/*\n"
            "  X-Content-Type-Options: nosniff\n"
            "  Referrer-Policy: strict-origin-when-cross-origin\n"
            "\n"
            "/css/*\n"
            "  Cache-Control: public, max-age=604800\n"
            "\n"
            "/js/*\n"
            "  Cache-Control: public, max-age=604800\n"
            "\n"
            "/images/*\n"
            "  Cache-Control: public, max-age=2592000\n"
            "\n"
            "/*.html\n"
            "  Cache-Control: public, max-age=300\n"
            "\n"
            "/search-index.json\n"
            "  Cache-Control: public, max-age=3600\n")
    with open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n")
    with open(os.path.join(DIST, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    print(f"生成完成: 正文页 {len(all_titles)}，重定向 {n_redir}，图片 {n_img}")
    print("输出目录:", DIST)


# ---------------------------------------------------------------- 资源

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="12" fill="#8c2f45"/>
<text x="32" y="44" font-size="34" text-anchor="middle" fill="#f6ece0" font-family="serif">琼</text>
</svg>"""

CSS = r"""/* 乱琼碎玉 Wiki 镜像站样式 */
:root{
  --paper:#fbf8f3;
  --ink:#2c2620;
  --ink-soft:#5c5349;
  --muted:#8a7f72;
  --line:#e3dbcf;
  --line-soft:#efe9e0;
  --accent:#8c2f45;
  --accent-soft:#f3e3e6;
  --card:#fffdf9;
  --radius:10px;
  --maxw:960px;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0;background:var(--paper);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei","Source Han Sans SC","Noto Sans CJK SC",sans-serif;
  font-size:16px;line-height:1.85;
  text-rendering:optimizeLegibility;
}
.wrap{max-width:var(--maxw);margin:0 auto;padding:0 20px}

/* 顶栏 */
.site-header{
  position:sticky;top:0;z-index:20;background:rgba(251,248,243,.92);
  backdrop-filter:saturate(150%) blur(8px);
  border-bottom:1px solid var(--line);
}
.header-inner{display:flex;align-items:center;gap:16px;height:60px;flex-wrap:nowrap}
.brand{display:flex;align-items:baseline;gap:8px;text-decoration:none;color:var(--ink);flex:none}
.brand-cn{font-family:Georgia,"Songti SC","SimSun",serif;font-size:21px;letter-spacing:.12em;color:var(--accent)}
.brand-en{font-size:12px;color:var(--muted);letter-spacing:.08em}
.search{display:flex;flex:1 1 auto;max-width:420px;min-width:120px}
.search input{
  flex:1;min-width:0;padding:7px 12px;border:1px solid var(--line);border-right:0;
  border-radius:999px 0 0 999px;background:#fff;font-size:14px;color:var(--ink);
  outline:none;font-family:inherit;
}
.search input:focus{border-color:var(--accent)}
.search button{
  padding:7px 14px;border:1px solid var(--accent);background:var(--accent);color:#fff;
  border-radius:0 999px 999px 0;font-size:14px;cursor:pointer;font-family:inherit;
}
.header-nav{display:flex;gap:14px;flex:none;font-size:13.5px}
.header-nav a{color:var(--ink-soft);text-decoration:none;white-space:nowrap}
.header-nav a:hover{color:var(--accent)}

/* 正文 */
main{padding:34px 0 10px}
.page{background:var(--card);border:1px solid var(--line-soft);border-radius:var(--radius);
      padding:34px 40px 40px;box-shadow:0 1px 2px rgba(60,40,20,.03)}
.page-main{padding-top:28px}
.page-title{
  font-family:Georgia,"Songti SC","SimSun",serif;font-weight:600;font-size:30px;
  line-height:1.35;margin:0 0 4px;letter-spacing:.02em;color:var(--ink);
  word-break:break-word;
}
.page-tools{font-size:12.5px;color:var(--muted);margin-bottom:14px}
.page-tools a{color:var(--muted);text-decoration:none;border-bottom:1px dotted var(--line)}
.page-tools a:hover{color:var(--accent)}

/* MediaWiki 内容 */
.mw-parser-output{font-size:16px}
.mw-parser-output p{margin:.75em 0}
.mw-parser-output a{color:var(--accent);text-decoration:none;border-bottom:1px solid rgba(140,47,69,.28)}
.mw-parser-output a:hover{border-bottom-color:var(--accent);background:var(--accent-soft)}
.mw-parser-output a.new,.mw-parser-output a.new:hover{color:#a2574f;border-bottom-style:dashed}
.mw-parser-output a.external::after{content:"↗";font-size:.7em;margin-left:1px;color:var(--muted);border:0}
.mw-parser-output h1,.mw-parser-output h2,.mw-parser-output h3,
.mw-parser-output h4,.mw-parser-output h5{
  font-family:Georgia,"Songti SC","SimSun",serif;font-weight:600;line-height:1.45;
  margin:1.6em 0 .55em;color:var(--ink);scroll-margin-top:76px;
}
.mw-parser-output h1{font-size:1.75em}
.mw-parser-output h2{font-size:1.5em;padding-bottom:.22em;border-bottom:1px solid var(--line)}
.mw-parser-output h3{font-size:1.25em}
.mw-parser-output h4{font-size:1.1em}
.mw-parser-output h2 .mw-headline,.mw-parser-output h3 .mw-headline{letter-spacing:.02em}
.mw-parser-output ul,.mw-parser-output ol{margin:.5em 0 .9em;padding-left:1.7em}
.mw-parser-output li{margin:.22em 0}
.mw-parser-output li>ul,.mw-parser-output li>ol{margin:.15em 0}
.mw-parser-output dl{margin:.6em 0}
.mw-parser-output dt{font-weight:600;margin-top:.5em}
.mw-parser-output dd{margin:.15em 0 .15em 1.6em}
.mw-parser-output hr{border:0;border-top:1px solid var(--line);margin:1.8em 0}
.mw-parser-output blockquote{
  margin:1em 0;padding:.4em 1.1em;border-left:3px solid var(--line);
  color:var(--ink-soft);background:#f9f5ef;border-radius:0 6px 6px 0;
}
.mw-parser-output small{font-size:.86em;color:var(--ink-soft)}
.mw-parser-output sup,.mw-parser-output sub{line-height:0}
.mw-parser-output code,.mw-parser-output pre,.mw-parser-output tt{
  font-family:Consolas,"SF Mono",Menlo,monospace;font-size:.88em;
  background:#f3eee6;border-radius:4px;padding:.1em .35em;
}
.mw-parser-output pre{padding:12px 14px;overflow:auto;line-height:1.6}
.mw-parser-output img{max-width:100%;height:auto;border-radius:6px}
.mw-parser-output figure,.mw-parser-output .thumb{
  margin:1em 0;max-width:100%;
}
.mw-parser-output .thumbinner{border:1px solid var(--line-soft);background:#fff;padding:4px;border-radius:8px;display:inline-block;max-width:100%}
.mw-parser-output figcaption,.mw-parser-output .thumbcaption{font-size:.86em;color:var(--muted);line-height:1.6;padding:4px 2px}
.mw-parser-output .thumb.tright{float:right;margin:0 0 1em 1.4em;clear:right}
.mw-parser-output .thumb.tleft{float:left;margin:0 1.4em 1em 0;clear:left}

/* 表格 */
.mw-parser-output table{
  border-collapse:collapse;margin:1em 0;max-width:100%;font-size:.95em;
  background:#fff;
}
.mw-parser-output table.wikitable{border:1px solid var(--line)}
.mw-parser-output table.wikitable>tbody>tr>th,.mw-parser-output table.wikitable>tbody>tr>td{
  border:1px solid var(--line);padding:.45em .7em;vertical-align:top;
}
.mw-parser-output table.wikitable>tbody>tr>th{background:#f6efe6;font-weight:600;text-align:left}
.mw-parser-output table.wikitable>tbody>tr:hover{background:#fdfaf5}
.mw-parser-output .infobox{
  float:right;clear:right;margin:0 0 1.2em 1.6em;width:300px;max-width:100%;
  border:1px solid var(--line);background:#fdfaf4;border-radius:8px;
  font-size:.9em;line-height:1.6;
}
.mw-parser-output .infobox th,.mw-parser-output .infobox td{padding:.35em .6em;border-top:1px solid var(--line-soft)}
.mw-parser-output .infobox th{background:#f6efe6;text-align:left}

/* 便携式信息框 (Fandom portable infobox) */
.portable-infobox{
  float:right;clear:right;margin:0 0 1.4em 1.8em;width:310px;max-width:100%;
  border:1px solid var(--line);border-radius:10px;background:#fff;overflow:hidden;
  font-size:.9em;line-height:1.6;
}
.portable-infobox .pi-title,.portable-infobox .pi-header{
  margin:0;padding:.55em .8em;background:var(--accent);color:#fdf3f0;
  font-family:Georgia,"Songti SC",serif;font-size:1.05em;font-weight:600;
  text-align:center;letter-spacing:.04em;
}
.portable-infobox .pi-header{font-size:.95em}
.portable-infobox .pi-item{display:flex;gap:.6em;padding:.5em .8em;border-top:1px solid var(--line-soft)}
.portable-infobox .pi-data-label{flex:0 0 34%;color:var(--muted);font-weight:600;font-size:.92em}
.portable-infobox .pi-data-value{flex:1;min-width:0;word-break:break-word}
.portable-infobox .pi-image img{width:100%;height:auto;display:block}
.portable-infobox .pi-caption{text-align:center;font-size:.85em;color:var(--muted);padding:.3em}
.pi-secondary-background,.pi-secondary-font{}

/* 图库 */
.mw-parser-output .gallery{display:flex;flex-wrap:wrap;gap:10px;margin:1em 0;padding:0;list-style:none}
.mw-parser-output .gallery .gallerybox{flex:0 0 auto;text-align:center;font-size:.82em;color:var(--muted)}
.mw-parser-output .gallery .thumb{width:auto !important;margin:0 !important}

/* 目录 */
#toc,.toc{
  display:inline-block;min-width:240px;max-width:100%;margin:1.2em 0;padding:12px 18px 12px 14px;
  border:1px solid var(--line);border-radius:8px;background:#faf5ec;font-size:.92em;
}
#toc .toctitle,.toc .toctitle{display:flex;align-items:center;gap:8px}
#toc h2,#toc .toctitle h2{margin:.1em 0 .5em;padding:0;border:0;font-size:1em;letter-spacing:.1em}
#toc ul,.toc ul{list-style:none;margin:.15em 0;padding-left:0}
#toc ul ul,.toc ul ul{padding-left:1.1em}
#toc li,.toc li{line-height:1.7;margin:.1em 0}
#toc .tocnumber,.toc .tocnumber{color:var(--muted);font-size:.85em;margin-right:.4em}
#toc a,.toc a{color:var(--ink-soft);border:0;text-decoration:none}
#toc a:hover,.toc a:hover{color:var(--accent);background:none}
.toctogglespan{margin-left:auto}
.toctogglelabel{cursor:pointer;color:var(--muted);font-size:.85em}
.toctogglelabel::before{content:"[隐藏]"}
.toctogglecheckbox{display:none}
.toctogglecheckbox:checked ~ ul{display:none}
.toctogglecheckbox:checked ~ .toctitle .toctogglelabel::before{content:"[显示]"}

/* 脚注 */
.mw-parser-output .reference{font-size:.8em;vertical-align:super;line-height:0}
.mw-parser-output .references{font-size:.88em;color:var(--ink-soft)}
.mw-parser-output .references li{margin:.25em 0}
.mw-parser-output .cite-bracket{color:var(--muted)}
.mw-parser-output .mw-cite-backlink{font-size:.9em}
.mw-parser-output .reflist{margin:.6em 0}

/* 首页 */
.page-main .mw-parser-output h2{margin-top:1.9em}
.lcs-container{}

/* 列表页 / 搜索页 */
.index-list{columns:2;column-gap:2.2em;list-style:none;padding:0;margin:1em 0}
.index-list li{margin:0 0 .18em;break-inside:avoid;font-size:.95em}
.index-list a{color:var(--accent);text-decoration:none;border-bottom:1px solid rgba(140,47,69,.2)}
.index-list a:hover{background:var(--accent-soft)}
@media(max-width:720px){.index-list{columns:1}}

.search-page{display:flex;gap:0;margin:1em 0 1.4em;max-width:560px}
.search-page input{
  flex:1;min-width:0;padding:10px 14px;border:1px solid var(--line);border-right:0;
  border-radius:8px 0 0 8px;font-size:15px;font-family:inherit;background:#fff;
}
.search-page input:focus{outline:none;border-color:var(--accent)}
.search-page button{
  padding:10px 20px;border:1px solid var(--accent);background:var(--accent);
  color:#fff;border-radius:0 8px 8px 0;font-size:15px;cursor:pointer;font-family:inherit;
}
.result{padding:14px 0;border-bottom:1px solid var(--line-soft)}
.result:first-child{padding-top:4px}
.result h3{margin:0 0 .25em;font-size:1.05em;font-family:inherit;font-weight:600;border:0}
.result h3 a{color:var(--accent);text-decoration:none}
.result h3 a:hover{text-decoration:underline}
.result p{margin:0;font-size:.9em;color:var(--ink-soft);line-height:1.75}
.result mark{background:#f7e2a8;color:inherit;padding:0 .1em;border-radius:2px}
.btn{
  display:inline-block;padding:6px 14px;border:1px solid var(--line);border-radius:999px;
  background:#fff;color:var(--ink-soft);text-decoration:none;font-size:13.5px;
}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.muted{color:var(--muted);font-size:.88em}

/* 页脚 */
.site-footer{border-top:1px solid var(--line);margin-top:44px;padding:24px 0 40px;
             background:#f6f1e8;color:var(--ink-soft);font-size:.86em;line-height:1.8}
.site-footer p{margin:.3em 0}
.site-footer a{color:var(--accent);text-decoration:none;border-bottom:1px solid rgba(140,47,69,.25)}

/* 响应式 */
@media(max-width:760px){
  .header-inner{height:auto;padding:10px 0;flex-wrap:wrap;gap:10px}
  .brand{flex:1 1 auto}
  .search{order:3;flex:1 1 100%;max-width:none}
  .page{padding:22px 18px 28px;border-radius:8px}
  .page-title{font-size:24px}
  body{font-size:15.5px;line-height:1.8}
  .mw-parser-output h2{font-size:1.35em}
  .portable-infobox,.mw-parser-output .infobox{float:none;width:100%;margin:1em 0}
  .mw-parser-output .thumb.tright,.mw-parser-output .thumb.tleft{float:none;margin:1em 0}
  .mw-parser-output table{display:block;overflow-x:auto;white-space:nowrap}
}
@media print{
  .site-header,.site-footer,.page-tools{display:none}
  .page{border:0;box-shadow:none;padding:0}
  body{background:#fff}
}
"""

SEARCH_JS = r"""(function(){
  var params = new URLSearchParams(location.search);
  var q = (params.get('q') || '').trim();
  var box = document.getElementById('q');
  var out = document.getElementById('results');
  var hint = document.getElementById('hint');
  if (box) box.value = q;

  // titles: 轻量标题索引（先到）；full: 全文索引（后到）
  var titles = null, full = null, errored = false;

  function ready(){
    if (!titles && !full) {
      if (errored) hint.textContent = '索引加载失败，请检查是否用 http(s) 打开（不是直接双击 html 文件）。';
      return;
    }
    var n = full ? full.length : titles.length;
    if (full) {
      hint.textContent = '全文索引已就绪，共 ' + n + ' 条。';
    } else {
      hint.textContent = '已载入 ' + n + ' 条标题，正在补充全文索引…（可先搜标题）';
    }
    if (q) run(q);
  }

  function load(url, key){
    return fetch(url).then(function(r){
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function(d){
      if (key === 't') titles = d; else full = d;
      ready();
    }).catch(function(){
      errored = true; ready();
    });
  }

  load('search-titles.json', 't');
  load('search-index.json', 'f');

  function esc(s){ return s.replace(/[&<>"]/g, function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }

  function snippet(text, terms){
    var low = text.toLowerCase(), best = -1, bestTerm = '';
    for (var i=0;i<terms.length;i++){
      var p = low.indexOf(terms[i]);
      if (p >= 0 && (best < 0 || p < best)) { best = p; bestTerm = terms[i]; }
    }
    if (best < 0) return esc(text.slice(0, 120)) + (text.length>120?'…':'');
    var start = Math.max(0, best - 45);
    var seg = (start>0?'…':'') + text.slice(start, best + 130) + '…';
    seg = esc(seg);
    terms.forEach(function(t){
      if (!t) return;
      var re = new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&') + ')', 'gi');
      seg = seg.replace(re, '<mark>$1</mark>');
    });
    return seg;
  }

  function run(q){
    var terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    var index = full || titles || [];
    var res = [];
    for (var i=0;i<index.length;i++){
      var it = index[i], tl = it.t.toLowerCase(), xl = (it.x || '').toLowerCase(), score = 0;
      for (var j=0;j<terms.length;j++){
        var t = terms[j];
        if (tl.indexOf(t) >= 0) score += 100 - Math.min(80, tl.indexOf(t));
        var p = xl.indexOf(t);
        if (p >= 0) score += 10;
      }
      if (score > 0) res.push({it: it, score: score});
    }
    res.sort(function(a,b){ return b.score - a.score; });
    if (!res.length){
      out.innerHTML = '<p class="muted">没有找到与 “' + esc(q) + '” 相关的条目。</p>';
      return;
    }
    var html = '<p class="muted">找到 ' + res.length + ' 条结果</p>';
    res.slice(0, 80).forEach(function(r){
      var snip = r.it.x ? snippet(r.it.x, terms) : '<span class="muted">标题匹配</span>';
      html += '<div class="result"><h3><a href="' + r.it.u + '">' + esc(r.it.t) +
              '</a></h3><p>' + snip + '</p></div>';
    });
    out.innerHTML = html;
  }
})();
"""


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    reuse = "--reuse" in sys.argv
    if cmd in ("fetch", "all"):
        cmd_fetch(reuse=reuse)
    if cmd in ("build", "all"):
        cmd_build()


if __name__ == "__main__":
    main()
