#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从清华镜像下载 Git for Windows 便携版（国内速度快，无需安装/管理员权限）"""
import os
import re
import sys
import time
import urllib.request

MIRROR = "https://mirrors.tuna.tsinghua.edu.cn/github-release/git-for-windows/git/LatestRelease/"
DEST_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "lqsy-git")


def main():
    os.makedirs(DEST_DIR, exist_ok=True)
    print("列出镜像文件 …")
    html = urllib.request.urlopen(MIRROR, timeout=30).read().decode("utf-8", "ignore")
    names = re.findall(r'href="([^"]+\.7z\.exe)"', html)
    names = [n for n in names if "PortableGit" in n and "64-bit" in n]
    if not names:
        print("!! 没找到 PortableGit 安装包")
        return 1
    name = names[0]
    url = MIRROR + name
    out = os.path.join(DEST_DIR, name)
    if os.path.exists(out) and os.path.getsize(out) > 10 * 1024 * 1024:
        print(f"已存在: {out}")
        return 0
    print(f"下载 {name} …")
    t0 = time.time()
    with urllib.request.urlopen(url, timeout=300) as r, open(out, "wb") as f:
        total = int(r.headers.get("content-length", 0))
        got = 0
        last = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            got += len(chunk)
            if total and got - last > 8 * 1024 * 1024:
                last = got
                pct = got * 100 / total
                print(f"  {pct:5.1f}%  {got/1048576:.1f}/{total/1048576:.1f} MB  "
                      f"{got/1048576/(time.time()-t0):.1f} MB/s", flush=True)
    print(f"完成: {out}  {os.path.getsize(out)/1048576:.1f} MB  {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
