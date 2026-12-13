# 乱琼碎玉 Wiki 镜像 · 一键部署到香港/境外 VPS
#
# 用法（在 wiki-mirror 目录下，先确认 dist 已生成）：
#   .\deploy\deploy-vps.ps1 -Server 1.2.3.4 -Domain wiki.example.com
#   .\deploy\deploy-vps.ps1 -Server 1.2.3.4 -User ubuntu -Key C:\Users\me\.ssh\id_ed25519
#
# 做了什么：打包 dist → 上传 → 解压到 /var/www/lqsy → 装/配置 nginx → 重载 →（可选）申请证书
param(
    [Parameter(Mandatory = $true)][string]$Server,
    [string]$User = "root",
    [int]$Port = 22,
    [string]$Key = "",
    [string]$Domain = "",
    [string]$RemoteDir = "/var/www/lqsy",
    [switch]$SkipCert
)

$OutputEncoding = [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path "$root\dist\index.html")) {
    throw "找不到 dist\index.html，请先运行: python mirror.py build"
}

$sshArgs = @("-p", $Port, "-o", "StrictHostKeyChecking=accept-new")
$scpArgs = @("-P", $Port, "-o", "StrictHostKeyChecking=accept-new")
if ($Key) {
    $sshArgs += @("-i", $Key)
    $scpArgs += @("-i", $Key)
}
$target = "$User@$Server"

# ---------- 1. 打包 ----------
Write-Host "[1/5] 打包 dist ..." -ForegroundColor Cyan
$tar = Join-Path $root "deploy\site.tar.gz"
if (Test-Path $tar) { Remove-Item $tar -Force }
Push-Location "$root\dist"
try {
    tar -czf $tar .
    if ($LASTEXITCODE -ne 0) { throw "tar 打包失败" }
} finally {
    Pop-Location
}
$mb = [math]::Round((Get-Item $tar).Length / 1MB, 2)
Write-Host "      site.tar.gz = $mb MB" -ForegroundColor DarkGray

# ---------- 2. 上传 ----------
Write-Host "[2/5] 上传到 $Server ..." -ForegroundColor Cyan
& scp @scpArgs $tar "${target}:/tmp/lqsy-site.tar.gz"
if ($LASTEXITCODE -ne 0) { throw "scp 上传失败，检查 IP / 密码 / 密钥" }

$conf = Join-Path $root "deploy\nginx-lqsy.conf"
& scp @scpArgs $conf "${target}:/tmp/nginx-lqsy.conf"
if ($LASTEXITCODE -ne 0) { throw "配置上传失败" }

# ---------- 3. 解压 + 装 nginx ----------
Write-Host "[3/5] 解压并安装 nginx ..." -ForegroundColor Cyan
$remote = @"
set -e
if ! command -v nginx >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq && apt-get install -y -qq nginx
  elif command -v dnf >/dev/null 2>&1; then
    dnf install -y -q nginx
  elif command -v yum >/dev/null 2>&1; then
    yum install -y -q nginx
  fi
fi
mkdir -p $RemoteDir
rm -rf $RemoteDir/*
tar -xzf /tmp/lqsy-site.tar.gz -C $RemoteDir
chown -R root:root $RemoteDir
chmod -R a+rX $RemoteDir
echo '已解压:' `$(ls -1 $RemoteDir | wc -l) '个条目'
"@
$remote | & ssh @sshArgs $target "bash -s"
if ($LASTEXITCODE -ne 0) { throw "远程解压失败" }

# ---------- 4. 配置 nginx ----------
Write-Host "[4/5] 配置 nginx ..." -ForegroundColor Cyan
$serverName = if ($Domain) { $Domain } else { "_" }
$remote2 = @"
set -e
sed 's/wiki\.example\.com/$serverName/' /tmp/nginx-lqsy.conf > /etc/nginx/sites-available/lqsy
ln -sf /etc/nginx/sites-available/lqsy /etc/nginx/sites-enabled/lqsy
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl enable nginx >/dev/null 2>&1 || true
systemctl reload nginx || systemctl restart nginx
echo 'nginx 已重载'
"@
$remote2 | & ssh @sshArgs $target "bash -s"
if ($LASTEXITCODE -ne 0) { throw "nginx 配置失败，登录服务器看 nginx -t 的输出" }

# ---------- 5. 证书 ----------
if ($Domain -and -not $SkipCert) {
    Write-Host "[5/5] 申请 HTTPS 证书（Let's Encrypt）..." -ForegroundColor Cyan
    $remote3 = @"
set -e
if ! command -v certbot >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get install -y -qq certbot python3-certbot-nginx
  fi
fi
certbot --nginx -d $Domain --non-interactive --agree-tos --register-unsafely-without-email --redirect
systemctl reload nginx
"@
    $remote3 | & ssh @sshArgs $target "bash -s"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "      证书申请失败（常见原因：域名还没解析到本机）。可稍后手动执行：" -ForegroundColor Yellow
        Write-Host "      certbot --nginx -d $Domain --redirect" -ForegroundColor Yellow
    }
} else {
    Write-Host "[5/5] 跳过证书（未指定 -Domain 或加了 -SkipCert）" -ForegroundColor DarkGray
}

$url = if ($Domain) { "https://$Domain" } else { "http://$Server" }
Write-Host ""
Write-Host "部署完成 → $url" -ForegroundColor Green
Write-Host "自检命令:" -ForegroundColor DarkGray
Write-Host "  curl -sI $url/ | head -3" -ForegroundColor DarkGray
