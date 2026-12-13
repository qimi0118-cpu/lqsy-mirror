#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用 Netlify Deploy API 直接发布（不依赖 netlify-cli，速度快、错误明确）

环境变量：
    NETLIFY_AUTH_TOKEN   个人访问令牌 nfp_...
    NETLIFY_SITE_ID      站点 ID（36 位）
    ZIP_PATH             可选，默认 ../lqsy-wiki-mirror.zip
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.netlify.com/api/v1"
TOKEN = os.environ.get("NETLIFY_AUTH_TOKEN", "").strip()
SITE = os.environ.get("NETLIFY_SITE_ID", "").strip()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP = os.environ.get("ZIP_PATH") or os.path.join(BASE, "lqsy-wiki-mirror.zip")


def call(method, path, data=None, ctype=None):
    url = API + path
    headers = {"Authorization": f"Bearer {TOKEN}", "User-Agent": "lqsy-mirror-ci"}
    if ctype:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        body = e.read()[:400].decode("utf-8", "ignore")
        return e.code, {"raw": body}


def main():
    print(f"token 长度 {len(TOKEN)}, site id 长度 {len(SITE)}, 包 {os.path.basename(ZIP)} "
          f"{os.path.getsize(ZIP)/1048576:.2f} MB")
    if not TOKEN or not SITE:
        print("::error::缺少 NETLIFY_AUTH_TOKEN 或 NETLIFY_SITE_ID")
        return 1
    if len(SITE) != 36:
        print(f"::warning::Site ID 长度 {len(SITE)}，正常应为 36 位，请确认填的是 ID 而不是站点名")

    # 1. 校验 token 与站点
    code, site = call("GET", f"/sites/{SITE}")
    if code != 200:
        print(f"::error::读取站点失败 HTTP {code}：{site.get('raw', site)}")
        print("  —— 401 表示 token 无效；404 表示 Site ID 不对或不属于该 token")
        return 1
    print(f"目标站点: {site.get('name')}  url={site.get('ssl_url')}")

    # 2. 上传并创建部署
    with open(ZIP, "rb") as f:
        payload = f.read()
    code, dep = call("POST", f"/sites/{SITE}/deploys", data=payload, ctype="application/zip")
    if code not in (200, 201):
        print(f"::error::创建部署失败 HTTP {code}：{dep.get('raw', dep)}")
        return 1
    dep_id = dep.get("id")
    print(f"部署已创建: {dep_id}  state={dep.get('state')}")

    # 3. 轮询直到就绪
    for i in range(60):
        code, d = call("GET", f"/deploys/{dep_id}")
        state = d.get("state")
        if state == "ready":
            print(f"部署完成: {d.get('ssl_url') or d.get('url')}")
            print(f"deploy_url: {d.get('deploy_ssl_url') or d.get('deploy_url')}")
            return 0
        if state in ("error", "rejected"):
            print(f"::error::部署失败 state={state}  {d.get('error_message', '')}")
            return 1
        time.sleep(3)
    print("::error::部署超时")
    return 1


if __name__ == "__main__":
    sys.exit(main())
