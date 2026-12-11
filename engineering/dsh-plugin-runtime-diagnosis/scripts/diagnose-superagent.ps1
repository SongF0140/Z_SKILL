# diagnose-superagent.ps1
# 目的：一条命令判断 dsh-superagent 处于排查模型的哪一层，并给出下一步。
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File diagnose-superagent.ps1
# 输出：每项 PASS / FAIL / WARN + 结论。只读，不修改任何东西。

$ErrorActionPreference = "Continue"

# 不写死盘符：优先 DSH_HOME，其次探测常见位置，都没有就说清楚怎么给。
$dshHome = $env:DSH_HOME
if (-not $dshHome) {
    foreach ($c in @("D:\DSH\data", (Join-Path $HOME ".dsh"), (Join-Path $HOME ".deepseek-harness"))) {
        if (Test-Path $c) { $dshHome = $c; break }
    }
}
if (-not $dshHome) {
    Write-Output "[FAIL] 找不到 DSH 数据目录：请先设置 `$env:DSH_HOME（例如 D:\DSH\data）"
    exit 1
}
$profileDir = Join-Path $dshHome "profiles\web"
$stateDir   = Join-Path $dshHome "state\web-superagent"

# gh 也按 PATH 找，找不到再退到默认安装路径。
$gh = (Get-Command gh.exe -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = "C:\Program Files\GitHub CLI\gh.exe" }

function Line($level, $name, $detail) {
    Write-Output ("[{0,-4}] {1,-34} {2}" -f $level, $name, $detail)
}

# ── 第 1 层：落盘 ─────────────────────────────────────────────
$pkgDir = Join-Path $profileDir "node_modules\@reserendipity\dsh-superagent"
if (Test-Path $pkgDir) { Line "PASS" "1a 包已落盘" $pkgDir }
else { Line "FAIL" "1a 包已落盘" "未找到，需 dsh plugin add" }

# ── 第 2 层：加载注册 ─────────────────────────────────────────
$pj = Join-Path $profileDir "package.json"
$inBundles = $false
if (Test-Path $pj) {
    try {
        $j = [System.IO.File]::ReadAllText($pj, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
        $inBundles = @($j.dsh.profile.bundles) -contains "@reserendipity/dsh-superagent"
        Line $(if ($inBundles) { "PASS" } else { "FAIL" }) "2a 已注册进 bundles" ("共 " + @($j.dsh.profile.bundles).Count + " 条")
    } catch { Line "WARN" "2a 已注册进 bundles" "package.json 解析失败：$($_.Exception.Message)" }
}

# ── 第 3 层：运行时是否真的起来了 ────────────────────────────
$statusFile = Join-Path $stateDir "instance-status.json"
if (Test-Path $statusFile) {
    $st = [System.IO.File]::ReadAllText($statusFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
    Line "PASS" "3a state 目录已初始化" ("writtenAt=" + $st.writtenAt)
    Line $(if ($st.setup.configured) { "PASS" } else { "FAIL" }) "3b 配置已通过" ($st.setup | ConvertTo-Json -Compress)
    Line $(if ($st.health.github.state -eq "ready") { "PASS" } else { "WARN" }) "3c GitHub 源健康" ($st.health.github.state + " | " + $st.health.github.detail)
    Line "INFO" "3d 工单计数" ("open=" + $st.tickets.open + " load=" + $st.load.running + "/" + $st.load.queued + " paused=" + $st.paused)
} else { Line "FAIL" "3a state 目录已初始化" "无 instance-status.json，插件从未加载" }

# ── 子进程凭据：插件用的 gh 隔离目录 ────────────────────────
$pluginCfg = Join-Path $stateDir "gh-config"
$pluginHosts = Join-Path $pluginCfg "hosts.yml"
if ((Test-Path $pluginHosts) -and ([System.IO.File]::ReadAllText($pluginHosts) -match 'oauth_token:\s*\S{20,}')) {
    Line "PASS" "4a gh-config 有凭据" $pluginHosts
} else { Line "FAIL" "4a gh-config 有凭据" "为空或无效 —— 跑 restore-superagent-gh.ps1" }

# ── 用插件的实际身份通道自检 ────────────────────────────────
if ((Test-Path $gh) -and (Test-Path $pluginCfg)) {
    $saved = $env:GH_CONFIG_DIR; $savedTok = $env:GH_TOKEN
    $env:GH_CONFIG_DIR = $pluginCfg
    Remove-Item Env:GH_TOKEN -ErrorAction SilentlyContinue
    try {
        $login = (& $gh api user 2>$null) | ConvertFrom-Json
        if ($login) { Line "PASS" "4b 插件通道身份" $login.login }
        else { Line "FAIL" "4b 插件通道身份" "gh api user 无输出" }
    } catch { Line "FAIL" "4b 插件通道身份" "鉴权失败" }
    finally {
        if ($null -ne $saved) { $env:GH_CONFIG_DIR = $saved } else { Remove-Item Env:GH_CONFIG_DIR -ErrorAction SilentlyContinue }
        if ($null -ne $savedTok) { $env:GH_TOKEN = $savedTok }
    }
}

# ── 执行器配置：工作目录 / 准备命令 ────────────────────────
$db = Join-Path $stateDir "orchestrator.sqlite"
if (Test-Path $db) {
    $py = "D:\ANACONDA\anaconda\python.exe"
    if (Test-Path $py) {
        $code = @'
import sqlite3, json
p = r"__DB__"
con = sqlite3.connect("file:" + p + "?mode=ro", uri=True)
cur = con.cursor()
for t in ("trigger","ticket","outbox"):
    cur.execute("SELECT COUNT(*) FROM " + t); print(t, cur.fetchone()[0])
con.close()
'@
        $code = $code.Replace("__DB__", $db)
        $tmp = Join-Path $env:TEMP "sg_diag.py"
        [System.IO.File]::WriteAllText($tmp, $code, [System.Text.Encoding]::UTF8)
        $counts = & $py $tmp 2>&1
        Line "INFO" "5a 事件/工单库" (($counts -join ", "))
    }
}

Write-Output ""
Write-Output "排查顺序：1a → 2a → 3a → 3b → 4a → 4b → 5a"
Write-Output "FAIL 在最前一层就停，别跳层猜。"
