# 专业领域层（Domains）

通用协作协议（[开场协议](../protocol/开场协议.md)）与多模型调度（[orca-multi-model](../engineering/orca-multi-model/SKILL.md)）负责跨领域共性：采访对齐、风险分级、证据口径与独立验收。本目录承载各专业领域的工作流线，把领域方法与具体客户端工具（`applications/`、`connectors/`）解耦。

## 三种合作模式

查询、只读审查和直接整理材料按交付目标处理。进入专业实作时，用户已说明由谁动手、是否边做边讲，就沿用对应模式。仍有歧义时给一个推荐并等选择。切换到工具、报告或复核时传递原目标、模式、授权和证据，缺什么才补什么。教学的单题校准由 `good-learning` 负责一次。

| 模式 | AI 怎么工作 | 适用场景 | 与学习系统联动 |
|---|---|---|---|
| **代做模式** | AI 主导执行，按阶段给可检查预览与回退点 | 只想尽快获得成品 | 默认不写笔记，按需补充术语说明 |
| **陪做模式** | AI 执行并解释每步为什么这样做、涉及哪些术语与取舍 | 边做真实项目边建立认知 | 按用户保存偏好，每阶段把已验证概念同步到 `knowledge-map` |
| **教学模式** | AI 示范或拆最小任务，用户动手/判断，AI 纠错并换例复测 | 想系统掌握该领域技能 | 联动 `good-learning` + `knowledge-map`，只凭真实作答更新掌握度 |

## 领域工作流线

| 领域线 | 当前状态 | 目录入口 | 配套工具 / 连接器 | 安装组合 |
|---|---|---|---|---|
| 软件工程 | 已启用 | [engineering](../workflows/development/README.md) · [协作](../workflows/collaboration/README.md) | Git、GitHub、Orca、DSH | `--profile developer` |
| 3D 建模与动画 | 已启用 | [3d-art](3d-art/good-modeling/SKILL.md) | Blender MCP、Sculta、FFmpeg（`connectors/3d`） | `--profile 3d-art` |
| 机械与 CAD | 已启用 | [mechanical-design](mechanical-engineering/mechanical-design/SKILL.md) | [cad-sketch](../applications/cad/cad-sketch/SKILL.md)、FreeCAD / AutoCAD / SolidWorks | `--profile mechanical` |
| 嵌入式与硬件电路 | 已启用 | [embedded-dev](embedded-hardware/embedded-dev/SKILL.md) · [logisim-cpu-lab](embedded-hardware/logisim-cpu-lab/SKILL.md) | ESP-IDF、CMake、esptool、OpenOCD、ARM GCC、qmake6（`connectors/embedded`）、Logisim 2.7.1 | `--profile embedded`（含 `embedded-dev`）；`logisim-cpu-lab` 单独安装：`--skill logisim-cpu-lab` |
| 新学领域 | 持续演进 | 由 `good-learning` 学习并经实战验证后孵化 | 按领域需求登记到 `connectors/` | 按需新增 |

## 从 `good-learning` 演进为新领域线

学习新领域时，默认从 [good-learning](../workflows/learning/good-learning/SKILL.md) 开始，个人笔记与图谱保存在自己的 Obsidian 库。当一个新领域满足以下条件，并获用户明确授权时，可沉淀为新的 `domains/<domain>/` 工作流线：

1. **已跑通至少一次真实任务或最小闭环**：有可复用的阶段划分、关键术语与常见坑，而不是空壳设想。
2. **领域方法与工具解耦**：领域流程放 `domains/<domain>/<skill>/SKILL.md`（三层路径，符合 `tools/catalog.py`），软件操作放 `applications/`，本地命令登记到 `connectors/<group>/catalog.json`。
3. **接入统一骨架**：入口技能支持代做 / 陪做 / 教学三种合作模式，明确多模型角色映射（若用 Orca）与阶段验收证据。
4. **登记与门禁通过**：在 [registry/catalog.json](../registry/catalog.json) 注册技能与组合，补齐单元测试，追加 [evolution-log.md](../evolution-log.md) 并通过 `install.py --check` 与全部测试。
