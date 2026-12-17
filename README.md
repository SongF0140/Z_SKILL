# z_SKILL

## 学习与能力目录

在新会话说「带我学一个新领域」或「继续上次的 RAG」。[good-learning](workflows/learning/good-learning/SKILL.md) 先做单题校准，在探索、系统、项目、应试、研究和答疑中选路径。知识地图先读取原图，再在独立轨迹上增量学习。安装组合、连接器检查和恢复方法见[能力目录](registry/README.md)。学习进度另见[评测室](evals/README.md)。

## 一句话开始工程需求

讲清你想改变的结果即可。AI 根据现有项目补齐[功能交付单](engineering/owner-engineering-playbook/assets/功能交付模板.md)，把实现步骤与验收编号对应起来。[续学示例](engineering/owner-engineering-playbook/assets/功能交付示例.md)展示从原话到可复测标准的全过程。单模型和 Orca 共用一份，审查时另记证据。

学习入口已整合李继刚的伴读、概念拆解、体验教学、机制研究、关系图。[五个方法与许可](workflows/learning/good-learning/README.md)随技能离线提供，个人学习记录存入自己的笔记库。

## 专业领域层与三种合作模式

在软件工程之外，[专业领域层](domains/README.md)按领域沉淀可复用工作流线，现已启用 **3D 建模与动画**（[good-modeling](domains/3d-art/good-modeling/SKILL.md)）和 **机械与 CAD**（[mechanical-design](domains/mechanical-engineering/mechanical-design/SKILL.md)），并预留嵌入式与硬件电路等方向。通过 `good-learning` 持续学习并跑通实践的新领域，经明确授权后也可逐步演进为独立领域线。

所有专业领域统一支持三种合作模式：**代做模式**（AI 执行、用户审结果）、**陪做模式**（AI 操作并解释决策，按需把术语同步进知识地图）、**教学模式**（AI 示范拆练习、用户动手、AI 纠错）。安装 3D 建模组合运行 `python -X utf8 install.py --profile 3d-art`，规划与检查作品门禁见 [pipeline.py](domains/3d-art/good-modeling/scripts/pipeline.py)。

## Windows 快速安装

准备 [Python 3.10+](https://www.python.org/downloads/) 和至少一个已启动过的客户端。用 [Git](https://git-scm.com/downloads) 克隆一次到长期保留的目录，双击 [setup.cmd](setup.cmd)。只体验也可解压 ZIP，但 ZIP 没有 Git 历史。重开客户端会话确认技能出现。

只装 Codex 用 `python install.py --setup --scope codex`。只核对用 `python install.py --setup --check`。已修改的副本不会自动覆盖；同名目录没有 `SKILL.md` 时，请先检查和备份。Git 克隆版额外初始化本仓库门禁，ZIP 版跳过。DSH 工作区协议另见 [安装说明](INSTALL.md)。

**一个 Git 源库，多个可写入口。** 共享的是技能文件；全局协议仍用独立标记块，保留各客户端的个人配置。

```
z_SKILL/
├── documents/     lab-report-docx              实验报告 Markdown → 课程模板 docx
├── engineering/   owner-engineering-playbook   工程判断、项目启动、PR 流程、通用踩坑
│                  agents-md-guard              软约束 → 可执行校验 + 提交门禁
│                  dsh-plugin-runtime-diagnosis DSH 插件"装了不生效"的分层排查
│                  orca-multi-model             Orca 四模型协作，按规格派工、独立验收和复测
├── knowledge/     knowledge-map                陌生领域 → 知识地图 + 笔记树
├── install.py                                  一次装全部
├── evolution-log.md                            进化日志（每次改了什么、为什么）
└── .githooks/pre-commit                        提交门禁：改 skill 必须写日志
```

## 任务分级与知识复核

[全局协议](protocol/开场协议.md)按风险区分只读查询、局部修复、功能开发和重大变更。前两类不重复等确认；后两类按板块验收。更新旧安装时用 `python install.py --protocol` 同步 Claude 和 Codex，再用 `python install.py --protocol --check` 核对。

每月从仓库根目录运行 `python -X utf8 tools/review_knowledge.py` 查看[知识复核清单](engineering/owner-engineering-playbook/references/知识复核.md)。未登记不等于过期，满 30 天提醒复核，不自动清理。

## Orca 四模型协作

在源库根目录运行 `python install.py --skill orca-multi-model`，再用 `python install.py --skill orca-multi-model --check` 核对链接。用 `python -X utf8 engineering/orca-multi-model/scripts/team.py doctor` 检查本轮所需模型和桌面能力。加 `--scope full` 检查全部四个模型。

在目标项目的 Orca 工作区打开 Fable 5.2 会话，说「用 orca-multi-model 和我讨论这个功能的产品与交互方案，定稿前不派工」。Fable 维护规格和验收清单，默认由 Codex 全栈交付、DeepSeek 独立验收。Gemini 可给第二方案或负责专项视觉。重大任务另做事前质疑与独立复核。详见[协作技能](engineering/orca-multi-model/SKILL.md)。

## 工作流评测室

用 `python -X utf8 evals/lab.py check` 运行五个离线参考场景。按[评测室指南](evals/README.md)固定 4 组 × 5 题 × 3 次试验计划，记录验收证据、人工时间、漏检和成本。脚本不会自动派工。用 `python -X utf8 engineering/orca-multi-model/scripts/team.py plan` 预览默认分工。岗位盲测另用 `python evals/roles.py list` 查看七类试题。

## 知识地图与工程判断

`knowledge-map` 和 `owner-engineering-playbook` 内置了从 [ljg-map](https://github.com/lijigang/ljg-skills/tree/md/skills/ljg-map) 借鉴的判别方法，不需要另装它。学习领域用 Excalidraw 导航；读文章时可直接说「把这篇文章画成关系图，标出条件、证据和待证推断」。排障时先找能区分两个解释的最小实验。

从仓库根目录运行下面的示例，用支持 Mermaid 的 Markdown 阅读器打开 `demo/关系图.md`。已有文件不会被覆盖。详见[判别与联结](knowledge/knowledge-map/references/判别与联结.md)。

```bash
python knowledge/knowledge-map/scripts/gen_knowledge_map.py knowledge/knowledge-map/references/关系示例.json demo
```

## 换一台机器 / 交给别的 Agent

**丢给 Agent 装的话，让它读 [INSTALL.md](INSTALL.md)**（`AGENTS.md` 也会把它引过去）。

人自己装：

```bash
git clone https://github.com/SongF0140/Z_SKILL.git
cd Z_SKILL
python install.py --init        # 必须第一步：启用提交门禁
python install.py --setup       # 自动探测并同步技能和适用的协议
python install.py --setup --check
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
| `--scope all` | dsh + claude + trae + codex，需要能定位 DSH |
| `--dest <目录>` | 任意目录，给上面没列到的 Agent 用 |

默认逐技能建 Windows 目录联接（Junction）或 Unix 目录符号链接，不替换整个 `skills`。自动模式也检查已有本库技能的 `~/.agents/skills`。`--check` 验证链接目标，不代表客户端已加载或获得写权限。

1. 在任一有权限的客户端修改链接内文件，其他入口共享更改。不要同时编辑同一文件；删除链接内文件也会删除源文件。指令缓存可能需要重开会话。
2. 在原仓库运行 `git status --short` 和 `git diff`，追加演进日志、运行测试。只有明确授权才选择相关文件暂存并提交，不自动提交或推送。
3. 工作区干净时在原仓库 `git pull --ff-only` 更新。新增技能重跑安装；搬家前先切回复制模式，移动后重新连接。

迁移前关闭正在写入的客户端。内容一致的旧副本自动转链接。不同版本先比对，确认后运行 `python install.py --backup-existing`，旧版保留在 `skills` 同级的 `.z-skill-backup-*`，不会自动合并。未知目录和其他链接需人工处理。用 `python install.py --scope codex --copy` 可单独切回独立副本，再加 `--check` 验证。

## 配套软件

安装器只连接技能，不替代登录或授权。运行 `python -X utf8 tools/check_connectors.py` 查看本机线索；加 `--vault "笔记库路径"` 核对插件登记。

| 场景 | 安装与连接 | 实际验收 |
|---|---|---|
| 知识地图 | [Obsidian](https://obsidian.md/download) 打开笔记库，社区插件中安装并启用 [Excalidraw](https://github.com/zsviczian/obsidian-excalidraw-plugin)，告诉客户端库路径 | 打开全景图并点击笔记链接 |
| 实验报告 | [Word](https://www.microsoft.com/microsoft-365/word) 或 [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/)，按 [报告技能](documents/lab-report-docx/SKILL.md) 配置依赖 | 打开 DOCX 核对分页 |
| GitHub | [GitHub CLI](https://cli.github.com/)，需要时自行 `gh auth login` | 本地查看 `gh auth status`，不分享凭据 |
| Windows 桌面 | 在 [Codex](https://openai.com/codex/) 中查找 Computer Use，按客户端提示授权。缓存存在不代表已启用 | 先只读查看一个测试窗口 |
| 3D 建模与动画 | 按[技术美术技能](domains/3d-art/technical-art/SKILL.md)选配 [Blender MCP](https://github.com/ahujasid/mcp-for-blender) 与 [Sculta](https://github.com/devutilities/sculta-3d)，运行 `python -X utf8 install.py --doctor` 查看本机线索 | 生成粗模多视角预览并核对输出文件 |

## 两条硬规矩

**1. 改了 skill 内容，必须往 `evolution-log.md` 追加一行。**

不是"建议"。`git commit` 时 pre-commit 钩子会直接拦：

```
| 2026-12-11 | owner-engineering-playbook | 修 WORKSPACE_ROOT 随搬家失效 | scripts/骨架/install_skill.py |
```

只写**已验证**的经验。没跑过、没复现过的结论不要写进来——日志的价值在可信，不在多。

`documents/`、`engineering/`、`knowledge/` 下按技能目录检查，新增、修改、删除和移动都算。每个受影响的技能追加一条四列记录，跨技能的共同变更可用 `全部`。日期必须有效，字段不能留空或包含额外的竖线。不要改写旧行。只改安装器、根文档或 CI 不需要日志。

本地运行 `python -X utf8 tools/check_evolution.py` 只检查暂存区。GitHub Actions 的 `Quality` 在 push 和 PR 上检查变更范围，并在 Windows 和 Linux 跑 `python -X utf8 -m unittest discover -s tests -v` 及 Ruff。新分支首次推送默认检查末次提交，PR 检查相对目标分支的整体差异。要阻止失败的 PR 合并，需由仓库维护者在分支规则中要求对应检查成功。

**2. 只维护共享源文件，Git 操作回原仓库。**

## 历史

原来它在 `D:\软件工程及素养\class\workplace\z_SKILL`，被父仓库 `.gitignore` 忽略，等于没有版本历史。
2026-12-11 起独立成这个仓库，和具体项目解耦：换项目、毕业、换电脑只需要带走这一个目录。
