<#
.SYNOPSIS
    校验审查记录是否包含“设计依据 / 验证记录 / 决策说明”三节且有实质内容。
.EXAMPLE
    powershell -NoProfile -File .\scripts\检查\check-review-record.ps1 -Path "docs\审查记录\验收整改\R-004-MySQL持久化复验.md"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Path
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $Path)) {
    Write-Host ("[FAIL] 文件不存在: {0}" -f $Path) -ForegroundColor Red
    exit 1
}

$lines = @(Get-Content -LiteralPath $Path -Encoding UTF8)
$failed = $false
$sections = @("设计依据", "验证记录", "决策说明")

foreach ($section in $sections) {
    $start = -1
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match ("^#+\s*.*" + [regex]::Escape($section))) {
            $start = $i
            break
        }
    }
    if ($start -lt 0) {
        Write-Host ("[FAIL] 缺少章节: {0}" -f $section) -ForegroundColor Red
        $failed = $true
        continue
    }

    $body = @()
    for ($j = $start + 1; $j -lt $lines.Count; $j++) {
        if ($lines[$j] -match '^#+\s') { break }
        if ($lines[$j].Trim() -ne "") { $body += $lines[$j].Trim() }
    }
    if ($body.Count -eq 0) {
        Write-Host ("[FAIL] 章节为空: {0}" -f $section) -ForegroundColor Red
        $failed = $true
    } else {
        Write-Host ("[PASS] {0}（{1} 行内容）" -f $section, $body.Count) -ForegroundColor Green
    }
}

# 验证记录需要出现可执行证据
$allText = $lines -join "`n"
if ($allText -notmatch 'pytest|npm test|uv run|Invoke-WebRequest|curl|压测|alembic') {
    Write-Host "[WARN] 验证记录未发现可执行命令或压测描述，补上命令原文更可复核" -ForegroundColor Yellow
}

if ($failed) {
    Write-Host ""
    Write-Host "审查记录不完整，补齐后再交付。" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "审查记录三节齐全。" -ForegroundColor Green
exit 0
