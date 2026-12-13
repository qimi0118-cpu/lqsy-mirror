# 乱琼碎玉 Wiki 镜像 · 部署手册

**成品**：`lqsy-wiki-mirror.zip`（277 个文件，1.58 MB，含 266 个条目页 + 首页 / 全部条目 / 搜索 / 404）
**目标**：得到一个 `https://xxx.pages.dev` 的固定公网地址，任何人打开就能看。

---

## 一、5 分钟上线（Cloudflare Pages · 免费 · 无需服务器）

### 1. 注册
打开 <https://dash.cloudflare.com/sign-up>，用邮箱注册（免费，不要绑卡）。收邮件点验证链接即可。

### 2. 新建项目
登录后，左侧栏 → **Workers & Pages** → 右上 **Create** → 切到 **Pages** 标签页
→ 选择 **Upload assets**（直接上传，不要选 Git 连接）。

### 3. 起个名字
Project name 填 `lqsy-wiki`（只能小写字母、数字、连字符）。
这个名字决定地址：`https://lqsy-wiki.pages.dev`。想换名字随时可在项目设置里改。

### 4. 上传
把 **`lqsy-wiki-mirror.zip`** 直接拖进上传框（也可以解压后拖 `dist` 文件夹）。
确认文件列表里能看到 `index.html`、`all.html`、`search.html`、`css/`、`js/` 等
→ 点 **Deploy site**。

> ⚠️ 注意：zip 里必须是「`index.html` 在最外层」。本包已经这样打好，不要再多套一层文件夹。

### 5. 完成
十几秒后出现地址，形如：

```
https://lqsy-wiki.pages.dev
```

把这个发给别人就能直接访问了：手机、电脑、微信里打开都行，不用装任何东西。

---

## 二、之后怎么更新内容

原站有更新时，重新抓一遍并覆盖发布即可（会复用缓存，只抓有变化的页面更快）：

```powershell
# 1) 重新抓取（只补新页面/新图；想强制全量就先删 cache 目录）
python mirror.py fetch

# 2) 重新生成
python mirror.py build

# 3) 校验（0 错误才发布）
python check.py

# 4) 重新打包
#    打包脚本见 README.md，或用 Windows 自带：
Compress-Archive -Path dist\* -DestinationPath lqsy-wiki-mirror.zip -Force
```

然后在 Cloudflare 项目页 → **Deployments** → **Create deployment** → 重新拖入新 zip。
旧版本会保留，可随时回滚。

> 命令行的等价做法（装一次 `npm i -g wrangler`）：
> `wrangler pages deploy dist --project-name lqsy-wiki`

---

## 三、本地预览（改样式时用）

静态站必须在 **http** 下打开，直接双击 `index.html` 会导致搜索索引加载失败：

```powershell
cd dist
python -m http.server 8765
# 浏览器打开 http://127.0.0.1:8765
```

---

## 四、可选：绑自己的域名

1. 买个域名（几十块/年），把 NS 改到 Cloudflare（注册时它会引导你加站点）。
2. Pages 项目 → **Custom domains** → **Set up a custom domain** → 填 `wiki.你的域名.com`。
3. Cloudflare 自动签证书，1～2 分钟生效。

自定义域名通常比 `*.pages.dev` 在国内的可访问性更好一些。

---

## 五、关于「国内能不能打开」

这是这类镜像最实际的问题，先说清楚：

| 情况 | 说明 |
|---|---|
| `*.pages.dev` | 走 Cloudflare 全球 CDN，海外/港澳台基本秒开；**中国大陆部分网络会间歇性打不开**（DNS 污染，时好时坏）。 |
| 绑自定义域名 | 通常明显好于 `pages.dev` 子域，但仍不保证 100%。 |
| 要国内稳定 | 只能上国内云（腾讯云 COS / 阿里云 OSS 静态托管 + 备案域名，或自己的 VPS）。静态站目录可直接搬，不用改代码。 |

**建议**：先按上面步骤拿到 `pages.dev` 地址，找几个不同网络的朋友测一下；
如果大部分打不开，再考虑第三节说的国内主机方案——`dist` 目录原样上传即可。

---

## 六、版权与合规（重要，别删）

- 本站内容来自 <https://lqsy.fandom.com/zh/wiki/乱琼碎玉_Wiki>，原站以 **CC BY-SA 3.0** 授权。
  所以镜像**合法**，但必须保留署名与许可声明——页脚已经自动生成，请勿删除。
- 每页页脚都链回原站对应条目，方便读者核对与参与编辑。
- 页面底部注明「非官方镜像，仅用于阅读与存档」，避免混淆。
- 如果原作者/社区明确表示不希望被镜像，请尊重其意愿下线。

---

## 七、常见问题

**Q：搜索框输入没反应？**
你的站点是通过 `file://` 打开的。必须用 http 访问（见第三节）。

**Q：页面样式全丢？**
检查 `css/site.css` 是否上传成功；Cloudflare Pages 上传时应保持 `css/`、`js/` 目录结构。

**Q：打开 404？**
Cloudflare Pages 会自动使用根目录的 `404.html`。若你看到的是 CF 默认 404，说明 `404.html` 没传上去。

**Q：能加评论 / 让访客编辑吗？**
不能。这是纯静态站，故意做成只读——编辑请回原站，避免出现「两个版本」的混乱。

**Q：条目数比原站少？**
镜像抓的是正文命名空间（266 篇）。模板、分类、用户页不单独成页，相关链接会跳到原站。

---

*生成工具：本目录 `mirror.py`；协议：CC BY-SA 3.0；生成日期：2026-12-13*
