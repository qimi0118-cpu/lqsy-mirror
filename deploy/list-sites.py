#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出 Netlify token 能访问的所有站点，找出正确的 Site ID"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.netlify.com/api/v1/sites?per_page=100"


def main():
    tok = os.environ.get("NETLIFY_AUTH_TOKEN", "").strip()
    if not tok:
        print("请粘贴 Netlify 的 Access Token（nfp_ 开头），回车结束：")
        print("（粘贴时窗口里可能不显示字符，属正常）")
        tok = input().strip()
    if not tok:
        print("没有输入 token，退出。")
        return 1
    print(f"\n使用 token 长度 {len(tok)}，正在查询…\n")

    req = urllib.request.Request(API, headers={
        "Authorization": f"Bearer {tok}",
        "User-Agent": "lqsy-mirror-check",
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            sites = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read()[:300].decode("utf-8", "ignore")
        print(f"❌ HTTP {e.code}  {body}")
        if e.code == 401:
            print("→ token 无效：可能复制不全、已被删除，或不是 Personal access token 类型。")
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"❌ 请求失败：{e}")
        return 1

    if not sites:
        print("⚠️ 这个 token 看不到任何站点。")
        print("   → 说明 token 属于另一个账号/团队，需要换成站点所属账号的 token。")
        return 0

    print(f"找到 {len(sites)} 个站点：\n")
    print(f"{'序号':<4}{'站点名':<26}{'Site ID (36 位)':<40}{'团队'}")
    print("-" * 110)
    for i, s in enumerate(sites, 1):
        print(f"{i:<4}{s.get('name', '')[:24]:<26}{s.get('id', ''):<40}{s.get('account_name', '')}")

    print("\n上面表格里『名字是 lqsy-wiki 那一行』的 Site ID，才是要填进 GitHub Secret 的值。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
