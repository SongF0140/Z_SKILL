<#
.SYNOPSIS
    提交前仓库自检：分支、敏感文件、验收资料忽略、README/.gitignore 同步、所有者改动。
.EXAMPLE
    powershell -NoProfile -File .\scripts\检查\check-repo-hygiene.ps1
.EXAMPLE
    powershell -NoProfile -File .\scripts\检查\check-repo-hygiene.ps1 -Strict
#>
param([switch]$Strict)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$root = (git rev-parse --show-toplevel).Trim()
if (-not $root) {
    Write-Host "不在 git 仓库内。" -ForegroundColor Red
    exit 1
}
Set-Location $root

$issues = 0
$warnings = 0

function Write-Item {
    param([string]$Level, [string]$Message)
    $color = "Green"
    if ($Level -eq "FAIL") { $color = "Red"; $script:issues++ }
    elseif ($Level -eq "WARN") { $color = "Yellow"; $script:warnings++ }
    Write-Host ("[{0}] {1}" -f $Level, $Message) -ForegroundColor $color
}

Write-Host "仓库: $root"
Write-Host ("分支: {0}" -f (git branch --show-current).Trim())
Write-Host ""

# 1. 已跟踪的敏感/产物文件
$tracked = @(git ls-files)
$bad = @($tracked | Where-Object {
    ($_ -match '(^|/)\.env($|\.)' -and $_ -notmatch 'example') -or
    ($_ -match '\.(pem|key|log|db|sqlite|sqlite3)$')
})
if ($bad.Count -gt 0) {
    Write-Item "FAIL" ("已跟踪敏感/产物文件: {0}" -f ($bad -join ", "))
} else {
    Write-Item "PASS" "未发现已跟踪的密钥、日志或本地数据库"
}

# 2. 验收资料是否被忽略
git check-ignore -q "z_测试反馈"
if ($LASTEXITCODE -eq 0) {
    Write-Item "PASS" "z_测试反馈 已被 .gitignore 忽略"
} else {
    Write-Item "WARN" "z_测试反馈 未被忽略，确认是否需要加入 .gitignore"
}

# 3. 工作区改动
$status = @(git -c core.quotepath=false status --porcelain)
$codeChanged = @($status | Where-Object { $_ -match 'campus-overflow-ai/' })
$recordChanged = @($status | Where-Object { $_ -match 'docs[/\\]审查记录' })
$docChanged = @($status | Where-Object { $_ -match '(README\.md|\.gitignore)$' })

if ($status.Count -eq 0) {
    Write-Item "PASS" "工作区干净"
} else {
    Write-Item "WARN" ("工作区有 {0} 项改动，提交前逐项确认" -f $status.Count)
}

if ($codeChanged.Count -gt 0 -and $recordChanged.Count -eq 0) {
    Write-Item "WARN" "代码有改动但审查记录未变，确认是否需要补 docs/审查记录"
}
if ($codeChanged.Count -gt 0 -and $docChanged.Count -eq 0) {
    Write-Item "WARN" "代码有改动但 README/.gitignore 未变，确认是否需要同步"
}

# 4. 所有者自己的改动不得提交
$ownerFiles = @($status | Where-Object { $_ -match 'frontend[/\\]next\.config\.ts' })
if ($ownerFiles.Count -gt 0) {
    Write-Item "WARN" "frontend/next.config.ts 是所有者改动，提交时不要包含"
}

# 5. 远端同步状态
$branchInfo = (git status -sb | Select-Object -First 1).Trim()
Write-Host ""
Write-Host ("状态: {0}" -f $branchInfo)

if ($Strict -and ($issues -gt 0)) {
    Write-Host ""
    Write-Host "严格模式下存在 FAIL 项，阻止提交。" -ForegroundColor Red
    exit 1
}
exit 0
