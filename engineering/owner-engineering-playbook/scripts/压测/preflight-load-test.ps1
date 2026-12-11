<#
.SYNOPSIS
    压测前自检：后端存活、token 有效期、认证可用、worker 数量、访问日志开关、端口监听。
.EXAMPLE
    powershell -NoProfile -File .\scripts\压测\preflight-load-test.ps1
.EXAMPLE
    powershell -NoProfile -File .\scripts\压测\preflight-load-test.ps1 -BaseUrl http://127.0.0.1:8000 -TokenFile "$env:TEMP\bench_token.txt"
#>
param(
    [string]$BaseUrl = "http://127.0.0.1:8000",
    [string]$TokenFile = (Join-Path $env:TEMP "bench_token.txt")
)

$ErrorActionPreference = "Stop"
$script:failed = $false

function Write-Result {
    param([string]$Name, [string]$Level, [string]$Detail)
    $color = "Green"
    if ($Level -eq "FAIL") { $color = "Red"; $script:failed = $true }
    elseif ($Level -eq "WARN") { $color = "Yellow" }
    Write-Host ("[{0}] {1} - {2}" -f $Level, $Name, $Detail) -ForegroundColor $color
}

# 1. 后端存活
try {
    $health = Invoke-WebRequest -Uri "$BaseUrl/health" -TimeoutSec 5 -UseBasicParsing
    if ($health.StatusCode -eq 200) {
        Write-Result "backend" "PASS" "HTTP 200"
    } else {
        Write-Result "backend" "FAIL" ("HTTP {0}" -f $health.StatusCode)
    }
} catch {
    Write-Result "backend" "FAIL" $_.Exception.Message
}

# 2. token 文件与过期时间
$token = ""
if (-not (Test-Path -LiteralPath $TokenFile)) {
    Write-Result "token" "FAIL" ("缺少 {0}" -f $TokenFile)
} else {
    $token = (Get-Content -LiteralPath $TokenFile -Raw).Trim()
    $parts = $token.Split(".")
    if ($parts.Length -ne 3) {
        Write-Result "token" "FAIL" "不是三段式 JWT"
    } else {
        try {
            $b64 = $parts[1].Replace("-", "+").Replace("_", "/")
            $mod = $b64.Length % 4
            if ($mod -eq 2) { $b64 += "==" }
            elseif ($mod -eq 3) { $b64 += "=" }
            $json = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b64))
            $claims = $json | ConvertFrom-Json
            $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
            $remain = [int64]$claims.exp - $now
            if ($remain -gt 300) {
                Write-Result "token" "PASS" ("exp 剩余 {0} 秒" -f $remain)
            } elseif ($remain -gt 0) {
                Write-Result "token" "WARN" ("exp 仅剩 {0} 秒，长测会中途 401" -f $remain)
            } else {
                Write-Result "token" "FAIL" ("exp 已过期 {0} 秒" -f (-$remain))
            }
        } catch {
            Write-Result "token" "FAIL" "无法解析 JWT 载荷"
        }
    }
}

# 3. 认证接口
if ($token -ne "") {
    try {
        $me = Invoke-WebRequest -Uri "$BaseUrl/api/users/me" -Headers @{ Authorization = "Bearer $token" } -TimeoutSec 5 -UseBasicParsing
        if ($me.StatusCode -eq 200) {
            Write-Result "auth" "PASS" "/api/users/me 返回 200"
        } else {
            Write-Result "auth" "FAIL" ("HTTP {0}" -f $me.StatusCode)
        }
    } catch {
        $code = 0
        if ($null -ne $_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
        Write-Result "auth" "FAIL" ("HTTP {0}" -f $code)
    }
}

# 4. worker 数量（serve.py 会拉起多个 python 子进程）
try {
    $procs = @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -and $_.CommandLine -match "serve\.py|uvicorn|multiprocessing\.spawn" })
    if ($procs.Count -ge 2) {
        Write-Result "workers" "PASS" ("检测到 {0} 个服务进程" -f $procs.Count)
    } else {
        Write-Result "workers" "WARN" ("仅检测到 {0} 个，确认后端是否用 serve.py 启动" -f $procs.Count)
    }
} catch {
    Write-Result "workers" "WARN" "无法枚举进程，请手动确认多 worker"
}

# 5. 访问日志开关（需要与后端启动命令在同一个 shell）
if ($env:UVICORN_ACCESS_LOG -eq "false") {
    Write-Result "access-log" "PASS" "当前 shell 已设置 UVICORN_ACCESS_LOG=false"
} else {
    Write-Result "access-log" "WARN" "长测前请在启动后端的 shell 设置 UVICORN_ACCESS_LOG=false"
}

# 6. 端口监听
$port = 8000
try {
    $uri = [Uri]$BaseUrl
    if ($uri.Port -gt 0) { $port = $uri.Port }
} catch {
    # BaseUrl 非法时沿用默认端口
}
try {
    $listeners = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction Stop)
    if ($listeners.Count -ge 1) {
        Write-Result "port" "PASS" ("{0} 正在监听" -f $port)
    } else {
        Write-Result "port" "WARN" ("{0} 未检测到监听" -f $port)
    }
} catch {
    Write-Result "port" "WARN" "Get-NetTCPConnection 不可用，跳过端口检查"
}

# 7. 推荐命令
Write-Host ""
Write-Host "推荐压测命令（在 campus-overflow-ai 目录执行）：" -ForegroundColor Cyan
$loadCommand = 'uv run --project backend python scripts/load_test.py --url {0}/api/courses --paths "/api/courses,/api/questions?page=1&page_size=20,/api/search?q=os,/api/users/me,/api/tags" --token-file "{1}" --concurrency 100 --duration 1800 --timeout 15 --warmup 10 --min-success-rate 99 --max-p95-ms 800' -f $BaseUrl, $TokenFile
Write-Host $loadCommand

if ($script:failed) {
    Write-Host ""
    Write-Host "存在 FAIL 项，先修复再压测。" -ForegroundColor Red
    exit 1
}
Write-Host ""
Write-Host "自检通过，可以开始压测。" -ForegroundColor Green
exit 0
