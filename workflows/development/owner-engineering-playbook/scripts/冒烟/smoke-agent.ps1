<#
.SYNOPSIS
    Agent 冒烟：按改动范围跑 vitest，再跑 eslint 与 tsc，不跑全量。
.EXAMPLE
    powershell -NoProfile -File .\scripts\冒烟\smoke-agent.ps1 -TestFiles tests/registry.test.ts
#>
param(
    [Parameter(Mandatory = $true)]
    [string[]]$TestFiles,
    [switch]$SkipTypecheck
)

$ErrorActionPreference = "Stop"
$root = (git rev-parse --show-toplevel).Trim()
if (-not $root) {
    Write-Host "不在 git 仓库内。" -ForegroundColor Red
    exit 1
}

$agent = Join-Path $root "campus-overflow-ai\agent"
if (-not (Test-Path -LiteralPath $agent)) {
    Write-Host ("[FAIL] 找不到 Agent 目录: {0}" -f $agent) -ForegroundColor Red
    exit 1
}
Set-Location $agent

$failed = $false

Write-Host ("[RUN] npm test -- {0}" -f ($TestFiles -join " ")) -ForegroundColor Cyan
& npm test -- @TestFiles
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] vitest" -ForegroundColor Red
    $failed = $true
} else {
    Write-Host "[PASS] vitest" -ForegroundColor Green
}

Write-Host "[RUN] npm run lint" -ForegroundColor Cyan
& npm run lint
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] eslint" -ForegroundColor Red
    $failed = $true
} else {
    Write-Host "[PASS] eslint" -ForegroundColor Green
}

if (-not $SkipTypecheck) {
    Write-Host "[RUN] npm run typecheck" -ForegroundColor Cyan
    & npm run typecheck
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] tsc" -ForegroundColor Red
        $failed = $true
    } else {
        Write-Host "[PASS] tsc" -ForegroundColor Green
    }
}

if ($failed) {
    Write-Host ""
    Write-Host "Agent 冒烟未通过，修复后再提交。" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Agent 冒烟通过（LLM / MCP / FastAPI 均为 mock，不代表真实联调）。" -ForegroundColor Green
exit 0
