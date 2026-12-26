# z_SKILL

**一个 Git 源库，多个可写客户端入口。**

`z_SKILL` 是一套面向多客户端 AI Agent（Claude Code、Codex、DSH、Trae 等）的个人技能库、跨项目协作协议与工作流评测体系。它把**软件工程判断、Orca 四模型独立验收、知识地图与系统学习、3D 建模 / 机械 CAD / 嵌入式硬件等专业领域工作流、可执行提交门禁与离线评测室**统一沉淀在一个零外部依赖（Python 3.10+ 标准库）的 Git 仓库中，通过目录联接（Windows Junction / Unix Symlink）同步到本机多个客户端，避免规则漂移与重复配置。

- **单一真相源**：所有技能只在本仓库维护；默认按技能建立联接，任一有权限客户端的修改直接反映到源库，并受 Git 历史与 `pre-commit` 门禁保护。
- **协议与技能解耦**：全局行为约定（[开场协议](protocol/开场协议.md)）通过 `install.py --protocol` 以标记块幂等注入 `CLAUDE.md` / `AGENTS.md`，保留各客户端原有个人配置；具体能力按 [能力目录](registry/catalog.json) 模块化装配。
- **证据优先、不凭印象**：工程验收要求可复核证据，模型与流程收益通过离线评测室量化对照，个人学习记录始终留在用户自己的 Obsidian 笔记库，不污染技能源库。

---

## 目录导航

- [整体架构总览](#整体架构总览)
- [快速开始与多客户端安装](#快速开始与多客户端安装)
- [核心工作流详解](#核心工作流详解)
  - [1. 全局协议、L0–L3 风险分级与一句话工程需求](#1-全局协议l0l3-风险分级与一句话工程需求)
  - [2. Orca 四模型协作与独立验收](#2-orca-四模型协作与独立验收)
  - [3. 学习系统与 Obsidian 知识地图](#3-学习系统与-obsidian-知识地图)
  - [4. 专业领域层、三种合作模式与 3D / CAD / 嵌入式工作流](#4-专业领域层三种合作模式与-3d--cad--嵌入式工作流)
- [完整技能与安装组合目录](#完整技能与安装组合目录)
- [工作流评测室与知识复核](#工作流评测室与知识复核)
- [配套软件与连接器探测](#配套软件与连接器探测)
- [仓库目录结构](#仓库目录结构)
- [维护铁律与 CI 质量门禁](#维护铁律与-ci-质量门禁)
- [仓库历史](#仓库历史)

---

## 整体架构总览

![z_SKILL 整体架构与单源多端共享](docs/assets/architecture.svg)

整个仓库分为四层协同运作：

1. **全局协作协议与治理层**：[protocol/开场协议.md](protocol/开场协议.md) 定义跨项目通用行为（单题采访、L0–L3 风险分级、证据口径、三种合作模式、提交纪律）；[.githooks/pre-commit](.githooks/pre-commit) 与 GitHub Actions [quality.yml](.github/workflows/quality.yml) 强制校验进化日志、双平台单元测试与 Ruff (`py310`)。
2. **统一能力目录层**：[registry/catalog.json](registry/catalog.json) 与 [tools/catalog.py](tools/catalog.py) 统一发现 17 个内置技能与 8 套安装组合（按 `requires` 依赖图自动展开；目录合计 18 项，含可选扩展 `demo-video`），同时兼容旧版一级分类路径（`documents/`、`engineering/`、`knowledge/`）与新版分层路径（`workflows/`、`domains/`、`applications/`、`connectors/`、`deliverables/`）。
3. **只读连接器与评测层**：`connectors/` 对 7 类外部依赖（3D、嵌入式、知识库、内容工具、桌面能力、运行时、开发工具）做只读线索探测；`evals/` 独立提供流程对照、岗位盲测与学习保持率三套离线计量工具。
4. **单源多端安装层**：[install.py](install.py) 自动探测本机已存在的客户端，逐技能创建目录联接，支持 `--profile`、`--skill`、`--protocol`、`--relink-from`、`--backup-existing` 与 `--copy` 等安全维护模式。

---

## 快速开始与多客户端安装

### 环境要求

- [Python 3.10+](https://www.python.org/downloads/)（安装器、门禁与评测脚本均只使用标准库，无需安装第三方包）
- [Git](https://git-scm.com/downloads)（推荐克隆到长期保留的目录；若只体验也可解压 ZIP，但 ZIP 不含 Git 历史并跳过仓库门禁）
- 至少一个已启动过的 AI 客户端（Claude Code / Codex / DSH / Trae 等）

### 方式一：Windows 一键安装

克隆仓库到长期目录后，直接双击根目录的 [setup.cmd](setup.cmd)（等价于依次初始化门禁、自动探测并同步技能与全局协议），完成后重开客户端会话确认技能出现。

### 方式二：命令行标准三步（推荐）

```bash
git clone https://github.com/SongF0140/Z_SKILL.git
cd Z_SKILL

# 1) 必须第一步：启用本仓库提交门禁（core.hooksPath 不会随 clone 带来）
python -X utf8 install.py --init

# 2) 自动探测本机客户端，同步全部技能联接与适用协议
python -X utf8 install.py --setup

# 3) 只读核对全部链接与协议块是否一致（退出码 0 才算装好）
python -X utf8 install.py --setup --check
```

> **重要**：`--init` 不能省。`core.hooksPath` 是仓库本地的 Git 配置，不会随 `git clone` 继承；跳过它会导致 `pre-commit` 门禁静默失效。

### 方式三：直接交给其他 Agent 安装

如果你把本仓库交给 Claude Code、Codex 或其他 Agent 说「帮我装一下」，请直接让它阅读 [INSTALL.md](INSTALL.md)（仓库根目录的 [AGENTS.md](AGENTS.md) 也会自动引导至该文件），禁止手工 `cp` / `robocopy` 复制目录。

### 常用安装参数速查

| 参数 / 命令 | 作用说明 |
|---|---|
| `--scope auto`（默认） | 自动探测本机存在的 `dsh` / `claude` / `trae` / `codex`（及已有本库技能的 `~/.agents/skills`） |
| `--scope dsh` | 安装到 `$DSH_HOME/skills`（未设环境变量时探测 `D:\DSH\data`、`~/.dsh`、`~/.deepseek-harness`） |
| `--scope claude` | 安装到 `~/.claude/skills` |
| `--scope codex` | 安装到 `~/.codex/skills` |
| `--scope trae` | 安装到 `~/.trae-cn/skills` |
| `--scope all` | 同时安装到 `dsh + claude + trae + codex`（需能定位 DSH） |
| `--dest <目录>` | 安装到任意自定义技能目录，供上述未列出的客户端使用 |
| `--profile <组合名>` | 按能力组合增量安装（自动包含依赖，不删除已有技能），如 `--profile student`、`--profile 3d-art` |
| `--skill <技能名>` | 精确安装单个技能（区分大小写，不递归装依赖），如 `--skill orca-multi-model` |
| `--protocol` | 将 [protocol/开场协议.md](protocol/开场协议.md) 以标记块幂等写入 `~/.claude/CLAUDE.md` 与 `~/.codex/AGENTS.md` |
| `--protocol --workspace <目录>` | 额外将协议块同步到指定工作区的 `AGENTS.md`（供 DSH 按工作区加载） |
| `--list` | 列出本仓库自动发现的所有技能、标签、实际路径与组合清单 |
| `--doctor [--vault <路径>]` | 只读探测本机外部软件与插件线索（不代表已完成登录授权或连通测试） |
| `--check` | 配合 `--setup` / `--protocol` / `--profile` / `--skill` 做只读一致性核对 |
| `--backup-existing` | 已有副本与源库内容不同时，将旧版移至同级 `.z-skill-backup-*` 后再建立联接（不自动合并） |
| `--relink-from <原目录>` | 仅在现有链接实际指向该原目录时替换为本仓库链接，原文件不动并保留旧入口备份 |
| `--copy` | 为指定客户端切回独立副本模式（如 `python install.py --scope codex --copy`），不共享回写 |

### 单源多端使用与迁移守则

1. **共享写入与并发防撞**：在任一有权限的客户端修改链接内的技能文件，其他客户端立即共享变更；不要同时并发编辑同一文件，删除链接内文件也会删除源文件。部分客户端有指令缓存，改后可重开会话刷新。
2. **版本控制回原仓库**：修改后回到源库根目录运行 `git status --short`、`git diff`，在 [evolution-log.md](evolution-log.md) 追加经验证的演进记录并运行测试；仅在明确授权后暂存提交，不自动 commit/push。
3. **日常更新与安全搬家**：工作区干净时在原仓库运行 `git pull --ff-only`，新增技能重跑 `install.py`；移动源库目录前先用 `--copy` 切回副本模式，搬家完成后重新建立联接。同名目录若缺少 `SKILL.md`，即使加 `--force` 也会拒绝覆盖以防误伤用户文件。

---

## 核心工作流详解

### 1. 全局协议、L0–L3 风险分级与一句话工程需求

[protocol/开场协议.md](protocol/开场协议.md) 是所有会话生效的底层行为准则，核心解决三个常见问题：**需求没对齐就瞎写、小改动过度流程化、大改动缺证据硬上**。

先按想得到的结果选择主流程。只看日志就分析现有证据，明确说“陪我做”就直接沿用陪做模式，明确要求上课才进入教学校准。完整例子见[交互验收样例](evals/interaction.md)。对话里的选择不会自动授予硬件写入、派工或发布权限。

- **一句话启动工程需求**：用户只需描述「想改变什么结果」。[owner-engineering-playbook](engineering/owner-engineering-playbook/SKILL.md) 自行查证项目现状，把口语想法补齐为统一的 [功能交付单](engineering/owner-engineering-playbook/assets/功能交付模板.md)（参考 [续学示例](engineering/owner-engineering-playbook/assets/功能交付示例.md)），把实现步骤与可复测验收编号（`AC-N`）一一绑定。单模型开发和 Orca 多模型协作共用同一份交付单。
- **按最高影响分级（而非按文件数）**：

| 级别 | 适用场景 | 流程与验收要求 |
|---|---|---|
| **L0 只读** | 查询、解释、代码审查 | 直接查证并基于证据回答，不改文件、不派工、不要求阶段确认 |
| **L1 局部** | 可逆且不改契约的修复、文案调整 | 一句话披露依据文档，修改并做针对性验证后直接交付 |
| **L2 功能** | 新功能、共享逻辑、兼容接口扩展 | 先定契约与验收标准，再实现与回归；Orca 默认 Codex 全栈 + DeepSeek 独立验收 |
| **L3 重大** | 新项目、架构变更、权限扩大、破坏性迁移 | 先给 3 个差异化方向与代价；定稿前独立提案与质疑；高风险操作须明确授权；初验外另派独立 Reviewer 双重放行 |

更新旧安装上的全局协议：

```bash
python -X utf8 install.py --protocol
python -X utf8 install.py --protocol --check
```

---

### 2. Orca 四模型协作与独立验收

![L0–L3 风险分级与 Orca 四模型协作流](docs/assets/workflow-collaboration.svg)

[orca-multi-model](engineering/orca-multi-model/SKILL.md) 将产品对齐、方案质疑、代码实现与独立验收彻底拆开，避免「自己写代码自己说通过」的盲区。配套脚本 [team.py](engineering/orca-multi-model/scripts/team.py) 负责检查环境、校验规格与生成脱敏任务书，**不会越权派工或自动操作 Git**。

| 岗位 | Orca Agent 与指定模型 | 职责边界 |
|---|---|---|
| **协调** | `claude` · `claude-fable-5-2` | 单题产品采访、维护 `spec.md` / `acceptance.md` / 功能交付单、整合分歧与复盘 |
| **专项** | `antigravity` · `gemini-4-neon` | 定稿前独立第二方案提案、独立调研与原型、视觉与交互专项、L3 复核（`auto`/`core`） |
| **技术** | `codex` · `gpt-6.3-astra` | 定稿前可行性与事前质疑、默认 L2 全栈实现、联调回归与缺陷返修、L3 复核（`ui`） |
| **评估** | `dsh` · `deepseek-official/deepseek-v4-flash` | 独立盲态验收、实机操作 / Computer Use 留证、输出 `reports/orca/rN/report.md`，**只写报告不改代码** |

#### 关键防线

- **盲态隔离**：DeepSeek 评估者在新会话中只拿到脱敏的用户原始需求、验收标准 `AC-N` 与构建入口，禁止夹带实现者自评。
- **缺陷与口径分流**：实机复现的产品缺陷发回原实现者定点返修；规格口径争议交由 Fable 与用户裁决，不为了让测试变绿而篡改符合规格的实现。
- **连续失败熔断**：按缺陷编号跟踪 `--failures N`，连续失败 2 次必须提供根因依据与新的区分实验（`--diagnosis`），连续失败 3 次强制停机并上报阻塞。
- **并行工作树隔离**：仅当界面可独立交付且接口清晰时显式启用 `--scope full` + `--base <共同提交哈希>` 拆分前后端并行，否则默认串行。

#### 常用命令

```bash
# 检查本轮所需模型与桌面能力（加 --scope full 检查全部四模型）
python -X utf8 engineering/orca-multi-model/scripts/team.py doctor

# 预览指定风险级别与范围的默认角色分工
python -X utf8 engineering/orca-multi-model/scripts/team.py plan --level L2 --scope auto

# 在目标业务项目根目录初始化协作文档（已有统一功能交付单时可直接复用）
python -X utf8 engineering/orca-multi-model/scripts/team.py init <项目目录>
```

在目标项目的 Orca 工作区打开 Fable 5.2 会话，可直接说：「用 `orca-multi-model` 和我讨论这个功能的产品与交互方案，定稿前不派工」。

---

### 3. 学习系统与 Obsidian 知识地图

面向陌生领域系统学习与资料消化，由 [good-learning](workflows/learning/good-learning/SKILL.md) 统一入口，串联 [domain-learning](workflows/learning/domain-learning/SKILL.md)、[study-material-workflow](knowledge/study-material-workflow/SKILL.md) 与 [knowledge-map](knowledge/knowledge-map/SKILL.md)。

- **单题校准（Grill Me）与六大路径**：在新会话说「带我学一个新领域」或「继续上次的 RAG」，AI 先只读续接已有主题地图，一次只问一个决定方向的问题，在**探索、系统、项目、应试、研究、答疑**六条路径中定调本节目标。
- **内置李继刚五法（离线随技能提供）**：整合伴读（`ljg-read`）、概念拆解（`ljg-learn`）、体验教学（`ljg-teach`）、机制研究（`ljg-mechanism`）与判别关系图（`ljg-map`），方法正文与许可见 [workflows/learning/good-learning/README.md](workflows/learning/good-learning/README.md)。
- **真作答驱动的增量图谱**：学习过程中通过 [learn.py](knowledge/knowledge-map/scripts/learn.py) 增量更新概念、关系与掌握度，**只凭用户真实作答与陌生情境迁移更新掌握度**，不把 AI 代讲记作掌握。个人学习记录和图谱原件始终保存在用户自己的 Obsidian 笔记库（若不想落盘可说「本次不保存」）。
- **判别关系图与排障联结**：读文章时可直接说「把这篇文章画成关系图，标出条件、证据和待证推断」；从仓库根目录运行下方命令即可生成示例 Mermaid 关系图（打开 `demo/关系图.md` 查看，已有文件不覆盖），详见 [判别与联结](knowledge/knowledge-map/references/判别与联结.md)：

```bash
python -X utf8 knowledge/knowledge-map/scripts/gen_knowledge_map.py knowledge/knowledge-map/references/关系示例.json demo
```

---

### 4. 专业领域层、三种合作模式与 3D / CAD / 嵌入式工作流

![三种合作模式与专业领域工作流演进](docs/assets/domains-and-modes.svg)

在软件工程之外，[domains/](domains/README.md) 按专业领域组织可复用工作流，把领域方法与客户端软件（`applications/`、`connectors/`）分开维护。专业实作支持三种合作模式，用户已说明分工时直接沿用，只有分工不明才询问。

| 合作模式 | AI 怎么工作 | 每阶段交付 | 与学习系统联动 |
|---|---|---|---|
| **代做模式** | AI 主导推进，每阶段提供多视角预览与可回退快照 | 预览图 / 工程文件 / 关键推测选项 | 默认不写笔记，仅按需解释术语 |
| **陪做模式** | AI 执行，同时用白话解释决策取舍与核心专业术语 | 预览图 + 阶段术语与决策说明 | 按用户保存偏好，每阶段增量同步到 `knowledge-map` |
| **教学模式** | AI 示范最小步骤或拆分练习任务，等待用户判断/动手后纠错 | 最小实操任务 + 迁移自检 | 联动 `good-learning` + `knowledge-map`，只凭真实作答更新掌握度 |

#### 已启用与预留领域线

| 领域线 | 状态 | 入口技能 | 配套工具 / 连接器 | 安装组合 |
|---|---|---|---|---|
| **软件工程** | 已启用 | [owner-engineering-playbook](engineering/owner-engineering-playbook/SKILL.md) · [orca-multi-model](engineering/orca-multi-model/SKILL.md) | Git、GitHub CLI、Orca、DSH | `--profile developer` |
| **3D 建模与动画** | 已启用 | [good-modeling](domains/3d-art/good-modeling/SKILL.md)（串联 `concept-to-3d` / `technical-art` / `animation-director`） | Sculta、Blender MCP、FFmpeg（`connectors/3d`） | `--profile 3d-art` |
| **机械与 CAD** | 已启用 | [mechanical-design](domains/mechanical-engineering/mechanical-design/SKILL.md) | [cad-sketch](applications/cad/cad-sketch/SKILL.md)（SVG 几何核验）、FreeCAD / AutoCAD / SolidWorks | `--profile mechanical` |
| **嵌入式与硬件电路** | 已启用 | [embedded-dev](domains/embedded-hardware/embedded-dev/SKILL.md) · [logisim-cpu-lab](domains/embedded-hardware/logisim-cpu-lab/SKILL.md) | ESP-IDF、CMake、esptool、OpenOCD、ARM GCC、qmake6（`connectors/embedded`）、Logisim 2.7.1 | `--profile embedded`（含 `embedded-dev`）；`logisim-cpu-lab` 用 `--skill logisim-cpu-lab` |

#### 3D 建模与动画工作流命令速查

```bash
# 安装 3D 建模与动画组合（含 good-learning 联动依赖）
python -X utf8 install.py --profile 3d-art

# 在目标作品目录规划路线、初始化文档与运行精细建模前门禁检查
python -X utf8 domains/3d-art/good-modeling/scripts/pipeline.py plan --subject mecha --mode 陪做 --video
python -X utf8 domains/3d-art/good-modeling/scripts/pipeline.py init <作品目录> --title "重装机甲" --subject mecha --mode 陪做 --video
python -X utf8 domains/3d-art/good-modeling/scripts/pipeline.py check <作品目录>
```

- `plan`：按作品类型（`mecha` / `mechanical` / `product` / `character` / `creature` / `scene` 及中文别名）输出 Sculta + Blender 工具路线、Orca 四模型岗位映射（Fable 导演 / Gemini 美术指导 / Codex 技术美术 TA / DeepSeek 资产质检）与阶段门禁。
- `init`：在目标作品目录生成 `docs/3d/brief.md` 与 `docs/3d/speculations.md`，幂等不覆盖且拒绝经符号链接写穿。
- `check`：进入精细建模前强制拦截未填占位符、重复 `SP-N` 编号以及尚未获得作者确认的 `待确认` 原画设计推测。

#### 从 `good-learning` 演进为新领域线的四条门槛

学习陌生领域默认从 `good-learning` 起步。满足以下条件并经用户明确授权后，才可沉淀为新的 `domains/<domain>/` 领域线（详见 [domains/README.md](domains/README.md)）：

1. 至少跑通一次真实任务闭环，提炼出可复用的阶段划分、术语与踩坑；
2. 领域方法（`domains/`）与具体软件操作（`applications/`、`connectors/`）彻底解耦；
3. 接入代做 / 陪做 / 教学三种合作模式与阶段验收证据；
4. 注册进 [registry/catalog.json](registry/catalog.json)，补齐单元测试，追加 [evolution-log.md](evolution-log.md) 并通过全部门禁。

---

## 完整技能与安装组合目录

### 内置技能清单（17 项，以 `install.py --list` 为准）

| 分类 | 技能名 | 入口文件 | 核心用途 | 显式依赖 |
|---|---|---|---|---|
| **学习与知识** | `good-learning` | [SKILL.md](workflows/learning/good-learning/SKILL.md) | 学习统一入口：单题校准、六路径调度、李继刚五法与领域孵化 | `domain-learning`, `study-material-workflow` |
| **学习与知识** | `domain-learning` | [SKILL.md](workflows/learning/domain-learning/SKILL.md) | 陌生领域分阶段教学、最小实操与迁移自检 | `knowledge-map` |
| **学习与知识** | `study-material-workflow` | [SKILL.md](knowledge/study-material-workflow/SKILL.md) | 视频笔记与文档资料摄取、保留来源定位与依赖降级 | `knowledge-map` |
| **学习与知识** | `knowledge-map` | [SKILL.md](knowledge/knowledge-map/SKILL.md) | Obsidian Excalidraw 领域全景图、关系图与增量学习日志 | — |
| **软件工程** | `owner-engineering-playbook` | [SKILL.md](engineering/owner-engineering-playbook/SKILL.md) | 一句话需求→功能交付单、项目启动、PR 规范、日志排障与通用踩坑 | — |
| **软件工程** | `agents-md-guard` | [SKILL.md](engineering/agents-md-guard/SKILL.md) | 将 `AGENTS.md` 中的软约束转为可执行校验脚本与提交门禁 | — |
| **多模型协作** | `orca-multi-model` | [SKILL.md](engineering/orca-multi-model/SKILL.md) | Orca 四模型分工、定稿前独立提案质疑、独立验收与失败熔断 | — |
| **运行时诊断** | `dsh-plugin-runtime-diagnosis` | [SKILL.md](engineering/dsh-plugin-runtime-diagnosis/SKILL.md) | DSH 插件「装了不生效」的分层排查与恢复脚本 | — |
| **3D 领域线** | `good-modeling` | [SKILL.md](domains/3d-art/good-modeling/SKILL.md) | 3D 建模与原画到成片统一入口：三模式、单题采访与 `pipeline.py` 门禁 | `concept-to-3d`, `technical-art`, `animation-director` |
| **3D 领域线** | `concept-to-3d` | [SKILL.md](domains/3d-art/concept-to-3d/SKILL.md) | 原画五项视觉拆解、未展示结构强制标「设计推测」与 Blockout 确认 | — |
| **3D 领域线** | `technical-art` | [SKILL.md](domains/3d-art/technical-art/SKILL.md) | Sculta 与 Blender MCP 选型、精细化建模顺序与资产技术质检 | — |
| **3D 领域线** | `animation-director` | [SKILL.md](domains/3d-art/animation-director/SKILL.md) | 骨骼极限测试、分镜预演 Playblast、单帧定调与序列帧合成 | — |
| **机械领域线** | `mechanical-design` | [SKILL.md](domains/mechanical-engineering/mechanical-design/SKILL.md) | 机械零件设计意图与尺寸约束，与具体 CAD 软件命令分离 | — |
| **嵌入式领域线** | `embedded-dev` | [SKILL.md](domains/embedded-hardware/embedded-dev/SKILL.md) | [STM32 与 CubeMX](domains/embedded-hardware/embedded-dev/references/stm32.md)、[串口、Modbus 和 CAN](domains/embedded-hardware/embedded-dev/references/serial-can.md)、[ESP32-S3](domains/embedded-hardware/embedded-dev/references/firmware.md)、[CC3200 课程实验](domains/embedded-hardware/embedded-dev/references/cc3200.md)、[总线与协议回放](domains/embedded-hardware/embedded-dev/references/transport.md)、[Qt 6 上位机与 CMake](domains/embedded-hardware/embedded-dev/references/qt.md) | 可选本地笔记、Qt 离线文档或官方文档 MCP |
| **嵌入式领域线** | `logisim-cpu-lab` | [SKILL.md](domains/embedded-hardware/logisim-cpu-lab/SKILL.md) | Logisim 2.7.1 数字逻辑与计算机组成原理实验生产线：高耦合子电路设计规范、`.circ` 静态巡检、工具栏补全与 `.docx` 实验报告去 AI 味定点润色 | — |
| **软件操作** | `cad-sketch` | [SKILL.md](applications/cad/cad-sketch/SKILL.md) | CAD 草图练习与参数化 SVG 几何核验脚本 | `mechanical-design` |
| **交付物** | `lab-report-docx` | [SKILL.md](documents/lab-report-docx/SKILL.md) | 实验报告 Markdown → 课程模板 DOCX（含建稿、校验、审计脚本） | — |

> 注：[registry/catalog.json](registry/catalog.json) 共登记 18 项技能，其中还包含可选本地扩展项 `demo-video`（`optional: true`，不随公共仓库默认分发）。

### 安装组合（`--profile`）

组合为增量安装，自动按 `requires` 展开依赖，不移除客户端里其他已有技能（查看详情见 [registry/README.md](registry/README.md)）：

| 组合名 | 安装命令 | 自动展开后的技能集合 |
|---|---|---|
| `core` | `python -X utf8 install.py --profile core` | `agents-md-guard`, `owner-engineering-playbook` |
| `developer` | `python -X utf8 install.py --profile developer` | `owner-engineering-playbook`, `agents-md-guard`, `orca-multi-model`, `dsh-plugin-runtime-diagnosis` |
| `creator` | `python -X utf8 install.py --profile creator` | `lab-report-docx` |
| `student` | `python -X utf8 install.py --profile student` | `good-learning`, `domain-learning`, `study-material-workflow`, `knowledge-map` |
| `researcher` | `python -X utf8 install.py --profile researcher` | `student` 全部 + `lab-report-docx` |
| `mechanical` | `python -X utf8 install.py --profile mechanical` | `student` 全部 + `mechanical-design`, `cad-sketch` |
| `3d-art` | `python -X utf8 install.py --profile 3d-art` | `student` 全部 + `good-modeling`, `concept-to-3d`, `technical-art`, `animation-director` |
| `embedded` | `python -X utf8 install.py --profile embedded` | `student` 全部 + `embedded-dev` |

> 注：`logisim-cpu-lab` 当前未纳入 `--profile embedded`，可单独安装：`python -X utf8 install.py --skill logisim-cpu-lab`。

---

## 工作流评测室与知识复核

所有评测脚本仅在本机执行排程、校验、证据防篡改与统计，**不会自动调用模型、派工或产生费用**。详细规则见 [evals/README.md](evals/README.md)。

### 三套独立评测工具

| 工具 | 评测对象 | 核心机制与用法 |
|---|---|---|
| [evals/lab.py](evals/lab.py) | 流程收益对照（A 单模型 / B +技能协议 / C +独立验收 / D 四模型协作） | 固定 4 组 × 5 题 × 3 轮 = 60 次随机排程；重算计划与证据文件 **SHA-256** 防篡改；统计首过率、合格率、漏检率、人工耗时与美元/合格。<br>`python -X utf8 evals/lab.py check`（运行 5 个离线参考场景） |
| [evals/roles.py](evals/roles.py) | 7 类模型岗位盲测（每次只比单一岗位） | 匿名编号与去身份交付物；`qa` 岗位采用 10 已知缺陷 + 10 正常对照，分开统计漏检率与误报率，阻塞单列。<br>`python -X utf8 evals/roles.py list` |
| [evals/learning.py](evals/learning.py) | 个人学习效果（与模型实验严格分离） | 只读个人 Obsidian 笔记库记录，统计最近独立完成、陌生情境迁移与**满 7 天首次复测保持率**（不挑最高分、无数据不推断）。<br>`python -X utf8 evals/learning.py "主题" --vault "笔记库路径"` |

### 每月知识复核

每月在仓库根目录运行一次只读复核扫描，检查各技能 `references/` 下的参考文档时效（满 30 天提醒复核，未登记不等于过期，**不按年龄自动删除**；详见 [知识复核清单](engineering/owner-engineering-playbook/references/知识复核.md)）：

```bash
python -X utf8 tools/review_knowledge.py
```

---

## 配套软件与连接器探测

安装器只负责链接技能，不替代外部软件的安装、登录或授权。运行以下命令查看本机 7 组连接器（`3d` / `embedded` / `knowledge` / `content` / `desktop` / `runtime` / `development`）的只读线索（详见 [connectors/README.md](connectors/README.md)）：

```bash
python -X utf8 install.py --doctor --vault "你的 Obsidian 笔记库路径"
# 或直接运行连接器探测脚本
python -X utf8 tools/check_connectors.py --vault "你的 Obsidian 笔记库路径"
```

| 使用场景 | 配套软件与配置入口 | 实际可用性验收标准 |
|---|---|---|
| **知识地图** | [Obsidian](https://obsidian.md/download) + 社区插件 [Excalidraw](https://github.com/zsviczian/obsidian-excalidraw-plugin)，将笔记库路径告知客户端 | 打开生成的全景图并点击跳转子笔记链接 |
| **实验报告** | [Word](https://www.microsoft.com/microsoft-365/word) 或 [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/)，按 [报告技能](documents/lab-report-docx/SKILL.md) 配置 | 打开生成的 DOCX 核对封面、样式与分页 |
| **演示视频** | ffmpeg / Node + Playwright（Chrome）/ Python（mss、edge-tts、Pillow），按 [演示视频技能](documents/demo-video/SKILL.md) 配置；**真机录屏**（画面来自真实系统操作，不是 AI 生成视频） | 出一条成片并跑 `check_audio.py` / `check_subs.py` 验收 |
| **GitHub 协作** | [GitHub CLI](https://cli.github.com/)，按需自行 `gh auth login` | 本地运行 `gh auth status` 确认状态（不分享凭据） |
| **Windows 桌面验收** | 在 [Codex](https://openai.com/codex/) 中启用并授权 Computer Use（本地缓存存在不代表已授权） | 先对单个测试窗口做只读观察验证 |
| **3D 建模与动画** | 按 [技术美术参考](domains/3d-art/technical-art/references/工具与连接.md) 选配 [Blender MCP](https://github.com/ahujasid/mcp-for-blender)、[Sculta](https://github.com/devutilities/sculta-3d) 与 FFmpeg | 实际生成粗模多视角预览并核对输出文件 |
| **嵌入式与硬件** | 按需安装 [ESP-IDF](https://docs.espressif.com/projects/esp-idf/zh_CN/latest/esp32s3/)、CMake、esptool、OpenOCD / ARM GCC，运行 `install.py --doctor` 查看本机线索 | 分开记录编译、离线回放与实机证据。获准烧录后再核对串口日志或波形 |

---

## 仓库目录结构

```text
z_SKILL/
├── README.md                              本说明文档
├── AGENTS.md                              仓库操作规矩（安装、修改、门禁）
├── INSTALL.md                             写给其他 Agent 的标准化安装指南
├── install.py / setup.cmd                 跨平台单源多端安装器 & Windows 一键入口
├── evolution-log.md                       只追加演进日志（记录已验证的改动与依据）
├── ruff.toml                              Ruff 配置（固定 target-version = "py310"）
├── docs/assets/                           README 架构与工作流 SVG 图示
├── protocol/
│   └── 开场协议.md                        跨项目全局协作协议正文（通过 --protocol 注入）
├── registry/
│   ├── catalog.json                       统一技能分类、依赖与 8 套安装组合清单
│   └── README.md                          目录维护、重链接与回退说明
├── workflows/
│   ├── learning/                          good-learning（含李继刚五法）、domain-learning
│   ├── development/                       软件工程入口索引
│   └── collaboration/                     多模型协作入口索引
├── domains/
│   ├── README.md                          专业领域层架构、三模式与新领域孵化门槛
│   ├── 3d-art/                            good-modeling（含 pipeline.py）、concept-to-3d、technical-art、animation-director
│   ├── mechanical-engineering/            mechanical-design
│   └── embedded-hardware/                 embedded-dev（固件、通信协议与 Qt 上位机）、
│                                          logisim-cpu-lab（Logisim 计组与数电实验）
├── applications/
│   └── cad/cad-sketch/                    CAD 草图练习与 SVG 几何核验脚本
├── engineering/                           兼容旧路径的工程技能：owner-engineering-playbook、agents-md-guard、
│                                          orca-multi-model（含 team.py）、dsh-plugin-runtime-diagnosis
├── knowledge/                             兼容旧路径的知识技能：knowledge-map（含 learn.py / gen_knowledge_map.py）、
│                                          study-material-workflow
├── documents/                             兼容旧路径的交付技能：lab-report-docx、
│                                          demo-video（真机录屏 + 配音 + 字幕，非 AI 生成视频）
├── deliverables/                          交付物分类说明
├── connectors/                            7 组只读环境探测清单（3d / embedded / knowledge / content / desktop / runtime / development）
├── evals/                                 工作流评测室（lab.py / roles.py / learning.py / cases.json）
├── tools/                                 catalog.py / check_evolution.py / check_connectors.py / review_knowledge.py
├── tests/                                 107 项标准库单元测试（覆盖安装器、目录、门禁、评测与 3D 流水线）
├── .githooks/pre-commit                   本地提交门禁（强制校验 evolution-log.md）
└── .github/workflows/quality.yml          CI 门禁（Windows + Linux、Python 3.10 & 3.13 测试 + Ruff + 日志校验）
```

---

## 维护铁律与 CI 质量门禁

### 铁律 1：修改任何技能内容，必须在 `evolution-log.md` 末尾追加一行

这不是建议——本地 `git commit` 触发 [.githooks/pre-commit](.githooks/pre-commit)，远程 push / PR 触发 GitHub Actions [quality.yml](.github/workflows/quality.yml)，均会调用 [tools/check_evolution.py](tools/check_evolution.py) 强制拦截：

```markdown
| 2026-12-11 | owner-engineering-playbook | 修 WORKSPACE_ROOT 随搬家失效 | scripts/骨架/install_skill.py |
```

- **只写已验证经验**：没跑过、没复现过的结论不写进来；日志的价值在于可信而非数量。
- **格式要求**：`YYYY-MM-DD` 有效日期 + 受影响技能目录名（跨技能共同改动可写 `全部`）+ 改动与原因 + 文件路径，四列均非空、不含额外竖线，**严禁改写历史旧行**。
- **覆盖范围**：[tools/catalog.py](tools/catalog.py) 定义的全部技能目录（新增、修改、删除、移动均算）；仅修改安装器、根目录文档或 CI 配置不需要追加日志。

### 铁律 2：只维护共享源库，审查与提交回原仓库

所有测试、Ruff 静态检查、日志追加与明确授权后的 Git 提交均在原仓库完成。本地复现完整 CI 门禁：

```bash
python -X utf8 -m unittest discover -s tests -v
python -X utf8 evals/lab.py check
python -X utf8 tools/review_knowledge.py
python -X utf8 tools/check_evolution.py
python -m ruff check install.py tools tests knowledge/knowledge-map/scripts engineering/orca-multi-model/scripts evals workflows domains applications engineering/owner-engineering-playbook/scripts/检查/feature.py
```

> CI 在 Windows 与 Linux 双平台、Python 3.10 与 3.13 矩阵上运行上述测试与 Ruff；根目录 [ruff.toml](ruff.toml) 固定 `target-version = "py310"`，确保 3.13 环境下不会误报仅 3.11+ 可用的语法建议而破坏 3.10 兼容。

---

## 仓库历史

本库最早位于 `D:\软件工程及素养\class\workplace\z_SKILL`，因被父仓库 `.gitignore` 忽略而缺乏独立版本历史。自 `2026-12-11` 起独立成仓，与具体业务项目彻底解耦——换项目、毕业或换电脑时，只需带走这一个仓库并运行安装器即可恢复全部工作流与协作规范。
