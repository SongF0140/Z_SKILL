---
name: orca-multi-model
description: 用户要求多模型协作、Orca 派工、独立评估、跨 CLI 调度、离线回放或用量核对时使用。Fable 新产品讨论只读专用开场。单模型任务不启动调度。
---

# Orca 四模型协作

先分辨用户要讨论、准备、派工还是继续某一轮。讨论时只谈方案，准备时只生成文件。拿到 Orca Task 和 Dispatch 的执行者直接遵循任务前言与自己的任务书，不再发起协作。

| 角色 | Orca agent 与指定模型 | 负责范围 |
|---|---|---|
| 协调 | `claude` · `claude-fable-5-2` | 和用户讨论产品及设计、架构决策、维护规格与验收标准、整合分歧与复盘 |
| 技术 | `codex` · `gpt-6.3-astra` | 可行性与事前质疑、全栈实现、联调与回归 |
| 专项 | `antigravity` · `gemini-4-neon` | 独立调研和原型、视觉与交互专项、按需前端测试 |
| 评估 | `dsh` · `deepseek-official/deepseek-v4-flash` | 独立验收、实机操作、留证与复测，只写报告和证据 |

**入口**　在目标项目的 Orca 工作区使用 Fable 5.2 对话。技能不会切换当前模型。在其他模型中可先检查环境或准备交接材料。需要转交产品讨论时，按用户意愿接续已有 Fable 会话，或按 [本机派工指南](references/orca.md) 开新对话。不能将当前模型冒充指定角色，不能擅自更换模型。

## 按任务选择协作方式

先按影响定 L0–L3。涉及 omp、同题评审、只审、重构或批处理时，读[编排与裁决](references/omp.md)。可复用事实核对清单，派工仍需授权。下文角色表仅用于 Orca。

需要跨 CLI 的文本编排、并行依赖或 Token 与费用统计时，读[文本调度与用量账本](references/dispatch.md)。dispatch.py 默认预览，--replay 完全离线，真实派工另核外发与预算授权。team.py 保持原职责。对非 `workflows/learning/` 代码做独立注释清理时，读[非 learning 层独立注释复核](references/注释复核.md)。

## 讨论与定稿

仅 Fable 开始新产品设计讨论或换新想法时，先读[Fable 产品设计开场](references/fable.md)，按原话询问一次并等答。续谈、执行和验收沿用已有决定。读取开场不启动协作，讨论、准备材料、派工和对外发送各自遵守授权范围。

已有统一功能交付单时，跳过下方 init 和重复填表。每份 brief 加相同的 `--feature R-012-resume.md`，从目标项目 specs/requirements 读取该文件，需安装同级 owner-engineering-playbook。核实定稿、角色边界和整合入口后才派工。项目进度沿用 specs/status.md，派工回执可写 docs/orca/status.md 并在项目进度中链接。旧流程仍可读取原 spec.md 和 acceptance.md。

1. 读目标项目规则、`specs/status.md` 或最近决策、已存在的 `docs/orca/status.md`。续做先核对已派任务和证据，避免重复发起。已有规格仍为依据，只摘录本轮必要内容并注明来源及版本。
2. Fable 先弄清用户、场景和目标。方向未定时比较真正可行的选项和代价，已选方向直接细化。用一个具体操作说明界面怎样变化、失败后如何恢复，和用户确认取舍。
3. 获准在项目落盘时，用 Python 3.10+ 运行本技能的 [team.py](scripts/team.py)。下文 `TEAM` 替换为脚本的绝对路径，在业务项目根目录执行。脚本不派工、不操作 Git。
   ```text
   python -X utf8 "TEAM" init .
   ```
   Fable 填写 `docs/orca/spec.md` 和 `acceptance.md`，移除「〔填写…〕」。逐角色列可写路径，约定接口样例、状态变化、权限和验证命令。每条验收用 `## AC-1 标题` 格式，写前置条件、操作、预期和证据。无关角色注明本轮不派。用户定稿后才填写「定稿依据」，记录实际确认内容。脚本只做格式检查，确认和授权由协调者核对。

### 定稿前独立判断

普通明确任务直接选最少角色。产品探索由 Fable 先独立构思，必要时让 Gemini 给第二种方案。重要产品在定稿前增加 Codex 事前质疑。只有获得准备授权才用以下命令。只讨论时留在对话中。两人使用完全相同的脱敏事实，各开新会话，隐藏推荐方案、评分和别人的结论。材料有变化就换轮次。草案不需要定稿，不授予开发权限。

```text
python -X utf8 "TEAM" plan --design
python -X utf8 "TEAM" doctor --design
python -X utf8 "TEAM" explore . proposal --round 1 --request "用户原话、已有证据、限制"
python -X utf8 "TEAM" explore . challenge --round 1 --request "用户原话、已有证据、限制"
```

先独立交回答案，再由 Fable 对照方案、失败条件和最便宜的验证实验。对选定方案另查验收遗漏和回退路径，记录关键分歧、证据及用户决定。重要缺口未解决前不派实现任务。任务书分别在 docs/orca/design 和 docs/orca/briefs，脚本只分开输入，不能阻止共享目录的读取。严谨盲测另用干净环境。

## 分级与隔离

运行 `python -X utf8 "TEAM" plan --level L2 --scope core` 预览角色。给 plan、doctor 和每份 brief 传相同的等级与范围。省略时用 L2 auto，默认串行。auto 为轻量默认值，由协调者按下表判断并传参，不会读取对话自动猜等级。旧版双实现者命令请显式加 --scope full。doctor 在无需桌面操作时可加 `--no-desktop`。

| 等级 | 工作方式 |
|---|---|
| L0 | 当前协调者只读回答，不派工 |
| L1 | auto 或 core 只用 Codex，ui 只用 Gemini，做针对性检查 |
| L2 | auto 默认 Codex 端到端实现 + DeepSeek 验收，无需另启协调者。需要 Fable 协调时，core 由 Codex 负责，ui 专项由 Gemini 负责。只有界面可独立交付且接口明确才选 full 双实现者 |
| L3 | Fable 协调。先独立审查方案和回退路径，由用户决定关键取舍。每份 brief 加 `--review "事前审查位置" --approval "确认记录位置"`。初验外另派 reviewer |

跨端并行时，取已核对的共同提交 `git rev-parse HEAD`，给当轮所有 brief 追加 `--base 完整提交哈希`。两名实现者分别预览 new-child，脚本检查本地提交并为各角色分配不同名称和数据前缀。先在规格写清不重叠的路径、端口、临时目录、构建输出与测试库。启动前核对这些配置确实生效，缺少隔离条件就改为串行。工作树不会自动隔离外部服务或带上未提交代码。协调者在整合区收回并审查两侧改动，重新构建。评估者始终指向整合区 current。

## 实现与验收

派工前读 [本机派工指南](references/orca.md)，执行 `python -X utf8 "TEAM" doctor`。确认本轮派工授权、实际项目位置及模型。默认同一工作区串行，下面每行在对应阶段单独执行。轮次从 1 起，新板块、改规格或复测用新轮次。

| 时点 | 生成任务书并预览命令 |
|---|---|
| 契约明确后 | `python -X utf8 "TEAM" brief . implementer --round 1` |
| 仅 full 示例，同轮所有命令均加 --scope full | `python -X utf8 "TEAM" brief . frontend --scope full --round 1` |
| 完成联调和自动化回归后 | `python -X utf8 "TEAM" brief . evaluator --round 1 --build "实际构建标识及测试入口"` |

- 只派本轮需要的角色。ui 模式仅给 frontend 和 evaluator 添加 --scope ui。实现者任务书含规格和 AC。初验另开独立会话，只给脱敏的用户原始需求、AC、实测入口与必要操作说明。旧项目需在 spec.md 补一行「用户原始需求：…」。将测试数据与启动方法写进 AC 或 --build，禁止夹带实现者自评。脚本核对同轮摘要并拒绝覆盖。核对任务内容、可写范围、敏感信息和目标工作区后，再执行预览的派工命令。任务详情及真实回执记在 status.md。
- 逐个审阅文件差异、测试及 lint 输出。缺证据或失败先定位并暂停依赖步骤。并行只在需要且能隔离时使用，先把双方改动整合到同一可测版本。工作区中有未提交改动时记录文件差异或构建标识，不能单凭 HEAD 推断版本。
- DeepSeek 按 [评估说明](assets/evaluator.md) 测真实入口，逐条输出 `reports/orca/r轮次/report.md` 和证据。用户要求实机操作时不以单测代替。产品缺陷发回原实现者，口径争议交给 Fable 和用户决定。修复后重新整合，按原 AC 复测并检查受影响路径。
- L3 另用与 evaluator 一致的参数和 --build 生成 reviewer 任务书。auto/core 由 Gemini 复核，ui 由 Codex 复核，full 由全新 Fable 会话复核。只看原始需求、AC 和构建入口，先在 reports/orca/review-r轮次 独立留证再对照结果。两份报告均通过且风险已由用户确认才能放行。
- Fable 或当前负责人核对每条 AC、实测版本和证据。全部必验项通过才宣布本板块通过。交付说明包含未测项、阻塞、证据位置和后续决定。已获授权的后续工作可继续，用户指定分段确认、关键取舍待定或需新增权限时再暂停相关部分。未经明确授权不提交、不推送、不对外发布。

## 迭代

按缺陷编号在 status.md 登记连续失败数和证据。每轮所有 brief 都传相同的 `--failures N`（首次为 0）。两次失败须加 `--diagnosis "根因依据和新的区分实验"`，三次停止该缺陷的派工并报告阻塞，继续不依赖它的已授权工作。轮次与失败数分开。脚本依赖协调者如实提供计数及授权依据，无法验证对话授权。需要扩权、增加预算、扩大范围或变更 AC 时暂停对应操作，请用户决定。回归通过后关闭该缺陷。

在项目进度表中记下每轮重复的人工操作、返工原因和证据。能稳定复现的改进只在获准维护技能源库时写入并回归。待分工、状态和验收格式稳定，再用这些记录与用户讨论哪些步骤值得做成 Orca 插件。
