---
name: dsh-plugin-runtime-diagnosis
description: 排查 DSH 第三方插件安装后无入口、读不到外部 CLI 账号、gh/git/npm 鉴权失败、轮询报错或工单任务未执行。
metadata:
  agent_created: "true"
---

# DSH 插件运行时排查

先定位坏在哪一层，再修。不跳层、每层只用文件/日志/数据库证据说话、不打印或落明文凭据。同类坑第二次出现才写脚本或门禁。

## 三层模型

| 层 | 检查问题 | 证据位置 | 常见症状 |
|---|---|---|---|
| **1 落盘** | 包在 profile 里吗 | `<profile>/node_modules/<pkg>`、`package.json` 的 `dependencies` | 装不上、报错 |
| **2 加载** | 注册进加载列表了吗 | `<profile>/package.json` 的 `dsh.profile.bundles` | 装完无动静 |
| **3 运行时** | 起来了吗、子进程环境对吗 | `<DSH_HOME>/state/<profile>-<pkg>/`、`instance-status.json`、sqlite、DSH 日志 | 有面板但报错/不执行 |

`state` 目录出现即代表 host 插件已加载；此时 UI 无入口问题在 client 注入。

## 十个已验证陷阱（细则见 [已验证陷阱](references/已验证陷阱.md)）

| 症状 | 条目 | 关键对策 |
|---|---|---|
| 装完无动静 | ① | 追加包名进 `dsh.profile.bundles` 后重启 |
| 终端能用但插件报未登录 | ②④ | 子进程只继承 `PATH`、keyring 不可靠；用插件隔离配置目录与 CLI 生成的原样文件 |
| `'per_page'` / `'state'` 不是命令 | ③ | `.cmd` 经 `cmd.exe` 会拆 `&`；改填 `.exe` 绝对路径（`execFile` 直传 argv） |
| 历史事件没被捞起 | ⑤ | 轮询 `since` 吞旧事件；制造启动后的新事件验 `trigger/decision/ticket` |
| 工单建了但执行器报无法执行 | ⑥⑩ | 查工作目录/准备命令；若 `agentPreset` 名字对但缺工具，属 `0.2.1` 门槛（升 `0.2.2+`，临时切 `standard`） |
| 工作区列表被英文 ID 污染 | ⑦ | 存储层保 ASCII，启动前改显示层 `title`/`label` |
| 升级报 `Expected a real directory` | ⑧ | 默认 home 不许是 junction/symlink（`dir /AL` 查）；`rmdir` 只删链接不删数据，主数据可留他盘 |
| 升级后双版并存写坏库 | ⑨ | 先停旧版 `DSH Desktop` 再启新版，显式统一 `DSH_HOME` / `DSH_DESKTOP_NEXT_HOME` |

## 排查流程与验收

1. 跑 `scripts/diagnose-superagent.ps1`，遇 FAIL 即停。
2. 按上表进 [references/已验证陷阱.md](references/已验证陷阱.md) 对应条目修复（含中文 `.ps1` 须 UTF-8 with BOM 保存）。
3. 重启复跑至全 PASS；制造新事件确认 `trigger`/`decision`/`ticket` 齐涨且 `outbox` 无「无法开始执行」。
4. 日志与状态：`<DSH_HOME>/profiles/<profile>/package.json`、`state/<profile>-<pkg>/instance-status.json`、`*.sqlite`、`%APPDATA%\<DesktopApp>\logs\dsh-<date>.log`（重点看 `host.stderr`）。
