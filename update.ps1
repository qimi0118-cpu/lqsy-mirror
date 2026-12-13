# 乱琼碎玉 Wiki 镜像 · 一键更新
#
# 原站改了什么，跑这一条就行：
#   .\update.ps1
# 然后：把生成的 lqsy-wiki-mirror.zip 拖到 Netlify 的 Deploys 页面覆盖发布。
#
# 参数：
#   -ReuseCache   不重新抓已缓存的页面（只补新页面，快，但抓不到老页面的修改）
#   -SkipCheck    跳过发布前校验
param(
    [switch]$ReuseCache,
    [switch]$SkipCheck
)

$ErrorActionPreference = "Stop"
$OutputEncoding = [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false

$base = $PSScriptRoot
Set-Location $base

# ---------- 找 python ----------
$py = "C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path $py)) {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $cmd) { throw "找不到 Python，请先安装或修改本脚本里的 `$py 路径" }
    $py = $cmd.Source
}
Write-Host "Python: $py" -ForegroundColor DarkGray

$t0 = Get-Date

# ---------- 1. 抓取 ----------
Write-Host ""
Write-Host "[1/4] 抓取原站最新内容 ..." -ForegroundColor Cyan
if ($ReuseCache) {
    Write-Host "      模式：复用缓存（只补新页面，老页面的修改不会被抓取）" -ForegroundColor Yellow
    & $py "mirror.py" fetch --reuse
} else {
    Write-Host "      模式：强制刷新（全部页面重新抓，约 1 分钟）" -ForegroundColor Green
    & $py "mirror.py" fetch
}
if ($LASTEXITCODE -ne 0) { throw "抓取失败，检查网络是否能访问 lqsy.fandom.com" }

# ---------- 2. 重建 ----------
Write-Host ""
Write-Host "[2/4] 重新生成静态站 ..." -ForegroundColor Cyan
if (Test-Path "dist") {
    Remove-Item "dist" -Recurse -Force
    Write-Host "      已清空旧 dist（原站删掉的页面不会残留）" -ForegroundColor DarkGray
}
& $py "mirror.py" build
if ($LASTEXITCODE -ne 0) { throw "生成失败" }

# ---------- 3. 校验 ----------
if (-not $SkipCheck) {
    Write-Host ""
    Write-Host "[3/4] 发布前校验 ..." -ForegroundColor Cyan
    & $py "check.py"
    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Host "校验未通过，已停止。请把上面的错误发给我。" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host ""
    Write-Host "[3/4] 已跳过校验（-SkipCheck）" -ForegroundColor DarkGray
}

# ---------- 4. 打包 ----------
Write-Host ""
Write-Host "[4/4] 打包 ..." -ForegroundColor Cyan
& $py "deploy\make-zip.py"
if ($LASTEXITCODE -ne 0) { throw "打包失败" }

$cost = [int]((Get-Date) - $t0).TotalSeconds
Write-Host ""
Write-Host ("全部完成，用时 {0} 秒。" -f $cost) -ForegroundColor Green
Write-Host ""
Write-Host "下一步（1 分钟）：" -ForegroundColor Cyan
Write-Host "  1. 打开 https://app.netlify.com/projects/lqsy-wiki/deploys"
Write-Host "  2. 把 lqsy-wiki-mirror.zip 拖到页面下方的虚线框"
Write-Host "  3. 等状态变成 Published，域名不变"
Write-Host ""
Write-Host "如果还部署了 Cloudflare Pages，同样把 zip 拖到它的 Deployments 页面。" -ForegroundColor DarkGray
