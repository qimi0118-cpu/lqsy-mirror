# 全自动更新 · 一次性配置（约 20 分钟）

配好之后：**每周一早上自动抓原站、自动发布**，你不用碰电脑。
原站 1–2 周更新一次，每周一抓一次正好，不会打扰源站。

```
GitHub Actions（每周一 09:00 北京时间）
        │  python mirror.py fetch   抓所有页面
        │  python mirror.py build   生成静态站
        │  python check.py          全站链接校验
        └─ 通过 → npx netlify-cli deploy --prod
                        ↓
              https://lqsy-wiki.netlify.app   （域名不变，自动覆盖）
```

---

## 第 0 步：装 Git（5 分钟）

Windows 上大概率没有。任选一种：

- **命令行**：`winget install --id Git.Git -e --source winget`
- **图形界面**：装 [GitHub Desktop](https://desktop.github.com/)，更省事，后面几步都能点鼠标完成

装完关掉所有终端重开，`git --version` 能看到版本号就行。

---

## 第 1 步：建仓库并上传代码（5 分钟）

1. 打开 <https://github.com/new>
2. Repository name 填 `lqsy-mirror`
3. 选 **Public**（公开仓库 Actions 分钟数无限；选 Private 也行，每月 2000 分钟够用）
4. **不要**勾 “Add a README file”，直接 Create
5. 在本机执行（把 `<你的用户名>` 换成你的 GitHub 用户名）：

```powershell
cd C:\Users\Administrator\Documents\deepseek-harness\default-workspace\wiki-mirror

git init
git add .
git commit -m "init: 乱琼碎玉 Wiki 镜像生成器"
git branch -M main
git remote add origin https://github.com/<你的用户名>/lqsy-mirror.git
git push -u origin main
```

> 推代码时会要求登录。用浏览器弹出的授权窗口登录一次即可。
> `.github/workflows/mirror.yml` 是关键文件，用命令行上传不会漏；用网页拖拽的话注意别漏掉 `.github` 文件夹。

---

## 第 2 步：拿 Netlify 的两个值（2 分钟）

### ① Access Token

1. 打开 <https://app.netlify.com/user/applications#personal-access-tokens>
2. **New access token** → 名字填 `lqsy-mirror` → Create
3. **立刻复制**（只显示一次，关掉就看不到了）

形如：`nfp_AbCdEfGhIjKlMnOpQrStUvWxYz1234567890`

### ② Site ID

1. 打开你的站点 → **Site configuration** → **General**
2. 找到 **Site ID**（一串 36 位字符，形如 `a1b2c3d4-5678-90ab-cdef-1234567890ab`）

> 快捷方式：地址栏 `https://app.netlify.com/sites/lqsy-wiki/configuration/general`，页面上就是。

---

## 第 3 步：把两个值填进 GitHub（2 分钟）

1. 打开 `https://github.com/<你的用户名>/lqsy-mirror/settings/secrets/actions`
2. **New repository secret** → 加两条：

| Name | Secret |
|---|---|
| `NETLIFY_AUTH_TOKEN` | 第 2 步复制的 `nfp_...` |
| `NETLIFY_SITE_ID` | 第 2 步复制的 Site ID |

> 名字必须一模一样，大小写敏感。

---

## 第 4 步：手动跑一次，验证整条链路（3 分钟）

1. 打开 `https://github.com/<你的用户名>/lqsy-mirror/actions`
2. 左侧选 **镜像自动更新** → 右侧 **Run workflow** → 分支 `main` → **Run workflow**
3. 等 3–5 分钟，点进这次运行，看每一步是否绿色

成功的标志（页面底部 **Summary**）：

| 项目 | 值 |
|---|---|
| 页面数 | 266 左右 |
| 体积 | 约 4.3 MB |
| 触发方式 | workflow_dispatch |

`发布到 Netlify` 那一步会打印：

```
目标站点: lqsy-wiki  url=https://lqsy-wiki.netlify.app
部署已创建: 66f3...  state=uploaded
部署完成: https://lqsy-wiki.netlify.app
```

> 发布不走 `netlify-cli`，而是 `deploy/deploy-netlify.py` 直接调 Netlify Deploy API
> （一次 HTTP POST，约 5 秒）。好处是错误信息明确，不用在几百行 npm 输出里找原因。

**然后自己打开 https://lqsy-wiki.netlify.app 看一眼**，确认内容在、搜索能用。

---

## 第 5 步：确认定时任务已生效（1 分钟）

- 以后每周一北京时间 09:00 自动跑一次，无需操作。
- 想改时间：编辑 `.github/workflows/mirror.yml` 里的 `cron: "0 1 * * 1"`
  - `0 1 * * 1` = 每周一 UTC 01:00（北京 09:00）
  - `0 1 * * *` = 每天
  - `0 1 * * 5` = 每周五
- 想立刻更新一次：随时去 Actions 页面点 **Run workflow**，不用等周一。

---

## 常见问题

**Q：定时任务没跑？**
GitHub 的 cron 不精确，排到点后可能延迟 10–60 分钟，正常。超过 2 小时再看日志。
另外：公开仓库如果 **60 天没有任何提交**，GitHub 会自动停用定时任务并给你发邮件。
本工作流最后一步会自动提交一个 `.mirror-last-run` 文件，正好避免这个问题；万一还是收到停用邮件，点邮件里的 **Enable** 即可。

**Q：报 `缺少 NETLIFY_AUTH_TOKEN 或 NETLIFY_SITE_ID`？**
Secret 名字拼错，或加到了错误的仓库。重新检查第 3 步。

**Q：报 `Site not found` / 401？**
- **401 `Access Denied`** → token 无效：复制不全、已被删除，或建成了会过期的 token。
  到 <https://app.netlify.com/user/applications#personal-access-tokens> 确认那条 token
  状态是 **无有效期**，不是「即将到期」。
- **404 `Not Found`** → Site ID 不对。注意两个坑：
  1. **必须点页面上的复制图标**，手打/照抄容易把 `f` 看成 `1`（本项目就踩过，一个字符之差就是 404）。
  2. 要的是 **Project ID**（36 位 UUID，页面上标注 “Also known as Site ID”），不是站点名 `lqsy-wiki`。
- 拿不准时运行 `查询Netlify站点.cmd`（或 `python deploy/list-sites.py`），
  它会用你的 token 列出所有站点及其真实 Site ID，不会泄露 token。

**Q：报 `页面数异常（xxx < 150）`？**
源站改版或抓取被限流。去看 `抓取源站` 那一步的日志；连续两次都这样就把日志发我。

**Q：`check.py` 失败？**
说明生成结果里有死链。**任务会在发布前中止，线上站点不会被破坏**——这正是这个校验存在的意义。

**Q：想同时发布到 Cloudflare Pages？**
在仓库 Secrets 里再加快捷两条：`CF_API_TOKEN`、`CF_ACCOUNT_ID`，
工作流里那段 “发布到 Cloudflare Pages（可选）” 就会自动生效（失败也不影响 Netlify）。

**Q：不想用 GitHub？**
退路是 Windows 计划任务：每周一跑 `update.ps1`。缺点是**电脑必须开机且能连上 fandom.com**，而且不会自动上传，还得手动拖 zip。所以不推荐。

---

## 成本

| 项目 | 费用 |
|---|---|
| GitHub 公开仓库 Actions | 免费，不限分钟 |
| Netlify 免费版 | 100 GB 带宽/月，我们每月约 0.3 GB |
| 每周一次抓取 | 约 5 分钟/次，对源站 267 个请求，负担很轻 |

---

## 配好之后，你的日常

- **什么都不用做**。每周一自动更新、自动发布。
- 想立刻同步：Actions → Run workflow。
- 想改样式或文案：改本仓库文件 → push → 下次运行自动生效。
