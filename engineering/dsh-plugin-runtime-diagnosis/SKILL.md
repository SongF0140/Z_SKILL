---
name: dsh-plugin-runtime-diagnosis
description: DSH 第三方插件「装了但不生效 / 读不到外部 CLI 账号 / 轮询持续报错」时的分层排查法。当插件已安装却无入口、插件调用 gh/git/npm 报鉴权失败、或状态正常但工单/任务不执行时使用。
agent_created: true
---

# DSH 插件运行时排查

插件的问题大多不在插件本身，而在**它跑在哪个环境里**。先定位在哪一层坏，再谈修。

## 何时使用

- 插件装完、重启后侧栏/面板不出现。
- 插件在管理页报「读不到账号」「认证失败」「未登录」，但你在终端跑同一个 CLI 是好的。
- 状态显示正常，但任务/工单不执行，或执行即失败。
- 插件轮询报出 `xxx 不是内部或外部命令` 这类**命令行层面**的错误。

不适用：

- 插件市场里压根搜不到、或版本号不存在（那是分发问题）。
- 报错文本已经明确指出配置项缺失（直接改配置，不用排查）。

## 硬规则

1. **不跳层**：先证明包装上了，再证明被加载了，再看子进程。跨层猜是最常见的浪费。
2. **要证据**：每层只能用文件、状态文件、数据库、日志说话，不能用「应该」「可能」下结论。
3. **先修问题，再硬化**：第一个坑修好；同类坑第二次出现才写成脚本/门禁（见 `agents-md-guard` 的思路）。
4. **不碰凭据原文**：只验证「能否读到身份」，不打印 token、不落明文到对话里。

## 三层模型

| 层 | 问的问题 | 证据在哪 | 失败症状 |
|---|---|---|---|
| **1 落盘** | 包真的在 profile 里吗 | `<profile>/node_modules/<pkg>`、`package.json` 的 `dependencies` | 管理页装不上、报错 |
| **2 加载** | 它被注册进加载列表了吗 | `<profile>/package.json` 的 `dsh.profile.bundles` | **装上了但完全没动静**（最隐蔽） |
| **3 运行时** | 它起来了吗、子进程环境对吗 | `<DSH_HOME>/state/<profile>-<pkg>/`、`instance-status.json`、插件自己的 sqlite、DSH 日志 | 面板有但报错、执行失败 |

> **判据**：`state` 目录出现 = host 插件已加载；若此时 UI 仍无入口，问题在 client 注入而非加载。

## 六个已验证陷阱

### ① 装了但没注册进 bundles

`dsh plugin add` 只装依赖，**不负责把名字写进 `dsh.profile.bundles`**。不在列表里 = 加载器根本不会看它。

- 对策：手动在 `package.json` 的 `dsh.profile.bundles` 末尾追加包名，重启。
- 判据：`state` 目录是否出现；DSH 日志里有没有该插件的初始化输出。

### ② 子进程只继承 PATH，其余环境变量全被丢弃

典型实现在构造子进程 env 时写：

```js
env: { [pathVar]: path, ...declaredVariables }
```

这意味着 `APPDATA` / `USERPROFILE` / 你自己 export 的变量**全部不可达**。于是 gh 找不到 `%APPDATA%\GitHub CLI\hosts.yml`，报「未登录」。

- 对策：找插件自己的隔离配置目录（通常 `<state>/<name>/<tool>-config`），把凭据放进去；或看它是否有 `GH_CONFIG_DIR` 一类变量注入。
- 反例：设用户级环境变量、写 `$DSH_HOME/.env`、塞 keyring —— **全部无效**，因为都在被丢弃的那一堆里。

### ③ `.cmd` 包装脚本会二次解析参数

Windows 上 `.cmd` 必须经 `cmd.exe`，参数里的 `&` 被当命令分隔符。URL 查询串（`?per_page=100&since=...`）会被拆成两条命令。

- 症状：`'per_page' 不是内部或外部命令` / `'state' is not recognized`。
- 对策：**填 `.exe` 绝对路径**。Node 的 `execFile(exe, args)` 直接传 argv，不经 shell。
- 自检：`cmd /c ""wrapper.cmd" api "x?per_page=1&state=all""` 若返回数据同时报第二条命令错，就是这个坑。

### ④ keyring 在非交互子进程里不可靠

Windows 凭据管理器（以及 macOS Keychain）在无交互会话/受限令牌的进程里可能读不到，而多数 CLI **不会回落到配置文件**。

- 对策：优先用「插件自己的隔离目录 + 文件凭据」；不要在宿主进程里指望 keyring。
- 注意：`gh --insecure-storage` 写出的文件，如果 `hosts.yml` 里多了 `git_protocol` 之类的字段解析失败，gh 同样判未登录——**用 CLI 自己生成的那份原样搬**，不要手搓格式。

### ⑤ 事件轮询的 `since` 会吞掉历史

插件常按「上次轮询时间」拉增量。你在插件启动**之前**创建的事件永远不会被发现。

- 对策：触发验证要**制造启动之后的新事件**（新评论/新 issue），不要指望老数据被补捞。
- 判据：sqlite 里 `trigger` / `decision` / `ticket` 的计数；三者齐涨才算通。

### ⑥ 工单建了但执行失败：执行器缺工作目录/准备命令

事件→决策→工单全通，但执行器没有 shell、文件写入器或工作目录。

- 症状：插件在原始 thread 里回一条「无法开始执行」的说明。
- 对策：管理页 → 设置 → 执行 → 填**工作目录**与**准备命令**；确认执行器所在环境有 shell 与目标 CLI。
- 判据：`outbox` 表的 `kind:"reply"` 文本会写明缺什么。

### ⑦ 目录名不可读：改显示层，不要改存储层

插件自己决定任务目录命名（常见是英文 kebab-case + id 前缀，如 `list-repo-root-b02a4634b838`），还会把它登记成宿主的工作区/项目，列表被污染。

- **不要**把目录名改成中文。中文路径会污染 git 分支名、shell 引用、跨平台兼容，也常被 schema 拦下。
- **正确做法是分层**：存储层保持 ASCII，**显示层做映射**。多数宿主的工作区/项目条目都有独立的 `title`/`label` 字段，改它即可。
- 映射表放一个固定 JSON（如 `<home>/workspace-titles.json`），路径 → 中文显示名；启动前写进宿主的 `workspace.json`。
- **必须在宿主启动前应用**：宿主运行期用内存状态，退出时会覆盖回文件。所以这一步属于启动自愈脚本，不属于运行时。
- 想减少条目数量，再用插件自己的「执行根目录」设置把父目录固定下来。
- 失效条目（目录已删）一并清理，判据是 `path` 是否存在。

### ⑧ 桌面端升级后启动即崩：默认 home 是 junction

现象：升级后弹 `A JavaScript error occurred in the main process` → `Expected a real directory: C:\Users\<user>\.dsh`。

- 根因：新版启动时对默认 home 做安全体检，**逐级向上检查每一层，junction 与符号链接一律判违规**：
  ```js
  if (info && (!info.isDirectory() || info.isSymbolicLink()))
      throw new Error(`Expected a real directory: ${path}`);
  ```
- 判定：`cmd /c dir /AL "%USERPROFILE%"` 看到 `<JUNCTION>`；或 `(Get-Item $p -Force).Attributes` 含 `ReparsePoint`。
- 修复：把 junction 换成真实目录。`rmdir` 删链接**不会删目标内容**，再 `mkdir` 建真实目录，最后把数据搬回来（`robocopy /E`）。
- 关键认知：**默认 home 只做体检，数据不必放在那里**。数据目录优先级是
  `应用内选择 > DSH_DESKTOP_NEXT_HOME > ~/.dsh`，所以主数据可以继续放 `D:\...`，C 盘只留一个空真实目录即可。

### ⑨ 新旧桌面端同时运行会破坏数据

升级后旧版进程未必退出（`DSH Desktop` 与 `DSH NEXT` 可并存），两者若指向同一 `DSH_HOME`，会同时写 sqlite / sessions / lock。

- 判据：窗口标题与进程名不一致（`DeepSeek Harness Desktop` vs `DSH NEXT`）；`Get-Process -Name "DSH NEXT","DSH Desktop"`。
- 纪律：**先确认旧版进程全退，再启动新版**。启动脚本里显式设 `DSH_HOME` 与 `DSH_DESKTOP_NEXT_HOME` 指向同一目录，避免新版退回默认 home。

### ⑩ 插件自定义 agent preset 有版本门槛（0.2.1 vs 0.2.2）

症状：Worker/执行器会话**能创建、preset 名字也对**（会话 projection 里 `agentPreset` 就是插件声明值），但会话里没有它声明的工具（没有 shell、没文件读写），任务只能回一句「无法执行」。

- 判定顺序：先读会话 projection 的 `agentPreset` 确认名字应用了；再看该会话自报的工具清单。**名字对但工具缺 = preset 的 plugins 树没加载**，不是配置问题。
- 已知分界：`0.2.1-rc.x` 上不生效；`0.2.2-rc.x` 起正常（实测 Worker 用原生 preset 交付了 PR）。
- 临时绕过：把插件里 `WORKER_PRESET` / `ROUTER_PRESET` 常量改成内置 `standard`（它有 shell/fs），但隔离性变差，**只作短期手段**。
- 正解是升级 DSH 到匹配的上游版本；升级后把绕过撤掉并重新验证一次工具清单。

## 排查流程

## 排查流程

1. 跑 `scripts/diagnose-superagent.ps1`，从第一层往下读，**遇到 FAIL 就停**。
2. 判定层次后按对应陷阱修。
3. 修完重启，重跑诊断，直到全部 PASS。
4. 制造一条新事件（见陷阱⑤）做端到端验证。
5. 通过后，把这次的新陷阱补进本文件——同类问题第二次出现才写脚本/门禁。

## 验收清单

- [ ] 包在 `node_modules` 且列于 `dependencies`
- [ ] 包名出现在 `dsh.profile.bundles`
- [ ] `<state>/<profile>-<name>/` 已创建，`instance-status.json` 的 `setup.configured` 为 `true`
- [ ] 对应 `health.<source>` 为 `ready`（不是 `starting`/`error`）
- [ ] 用**插件自己的凭据通道**能读到正确身份
- [ ] 制造新事件后 `trigger`/`decision`/`ticket` 三者齐涨
- [ ] `outbox` 无「无法开始执行」类说明

## 脚本

| 脚本 | 用途 |
|---|---|
| `scripts/diagnose-superagent.ps1` | 只读诊断，按三层输出 PASS/FAIL |
| `scripts/restore-superagent-gh.ps1` | 幂等自愈（启动前跑）：恢复 gh 隔离目录凭据 + 重打插件补丁 + 工作区显示名映射 + 身份自检 |

> 自愈脚本含中文，**必须以 UTF-8 with BOM 保存**，否则系统 PowerShell 5.1 会按 GBK 解析成语法错误。

## 速查：日志与状态位置

```
<DSH_HOME>/profiles/<profile>/package.json          # bundles 列表
<DSH_HOME>/state/<profile>-<pkg>/instance-status.json  # 运行态真话
<DSH_HOME>/state/<profile>-<pkg>/*.sqlite          # 事件/工单
<DSH_HOME>/profiles/<profile>/.plugin-manager/logs/ # 装包过程与失败退出码
%APPDATA%\<DesktopApp>\logs\dsh-<date>.log          # host 与 renderer 日志
```

> 日志里的 `host.stderr` 行最能定位加载问题；`renderer` 行只反映前端。
