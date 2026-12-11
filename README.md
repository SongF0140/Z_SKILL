# z_SKILL

我自己的 skill 库。**这里是唯一的源**，各 Agent 目录里的副本都是从这儿装出去的。

```
z_SKILL/
├── documents/     lab-report-docx              实验报告 Markdown → 课程模板 docx
├── engineering/   owner-engineering-playbook   工程判断、项目启动、PR 流程、通用踩坑
│                  agents-md-guard              软约束 → 可执行校验 + 提交门禁
│                  dsh-plugin-runtime-diagnosis DSH 插件"装了不生效"的分层排查
├── knowledge/     knowledge-map                陌生领域 → 知识地图 + 笔记树
├── install.py                                  一次装全部
├── evolution-log.md                            进化日志（每次改了什么、为什么）
└── .githooks/pre-commit                        提交门禁：改 skill 必须写日志
```

## 换一台机器 / 交给别的 Agent

**丢给 Agent 装的话，让它读 [INSTALL.md](INSTALL.md)**（`AGENTS.md` 也会把它引过去）。

人自己装：

```bash
git clone https://github.com/SongF0140/Z_SKILL.git
cd Z_SKILL
python install.py --init        # 必须第一步：启用提交门禁
python install.py               # 默认 --scope auto，自动探测本机有哪些 harness
python install.py --check       # 全部 ✓ 一致 才算装好
```

**`--init` 不能省。** `core.hooksPath` 是仓库本地的 git 配置，**不会跟着 clone 过来**。
跳过它，提交门禁就是静默失效的——你会以为有保护，其实没有。

需要 Python 3.10 或更高。

## 安装到哪个目录

| 参数 | 装到哪 |
|---|---|
| `--scope dsh` | `$DSH_HOME/skills`（没设环境变量时探测 `D:\DSH\data`、`~/.dsh`、`~/.deepseek-harness`） |
| `--scope claude` | `~/.claude/skills` |
| `--scope trae` | `~/.trae-cn/skills` |
| `--scope codex` | `~/.codex/skills` |
| `--scope all` | dsh + claude |
| `--dest <目录>` | 任意目录，给上面没列到的 Agent 用 |

装出去的是**逐字节拷贝**，不是链接。所以：

> **改 skill 只改这个仓库里的源，改完重跑 `install.py`。**
> 不要在 `~/.claude/skills/` 或 `~/.../skills/` 里直接改——下次安装会被覆盖，
> 而且 `--check` 会先报出漂移。

`--check` 对每个 skill 给四种结论：`一致` / `已漂移` / `未安装` / `缺 SKILL.md`。

## 两条硬规矩

**1. 改了 skill 内容，必须往 `evolution-log.md` 追加一行。**

不是"建议"。`git commit` 时 pre-commit 钩子会直接拦：

```
| 2026-12-11 | owner-engineering-playbook | 修 WORKSPACE_ROOT 随搬家失效 | scripts/骨架/install_skill.py |
```

只写**已验证**的经验。没跑过、没复现过的结论不要写进来——日志的价值在可信，不在多。

**2. 只在这里改，别在安装副本上改。**

## 历史

原来它在 `D:\软件工程及素养\class\workplace\z_SKILL`，被父仓库 `.gitignore` 忽略，等于没有版本历史。
2026-12-11 起独立成这个仓库，和具体项目解耦：换项目、毕业、换电脑只需要带走这一个目录。
