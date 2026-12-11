# 安装说明（写给 Agent 看的）

用户把一个 skill 库丢给你，说"帮我装一下"。照这份做，不要自己发明步骤。

## 这是什么

5 个 skill，装在 `documents/`、`engineering/`、`knowledge/` 三个分类目录下，每个目录一个 `SKILL.md`。
装的意思是：把每个 skill 目录**原样复制**到当前 harness 的 skills 目录，让它能被自动加载。

## 三步，按顺序

```bash
# 1) 启用提交门禁（克隆不会带这个设置，跳过 = 门禁静默失效）
python install.py --init

# 2) 装。默认 --scope auto，会自动探测本机有哪些 harness 并全部装上
python install.py

# 3) 核对：每个 skill 应该显示「✓ 一致」
python install.py --check
```

`--check` 退出码是 0 才叫装好；非 0 说明有没装上的或漂移的，把输出贴给用户。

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

## 装完怎么验证

1. `python install.py --check` 全部 `✓ 一致`
2. 让用户**新开一个会话**（skill 列表通常在会话启动时读取），确认五个技能名出现在列表里：
   `owner-engineering-playbook`、`agents-md-guard`、`dsh-plugin-runtime-diagnosis`、
   `lab-report-docx`、`knowledge-map`
3. 如果是 DSH，热加载通常会立刻生效，不用重启；不确定就让用户新开会话确认。

## 出问题时对照

| 现象 | 原因 | 处理 |
|---|---|---|
| `找不到 DSH 数据目录` | 没有 `DSH_HOME`，也没探测到 | 让用户给路径，或改用 `--dest` |
| `未覆盖`（已漂移） | 安装目录里那份被手工改过 | 确认后加 `--force`；并提醒用户"以后只改仓库里的源" |
| `拆掉旧链接 ...` | 原来是 junction/符号链接 | 正常，脚本只拆链接不删目标，继续即可 |
| 装了但技能列表里没有 | 装到了别的 harness，或没新开会话 | 先用 `--check` 看装到了哪个路径，再确认用户用的是哪个客户端 |
| commit 被 pre-commit 拦下 | 改了 skill 内容但没写 `evolution-log.md` | 正常行为，见下 |

## 不要做这些

- **不要手工 `cp` / `robocopy` 复制 skill 目录**。用 `install.py`，它会做哈希比对，手工复制无法检测漂移。
- **不要改安装目录里的那份**（`~/.claude/skills/...` 等）。那是副本，下次安装会被覆盖。
  要改就改这个仓库里的源，然后重跑 `install.py`。
- **不要删 `evolution-log.md`**，也不要为了绕过钩子用 `--no-verify` 提交（除非用户明确要求）。
- **不要改 `.githooks/pre-commit`** 来放行自己。

## 给用户的一句话

装完告诉用户：改了 skill 之后要在**这个仓库**里改，然后重跑 `python install.py`；
直接改安装目录的副本会在下次安装时被覆盖。
