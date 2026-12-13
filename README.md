# 乱琼碎玉 Wiki 镜像 · 工程说明

把 <https://lqsy.fandom.com/zh/wiki/乱琼碎玉_Wiki>（Fandom，CC BY-SA 3.0）
抓取并重写成一套**纯静态、可离线、可直接托管**的站点。

想直接上线，看 **[DEPLOY.md](DEPLOY.md)** 就行，这里只说工程细节。

---

## 目录

```
wiki-mirror/
├─ mirror.py          抓取 + 生成（唯一需要跑的程序）
├─ check.py           发布前校验：死链 / 缺失资源 / 残留外链
├─ probe_hosts.py     探测各托管域名在本机（大陆网络）的可达性
├─ update.ps1         本地一键更新：抓取 → 重建 → 校验 → 打包
├─ requirements.txt   Python 依赖（只有 lxml）
├─ .github/workflows/mirror.yml   全自动：每周一抓取并发布
├─ deploy/            部署工具：nginx 配置、VPS 脚本、线上自检、GitHub 配置手册
├─ 大陆访问方案.md     四条路线的实测数据、成本对比与推荐顺序
├─ cache/             原始数据缓存（api/ 页面JSON、pages/ 正文、img/ 图片）
├─ dist/              生成结果，就是要上传的静态站
├─ lqsy-wiki-mirror.zip   dist 的打包（Cloudflare Pages 直接拖这个）
└─ DEPLOY.md          部署手册
```

## 全自动更新

`.github/workflows/mirror.yml` 每周一 09:00（北京时间）自动执行：

```
fetch（全量重抓）→ build → 页面数守卫 → check.py 死链校验 → 发布 Netlify → 线上冒烟测试
```

任何一步失败都**不会**发布，线上站点保持上一个可用版本。
一次性配置见 [deploy/github-setup.md](deploy/github-setup.md)。

本地等价操作是 `.\update.ps1`（详见 [DEPLOY.md](DEPLOY.md)）。

## 工作流程

```
源站 API (MediaWiki action=parse)
        │  mirror.py fetch   ← 带缓存，重跑只补差异
        ▼
   cache/pages/*.json
        │  mirror.py build
        ▼
   dist/*.html  ← 改写链接为相对路径、剔除编辑按钮、注入统一外壳与样式
        │  check.py
        ▼
   上传 / 打包
```

### fetch

- `action=query&list=allpages` 取全部正文条目（当前 266 条）。
- 逐条 `action=parse&prop=text` 拿渲染后的 HTML，按标题哈希存 `cache/pages/`。
- 顺带扫出 `<img>` 地址并下载到 `cache/img/`（本 wiki 正文当前无图片，所以是 0 张）。
- 重定向页单独记录，生成时做成跳转页，保证老链接不断。

缓存策略：同一页只要抓过一次就不再请求，所以「重跑」很便宜；想强制刷新就删掉对应 JSON 或整个 `cache/`。

### build

- **链接重写**：`/zh/wiki/标题` → 本地 `标题.html`；指向不存在页面（红链）、特殊页、跨命名空间的一律回退为原站绝对地址并新开窗口。
- **标题 → 文件名**：非法字符替换成全角（`/`→`／`、`?`→`？` 等），重名追加 `-2`，主页面固定映射到 `index.html`。
- **外壳**：固定顶栏（站名 / 搜索 / 全部条目 / 原站）、页脚（CC BY-SA 署名 + 回链原站 + 非官方声明）。
- **离线搜索（两级加载）**：`search-titles.json`（约 19 KB）先到，标题命中立刻出结果；
  `search-index.json`（约 1 MB，brotli 后约 440 KB）在后台补上，全文匹配随后自动刷新。
  这样在慢速国际线路上，搜索页也能在 1 秒内变得可用。
- **额外产物**：`all.html` 全部条目、`search.html` 搜索页、`404.html`、`robots.txt`、`_headers`（Cloudflare 缓存头）、`.nojekyll`（GitHub Pages 用）。

### check

遍历 `dist` 里每个 HTML：

- 所有站内 `a[href]`、`img`、`script`、`link` 目标文件是否存在；
- 是否还有漏改的 `/zh/wiki/` 链接；
- `search-index.json` 里每条 `u` 是否对应真实文件；
- 标题是否为空。

当前结果：**6461 个链接，0 死链，0 警告**。发布前应保持这个状态。

## 本地预览

```powershell
cd dist
python -m http.server 8765
```

必须走 http，`file://` 下浏览器会因安全策略加载不了 `search-index.json`。

## 设计取舍

- **只读**：不做评论、不做在线编辑。镜像的价值是「能看、快、不被墙」，编辑回原站，避免版本分叉。
- **不引 Fandom 的 CSS/JS**：原站样式依赖大量动态加载资源，直接搬容易白屏；改用一套自写的、适合中文长文的排版（宋体标题 + 无衬线正文，纸色背景）。
- **不做图片代理**：正文没有图；真有图就在 fetch 阶段落到本地，避免依赖 `static.wikia.nocookie.net`。
- **不生成 sitemap**：域名要等部署后才知道，等上线后再补更实在。

## 版权

内容版权归原作者及社区贡献者，依 CC BY-SA 3.0 转载；页脚署名与许可链接由模板自动生成，**不要删除**。
