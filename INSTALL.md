# 安装说明（写给 Agent 看的）

按用户指定的技能、客户端和安装方式操作。只查状态用 `--check`，无需初始化或安装。

## 这是什么

技能按[能力目录](registry/README.md)分类。旧路径保持兼容，新技能使用分层目录，每个技能目录一个 `SKILL.md`。查看 `python -X utf8 install.py --list`，首次安装先初始化门禁。仅装学习组合用 `python -X utf8 install.py --profile student`，再加 `--check` 核对。组合包含依赖，单个 --skill 仍保持精确筛选。
默认逐技能链接到原仓库。各客户端在权限范围内共享写入。提交更新请用 Git 克隆版。

## 选择安装范围

仅安装技能时，先检查目标目录。Git 克隆首次使用 `python install.py --init` 配置本仓库的提交钩子，ZIP 跳过。以下以获准安装到 Codex 为例。

```bash
python -X utf8 install.py --scope codex
python -X utf8 install.py --scope codex --check
```

- 只有同时获准安装技能、设置本仓库钩子和同步对应客户端的全局协议时，才使用 `--setup`。`setup.cmd` 使用自动范围。单独安装技能不改全局协议。
- `python -X utf8 install.py --protocol --check` 只读检查两处协议。`--protocol` 写入 Claude 和 Codex，`--workspace <目录>` 额外写该目录的 `AGENTS.md`。单独运行 `--protocol` 时，`--scope` 不限制目标。先确认授权覆盖所有目标，保留备份，核对后再写。
- 协议正文在 [protocol/开场协议.md](protocol/开场协议.md)。Fable 新产品讨论的[原话](workflows/collaboration/orca-multi-model/references/fable.md)随 `orca-multi-model` 分发。仅装协议时可直接按源库路径读取，不自动启用协作。
- 检查返回非零时根据输出区分缺失、漂移与异常，不强制覆盖。安装完成后从新会话验证实际加载。

## 先确认 python

需要 **Python 3.10+**。优先用现成的：

```bash
python --version || python3 --version || py -3 --version
```

都找不到时，看目标 harness 有没有自带运行时（例如 DSH 的
`<DSH_HOME>/dsh-runtimes/*/dependencies/python/python.exe`）。**不要自己去装 Python**，
先问用户。

## 装到哪（一般不用手工指定）

`--scope auto` 会探测，规则是：

| 探测到 | scope | 装到 |
|---|---|---|
| `DSH_HOME` 有值，或 `D:\DSH\data`、`~/.dsh` 存在 | `dsh` | `$DSH_HOME/skills` |
| `~/.claude` 存在 | `claude` | `~/.claude/skills` |
| `~/.codex` 存在 | `codex` | `~/.codex/skills` |
| `~/.trae-cn` 存在 | `trae` | `~/.trae-cn/skills` |

探测不到任何目录时，脚本会报错退出并提示用 `--dest <目录>`——这时问用户装哪儿，别猜。

只想装某一个：`--scope dsh` / `--scope claude` / `--scope codex` / `--scope trae`。

只装一个技能时，核对 `--init` 后按完整目录名筛选。例如在仓库根目录执行

```bash
python install.py --scope codex --skill orca-multi-model
python install.py --scope codex --skill orca-multi-model --check
```

`--skill` 可配合 `--scope`、`--dest` 或 `--copy`。名称区分大小写，找不到时终止。不与 `--init`、`--setup`、`--protocol` 合用。省略时仍处理全部技能。

## 装完怎么验证

1. `python install.py --check` 全部已链接，显式复制模式用 `--copy --check`。
2. 在新会话里核对技能列表。仅安装一个技能时，检查命令加上同一 `--skill` 参数，并核对该技能名。
3. 如果是 DSH，热加载通常会立刻生效，不用重启；不确定就让用户新开会话确认。

## 出问题时对照

| 现象 | 原因 | 处理 |
|---|---|---|
| `找不到 DSH 数据目录` | 没有 `DSH_HOME`，也没探测到 | 让用户给路径，或改用 `--dest` |
| 已漂移 | 两处内容不同 | 先比较，确认后用 `--backup-existing` 保留旧版并建立链接 |
| 同名目录缺 SKILL.md | 可能是用户文件 | 即使 `--force` 也会拒绝覆盖，先人工确认并备份 |
| 装了但技能列表里没有 | 装到了别的 harness，或没新开会话 | 先用 `--check` 看装到了哪个路径，再确认用户用的是哪个客户端 |
| commit 被 pre-commit 拦下 | 改了 skill 内容但没写 `evolution-log.md` | 正常行为，见下 |

## 不要做这些

- **不要手工 `cp` / `robocopy` 复制 skill 目录**。用 `install.py`，它会做哈希比对，手工复制无法检测漂移。
- 链接内修改直接写入源库，先检查是否有其他客户端在编辑。不要在独立副本上维护。
- **不要删 `evolution-log.md`**，也不要为了绕过钩子用 `--no-verify` 提交。
- **不要改 `.githooks/pre-commit`** 来放行自己。

## 给用户的一句话

告知用户源库绝对路径。修改后回源库写日志、验证和审查，只有明确授权才提交。
