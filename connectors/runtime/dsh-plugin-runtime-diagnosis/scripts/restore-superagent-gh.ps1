# restore-superagent-gh.ps1
# 启动自愈脚本（幂等）。做三件事：
#   1) 保证 dsh-superagent 调用 gh 的隔离目录里有可用凭据
#   2) 保证「工单目录用中文名」的代码补丁在升级/重装后仍然存在
#   3) 自检执行账号身份
#
# 背景：
#   - 插件子进程环境只继承 PATH + 自己声明的变量，APPDATA 被丢弃；
#     它用 GH_CONFIG_DIR 指向 <state>/web-superagent/gh-config，但该目录不填凭据，
#     症状 = 管理页报「读不到它的账号」。
#   - 插件用 WorktreeNameSchema 强制英文 kebab-case，并要求模型把中文标题翻成英文，
#     导致工单目录名是 list-repo-root-xxxx 这类看不懂的串。
#
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File restore-superagent-gh.ps1

$ErrorActionPreference = "Continue"

# 不写死盘符：优先 DSH_HOME，其次探测常见位置。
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
$profileName = if (Test-Path (Join-Path $dshHome "profiles\desktop")) { "desktop" } else { "web" }
$profileDir = Join-Path $dshHome "profiles\$profileName"
$pkgLib     = Join-Path $profileDir "node_modules\@reserendipity\dsh-superagent\lib\index.js"
$source     = Join-Path $dshHome "superagent-gh\hosts.yml"
$targetDir  = Join-Path $dshHome "state\superagent\gh-config"
$target     = Join-Path $targetDir "hosts.yml"
$gh = (Get-Command gh.exe -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = "C:\Program Files\GitHub CLI\gh.exe" }

# ── 1. gh 隔离目录凭据 ───────────────────────────────────────
if (-not (Test-Path $source)) {
    Write-Output "[restore] 主副本不存在：$source（跳过凭据恢复）"
} else {
    New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
    $needRestore = $true
    if (Test-Path $target) {
        $existing = [System.IO.File]::ReadAllText($target, [System.Text.Encoding]::UTF8)
        if ($existing -match 'oauth_token:\s*\S{20,}') { $needRestore = $false }
    }
    if ($needRestore) {
        Copy-Item $source $target -Force
        Write-Output "[restore] 已恢复 gh-config 凭据"
    } else {
        Write-Output "[restore] gh-config 凭据有效，跳过"
    }
}

# ── 2. 代码补丁（升级/重装后自动重打）────────────────────────
# 所有工单共用同一个工作目录（目录名保持英文，中文显示交给第 3 步映射表）
# 注：preset 补丁已在升级到 0.2.2 后撤除，改用插件原生 Worker/Router preset
if (Test-Path $pkgLib) {
    $js = [System.IO.File]::ReadAllText($pkgLib, [System.Text.Encoding]::UTF8)
    $patched = $js
    $applied = $false

    $oldDir = 'directory: join(executionRoot(settings, stateDir), name),'
    $newDir = 'directory: executionRoot(settings, stateDir),'
    if ($patched.Contains($oldDir)) { $patched = $patched.Replace($oldDir, $newDir); $applied = $true; Write-Output "[restore] 打补丁：共用固定工作目录" }
    elseif ($patched -match 'directory:\s*executionRoot\(settings, stateDir\),') { Write-Output "[restore] 补丁（固定工作目录）已存在" }

    if ($applied) {
        $hasBom = $false
        $bytes = [System.IO.File]::ReadAllBytes($pkgLib)
        if ($bytes.Length -gt 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { $hasBom = $true }
        $enc = if ($hasBom) { [System.Text.UTF8Encoding]::new($true) } else { [System.Text.UTF8Encoding]::new($false) }
        [System.IO.File]::WriteAllText($pkgLib, $patched, $enc)
        Write-Output "[restore] 补丁已写入"
    }
} else {
    Write-Output "[restore] 插件未安装，跳过补丁"
}

# ── 3. 工作区显示名映射 + 清理失效条目 ──────────────────────
# 存储层保持英文目录（模型与工具链用），显示层按映射表换成中文 title。
$wsFile  = Join-Path $dshHome "storages\workspace.json"
$mapFile = Join-Path $dshHome "superagent-gh\workspace-titles.json"
if (Test-Path $wsFile) {
    try {
        $data = [System.IO.File]::ReadAllText($wsFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json

        $map = @{}
        if (Test-Path $mapFile) {
            $m = [System.IO.File]::ReadAllText($mapFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
            foreach ($p in $m.PSObject.Properties) { $map[$p.Name] = [string]$p.Value }
        }

        $remove  = @()
        $renamed = 0
        foreach ($prop in $data.tables.workspaces.PSObject.Properties) {
            $path = [string]$prop.Value.path
            if ($path -and -not (Test-Path -LiteralPath $path)) { $remove += $prop.Name; continue }
            if ($map.ContainsKey($path)) {
                $want = $map[$path]
                if ([string]$prop.Value.title -ne $want) { $prop.Value.title = $want; $renamed++ }
            }
        }

        $dirty = $false
        if ($remove.Count -gt 0) {
            foreach ($id in $remove) { $data.tables.workspaces.PSObject.Properties.Remove($id) }
            $data.global.workspaceIds = @($data.global.workspaceIds | Where-Object { $remove -notcontains $_ })
            $dirty = $true
            Write-Output ("[restore] 已清理 " + $remove.Count + " 个失效工作区条目")
        }
        if ($renamed -gt 0) {
            $dirty = $true
            Write-Output ("[restore] 已按映射表改名 " + $renamed + " 个工作区")
        }
        if ($dirty) {
            $json = $data | ConvertTo-Json -Depth 12
            [System.IO.File]::WriteAllText($wsFile, $json, [System.Text.UTF8Encoding]::new($false))
        } elseif ($remove.Count -eq 0 -and $renamed -eq 0) {
            Write-Output "[restore] 工作区列表无需变更"
        }
    } catch {
        Write-Output ("[restore] 工作区处理失败：" + $_.Exception.Message)
    }
}

# ── 4. 身份自检（不打印 token）──────────────────────────────
if ((Test-Path $gh) -and (Test-Path $targetDir)) {
    $savedCfg = $env:GH_CONFIG_DIR
    $savedTok = $env:GH_TOKEN
    $env:GH_CONFIG_DIR = $targetDir
    Remove-Item Env:GH_TOKEN -ErrorAction SilentlyContinue
    try {
        $login = (& $gh api user 2>$null) | ConvertFrom-Json
        if ($login) { Write-Output ("[restore] 身份校验通过: " + $login.login) }
        else { Write-Output "[restore] 身份校验失败：无输出" }
    } catch {
        Write-Output "[restore] 身份校验失败"
    } finally {
        if ($null -ne $savedCfg) { $env:GH_CONFIG_DIR = $savedCfg } else { Remove-Item Env:GH_CONFIG_DIR -ErrorAction SilentlyContinue }
        if ($null -ne $savedTok) { $env:GH_TOKEN = $savedTok }
    }
}

exit 0