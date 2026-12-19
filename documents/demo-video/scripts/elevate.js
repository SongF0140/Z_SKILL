// elevate.js —— 提权执行器：把录制脚本提到"当前登录用户的交互桌面"上运行。
// 为什么：DSH 等跑在 Session 0（服务会话）里，Playwright 截屏是空白、mss 抓黑帧；提权后才有真实画面。
//
// 用法（在项目 work 目录下）：
//   node <skill>/scripts/elevate.js v6-take.js            # 或拷到 work/ 后 node elevate.js v6-take.js
// 机制：把"cd 工作目录 → 用当前 node 跑脚本 → 输出写 %TEMP%\elev-out.txt → 追加 EXITCODE=" 写成
//       UTF-8 BOM 的 .ps1，Start-Process -Verb RunAs -Wait 在交互桌面执行。
// 日志：%TEMP%\elev-out.txt（UTF-16LE；控制台里中文乱码属正常——要读关键值请写 UTF-8 文件或 -Encoding Unicode）。
// 退出码约定：0 成功；1 异常；2 演示失败可重录；3 precheck 不满足；4 登录失败。
const { spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

const script = process.argv[2];
const args = process.argv.slice(3);
if (!script) { console.error('用法: node elevate.js <script.js> [args...]'); process.exit(2); }

const work = process.cwd();
const scriptPath = fs.existsSync(path.join(work, script)) ? path.join(work, script) : path.resolve(__dirname, script);
const node = process.execPath; // 用当前 node，避免提权后 PATH 里找不到
const logFile = path.join(os.tmpdir(), 'elev-out.txt');
const argList = args.map(a => `'${a}'`).join(' ');

const ps1 = [
  '$ErrorActionPreference = "Continue"',
  `Set-Location -LiteralPath '${work}'`,
  `& '${node}' '${scriptPath}' ${argList} *> '${logFile}'`,
  `Add-Content -LiteralPath '${logFile}' -Value ('EXITCODE=' + $LASTEXITCODE)`,
].join('\r\n');
const runner = path.join(os.tmpdir(), 'run_step.ps1');
fs.writeFileSync(runner, '\ufeff' + ps1, 'utf8');
try { fs.unlinkSync(logFile); } catch (e) { }

const r = spawnSync('powershell', ['-NoProfile', '-Command',
  `Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File','${runner}') -Verb RunAs -Wait`],
  { encoding: 'utf8', timeout: 1800000 });
console.log('elevation rc', r.status, (r.stderr || '').slice(0, 200));
const txt = fs.existsSync(logFile) ? fs.readFileSync(logFile, 'utf16le') : 'no log';
console.log('---- LOG ----');
console.log(txt.slice(-6000));
if (!fs.existsSync(logFile)) process.exit(1);
const m = txt.match(/EXITCODE=(\d+)\s*$/);
process.exit(m ? parseInt(m[1], 10) : 1);
