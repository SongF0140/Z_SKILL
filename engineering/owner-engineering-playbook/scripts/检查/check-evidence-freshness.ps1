<#
.SYNOPSIS
    证据新鲜度自检：检查证据是否绑定当前 HEAD、是否超期、是否记录环境指纹。
.EXAMPLE
    powershell -NoProfile -File .\scripts\检查\check-evidence-freshness.ps1
.EXAMPLE
    powershell -NoProfile -File .\scripts\检查\check-evidence-freshness.ps1 -EvidencePath "z_测试反馈" -MaxAgeDays 7 -Strict
#>
param(
    [string]$EvidencePath = "z_测试反馈",
    [int]$MaxAgeDays = 7,
    [switch]$Strict
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$root = (git rev-parse --show-toplevel).Trim()
if (-not $root) {
    Write-Host "不在 git 仓库内。" -ForegroundColor Red
    exit 1
}
Set-Location $root

$head = (git rev-parse HEAD).Trim()
$headShort = $head.Substring(0, 7)
Write-Host ("当前 HEAD: {0}" -f $headShort)
Write-Host ("证据目录: {0}" -f $EvidencePath)
Write-Host ""

if (-not (Test-Path -LiteralPath $EvidencePath)) {
    Write-Host ("[FAIL] 证据目录不存在: {0}" -f $EvidencePath) -ForegroundColor Red
    exit 1
}

$files = @(Get-ChildItem -LiteralPath $EvidencePath -Recurse -File | Where-Object { @('.json', '.md', '.log') -contains $_.Extension })
if ($files.Count -eq 0) {
    Write-Host "[WARN] 目录下没有 json/md/log 证据文件" -ForegroundColor Yellow
    exit 0
}

$warnings = 0
$passes = 0
$now = Get-Date

foreach ($file in $files) {
    $relative = $file.FullName.Substring($root.Length).TrimStart('\', '/')
    $text = ""
    try {
        $text = [System.IO.File]::ReadAllText($file.FullName, [System.Text.Encoding]::UTF8)
    } catch {
        Write-Host ("[WARN] 无法读取 {0}" -f $relative) -ForegroundColor Yellow
        $warnings++
        continue
    }

    $fileIssues = @()

    # 1. commit 绑定
    $hashMatch = [regex]::Match($text, '\b[0-9a-f]{40}\b')
    if ($hashMatch.Success) {
        if ($hashMatch.Value -ne $head) {
            $fileIssues += ("绑定 {0}，与当前 HEAD {1} 不一致" -f $hashMatch.Value.Substring(0, 7), $headShort)
        }
    } else {
        $fileIssues += "未发现 40 位 commit 绑定"
    }

    # 2. 时效
    $ageDays = ($now - $file.LastWriteTime).TotalDays
    if ($ageDays -gt $MaxAgeDays) {
        $fileIssues += ("最后修改于 {0:N1} 天前，超过 {1} 天" -f $ageDays, $MaxAgeDays)
    }

    # 3. 环境指纹
    if ($text -notmatch '127\.0\.0\.1|localhost|:8\d{3}|campus_overflow|database|workers') {
        $fileIssues += "未记录环境指纹（地址/端口/库名/worker）"
    }

    if ($fileIssues.Count -gt 0) {
        Write-Host ("[WARN] {0}" -f $relative) -ForegroundColor Yellow
        foreach ($issue in $fileIssues) {
            Write-Host ("       - {0}" -f $issue) -ForegroundColor Yellow
        }
        $warnings++
    } else {
        Write-Host ("[PASS] {0}" -f $relative) -ForegroundColor Green
        $passes++
    }
}

Write-Host ""
Write-Host ("汇总: PASS {0} / WARN {1}" -f $passes, $warnings)

if ($Strict -and $warnings -gt 0) {
    Write-Host "严格模式下存在过期或未绑定证据，先重跑再交付。" -ForegroundColor Red
    exit 1
}
exit 0
