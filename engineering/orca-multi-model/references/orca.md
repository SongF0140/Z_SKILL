<!-- review: 2026-12-18 -->
# 在本机派工与回收

以下命令依据本机 Orca 1.4.312 的 `skills get orca-cli`、`skills get orchestration`、`skills get computer-use`、`agent models --help`、`agent launch --help` 和 `orchestration worker-start --help`。实际运行以会话内同一可执行文件返回的指南、帮助和模型目录为准。版本变化时复核。此流程面向本机项目。

## 确认入口

`ORCA` 是占位符。优先用 `ORCA_CLI_COMMAND` 指向的程序（PowerShell 中可用 `& $env:ORCA_CLI_COMMAND`）。未设置时，开发环境存在 `ORCA_DEV_REPO_ROOT` 用 `orca-dev`，其余 Linux 用 `orca-ide`，Windows 或 macOS 用 `orca`。确定后不要静默改用另一套程序。

```text
ORCA skills get orca-cli
ORCA skills get orchestration
ORCA worktree current --environment local --json
```

比对返回的工作区路径、执行主机与目标项目。路径不对时在正确的 Orca 工作区重新定位，不要在技能源库、用户主目录或新建空工作树里代跑。若用户要切到 Fable 继续对话，优先复用指定会话。获准新开时才运行下面的命令，用实际需求替换示例中的方括号内容。

```text
ORCA agent launch --environment local --worktree current --agent claude --model claude-fable-5-2 --prompt "用 orca-multi-model 和我讨论[本轮需求]，先按 Fable 产品设计开场询问是否采访，等我回答，不派工。" --json
```

核对实际启动方式、句柄和提示送达结果，向用户说明从哪个会话继续。Fable 作为对话协调者，其余角色按需派工。独立提案和复核各开新会话，双实现者都参与时由全新的 Fable 会话只读复核。

## 从任务书到派工

1. 用 [team.py](../scripts/team.py) 的 `doctor` 核对本机运行时、已安装 agent、本轮所需模型 ID 与桌面能力声明。目录里 DSH 的 ID 可能是 JSON 数组字符串，脚本将二元组解析为 `provider/model` 并比较双方。标签相同不能证明提供方一致。若某角色不可用，明确哪些任务受阻，仍可继续独立的需求讨论。
2. `brief` 只写当前角色的一份任务书，验收与复核者仅收到用户需求、AC、构建入口与操作约束。派工前检查成品和定稿，去掉无关私人数据和凭据。若要指定本机位置，按当前指南在任务书末尾加实际的 Placement 原因。不要把完整聊天记录传给 worker。
3. 用脚本打印的 `worker-start` 命令启动一个角色。当前工作区只允许一位实现者写入，同时更新同一文件前先解决归属。普通目录和没有首次提交的项目均走已有 Orca 工作区的 `current` 路线，无需为技能创建提交。
4. DSH 的 `--model` 要求 Chat。派工前核对 Orca 里 DSH 新标签的模式。此版本 `worker-start` 跟随用户设置，不接受 `--surface`。不代改设置。启动后按回执及实际会话设置核对模型，未知就写未核实，不把模型目录命中当成运行证明。
5. 如果需要并行且确有可用 Git 基线，先读 `ORCA skills get orchestration --reference references/placement-and-remote.md` 和 `references/parallel-start.md`。按指南将两个实现任务分别放到 `--worktree new-child --name <独立名称>`，确认所需代码、数据和依赖可见。按授权整合并核对新增文件、未提交差异与构建结果。评估仍指向已整合的工作区。

## 等待与返修

记录 Run、Task、Dispatch、工作区和回执的下一步。遵循 `next`，没有待办时结束本轮等待 Orca 唤醒。不要轮询邮箱、向终端模拟输入，或因超时重复派工。按需用实际 ID 替换下方占位符。

```text
ORCA orchestration worker-show --environment local --dispatch <dispatch_id> --json
ORCA orchestration worker-read --environment local --dispatch <dispatch_id> --json
ORCA orchestration reply --environment local --id <message_id> --body "已确认的决定" --json
ORCA orchestration send --environment local --to dispatch:<dispatch_id> --subject "修复 AC-2" --body-file <修复任务文件> --json
```

- 问题能由定稿回答时直接回，涉及变更先交用户决定。失败或结果未知时保留原任务文件与请求 ID，按 CLI 指引和 `ORCA skills get orchestration --reference references/recovery-and-cleanup.md` 恢复。
- 收到 `worker_done` 后读实际结果。任务完成可能只是完成了评估，逐项检查 AC 才能判断产品是否通过。返修文件写原编号、版本、复现、期望、实测、证据及写入范围。定稿变化时先更新规格和 AC，再生成新轮次的任务书。
- 向已完成的 dispatch 发跟进消息可能启动新任务，记录新回执。复测要指定新的构建标识，保留旧报告。若换了工作区，先核对原执行者是否能访问正确版本。未核实工作区时不要复用旧任务。
