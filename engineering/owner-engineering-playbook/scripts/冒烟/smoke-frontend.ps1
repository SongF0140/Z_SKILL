<#
.SYNOPSIS
    前端冒烟：按改动范围跑 vitest，再跑 eslint 与 tsc，不跑全量。
.EXAMPLE
    powershell -NoProfile -File .\scripts\冒烟\smoke-frontend.ps1 -TestFiles src/features/auth/LoginForm.test.tsx
.EXAMPLE
    powershell -NoProfile -File .\scripts\冒烟\smoke-frontend.ps1 -TestFiles "src/app/api/backend/[...path]/route.test.ts" -SkipTypecheck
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

$frontend = Join-Path $root "campus-overflow-ai\frontend"
if (-not (Test-Path -LiteralPath $frontend)) {
    Write-Host ("[FAIL] 找不到前端目录: {0}" -f $frontend) -ForegroundColor Red
    exit 1
}
Set-Location $frontend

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
    $tsc = Join-Path $frontend "node_modules\.bin\tsc.cmd"
    if ((Test-Path -LiteralPath $tsc) -and (Test-Path -LiteralPath (Join-Path $frontend "tsconfig.json"))) {
        Write-Host "[RUN] tsc --noEmit" -ForegroundColor Cyan
        & $tsc --noEmit
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[FAIL] tsc" -ForegroundColor Red
            $failed = $true
        } else {
            Write-Host "[PASS] tsc" -ForegroundColor Green
        }
    } else {
        Write-Host "[WARN] 未找到本地 tsc 或 tsconfig.json，跳过类型检查" -ForegroundColor Yellow
    }
}

if ($failed) {
    Write-Host ""
    Write-Host "前端冒烟未通过，修复后再提交。" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "前端冒烟通过。" -ForegroundColor Green
exit 0
