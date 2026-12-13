#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""探测各静态托管域名在本机的可达性（判断是否需要代理 + 平台是否被墙）"""
import socket
import ssl
import time
import json

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}

HOSTS = [
    ("google.com", "对照：已知被墙"),
    ("www.youtube.com", "对照：已知被墙"),
    ("lqsy.fandom.com", "原站"),
    ("abc123.pages.dev", "Cloudflare Pages"),
    ("mdn.github.io", "GitHub Pages"),
    ("app.netlify.com", "Netlify"),
    ("vercel.app", "Vercel"),
    ("trycloudflare.com", "CF 临时隧道"),
    ("edgeone.app", "腾讯 EdgeOne Pages"),
    ("gitee.io", "Gitee Pages"),
]


def probe(host):
    res = {"host": host, "dns": None, "ip": None, "tcp": False, "tls": False,
           "http": None, "ms": None}
    t0 = time.time()
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        ips = [i[4][0] for i in infos]
        res["dns"] = "ok"
        res["ip"] = ips[0]
    except Exception as e:  # noqa: BLE001
        res["dns"] = f"fail: {e}"
        res["ms"] = int((time.time() - t0) * 1000)
        return res

    try:
        s = socket.create_connection((res["ip"], 443), timeout=6)
        res["tcp"] = True
        ctx = ssl.create_default_context()
        ss = ctx.wrap_socket(s, server_hostname=host)
        res["tls"] = True
        cert = ss.getpeercert()
        cn = ""
        for tup in cert.get("subject", ()):
            for k, v in tup:
                if k == "commonName":
                    cn = v
        res["cert_cn"] = cn
        req = (f"GET / HTTP/1.1\r\nHost: {host}\r\nUser-Agent: {UA['User-Agent']}\r\n"
               f"Connection: close\r\nAccept: */*\r\n\r\n").encode()
        ss.sendall(req)
        data = ss.recv(120)
        res["http"] = data.split(b"\r\n")[0].decode("latin-1", "ignore")
        ss.close()
    except Exception as e:  # noqa: BLE001
        res["err"] = f"{type(e).__name__}: {e}"
    res["ms"] = int((time.time() - t0) * 1000)
    return res


out = []
for h, note in HOSTS:
    r = probe(h)
    r["note"] = note
    out.append(r)
    print(f"{h:24} {str(r['dns'])[:18]:18} ip={str(r['ip'])[:15]:15} tcp={r['tcp']!s:5} "
          f"tls={r['tls']!s:5} http={r['http']} {r['ms']}ms  {r.get('err','')}", flush=True)

with open("probe_result.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
