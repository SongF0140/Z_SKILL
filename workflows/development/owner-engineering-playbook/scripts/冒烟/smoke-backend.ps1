<#
.SYNOPSIS
    后端冒烟：按改动范围跑 pytest，再跑 ruff 与 lint-imports，不跑全量。
.EXAMPLE
    powershell -NoProfile -File .\scripts\冒烟\smoke-backend.ps1 -TestFiles tests\test_qa_certify_mysql.py
.EXAMPLE
    powershell -NoProfile -File .\scripts\冒烟\smoke-backend.ps1 -TestFiles tests\test_interaction_mysql_concurrency.py,tests\test_qa_certify_mysql.py
.EXAMPLE
    powershell -NoProfile -File .\scripts\冒烟\smoke-backend.ps1 -TestFiles tests\test_cache.py -SkipLint
#>
param(
    [Parameter(Mandatory = $true)]
    [string[]]$TestFiles,
    [switch]$SkipLint
)

$ErrorActionPreference = "Stop"
$root = (git rev-parse --show-toplevel).Trim()
if (-not $root) {
    Write-Host "不在 git 仓库内。" -ForegroundColor Red
    exit 1
}

$backend = Join-Path $root "campus-overflow-ai\backend"
if (-not (Test-Path -LiteralPath $backend)) {
    Write-Host ("[FAIL] 找不到后端目录: {0}" -f $backend) -ForegroundColor Red
    exit 1
}
Set-Location $backend

$failed = $false

Write-Host ("[RUN] uv run pytest {0} -q" -f ($TestFiles -join " ")) -ForegroundColor Cyan
& uv run pytest @TestFiles -q
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] pytest" -ForegroundColor Red
    $failed = $true
} else {
    Write-Host "[PASS] pytest" -ForegroundColor Green
}

if (-not $SkipLint) {
    Write-Host "[RUN] uv run ruff check ." -ForegroundColor Cyan
    & uv run ruff check .
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] ruff" -ForegroundColor Red
        $failed = $true
    } else {
        Write-Host "[PASS] ruff" -ForegroundColor Green
    }

    Write-Host "[RUN] uv run lint-imports" -ForegroundColor Cyan
    & uv run lint-imports
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] lint-imports（分层契约被破坏）" -ForegroundColor Red
        $failed = $true
    } else {
        Write-Host "[PASS] lint-imports" -ForegroundColor Green
    }
}

if ($failed) {
    Write-Host ""
    Write-Host "冒烟未通过，修复后再提交。" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "冒烟通过。若本次涉及表结构，另跑 uv run alembic upgrade head。" -ForegroundColor Green
exit 0
