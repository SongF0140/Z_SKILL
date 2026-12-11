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

## 安装

```powershell
python D:\Z_SKILL\install.py --check          # 看各处是否一致 / 有没有漂移
python D:\Z_SKILL\install.py --scope dsh      # 装到 DSH（D:\DSH\data\skills）
python D:\Z_SKILL\install.py --scope all      # DSH + Claude Code 都装
```

装出去的是**逐字节拷贝**，不是链接。所以：

> **改 skill 只改 `D:\Z_SKILL` 里的源，改完重跑一次 `install.py`。**
> 不要在 `~/.claude/skills/` 或 `D:\DSH\data\skills/` 里直接改——
> 下次安装会被覆盖，而且 `--check` 会先报出漂移。

## 两条硬规矩

**1. 改了 skill 内容，必须往 `evolution-log.md` 追加一行。**

这不是"建议"。git 的 pre-commit 钩子会直接拦下不写日志的提交：

```
| 2026-12-11 | owner-engineering-playbook | 修 WORKSPACE_ROOT 随搬家失效 | scripts/骨架/install_skill.py |
```

只写**已验证**的经验。没跑过、没复现过的结论不要写进来——日志的价值在于可信，不在于多。

**2. 只在这里改，别在安装副本上改。** 理由同上。

## 为什么不放在项目仓库里

原来它在 `D:\软件工程及素养\class\workplace\z_SKILL`，被父仓库 `.gitignore` 忽略（第 83 行 `/z_SKILL/`），
等于**没有版本历史**，改坏了没法回退，也看不出什么时候改了什么。

2026-12-11 起独立到 `D:\Z_SKILL` 自己管一个 git 仓库，和具体项目解耦：
换项目、毕业、换电脑都只需要带走这一个目录。
