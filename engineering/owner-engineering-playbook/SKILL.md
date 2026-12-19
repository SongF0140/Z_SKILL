---
name: owner-engineering-playbook
description: 用户描述新产品、项目或功能需求时，从自然语言整理需求、实现步骤和验收标准。也用于项目启动、工程判断、验收整改及 PR 自检。普通编程问答不强制建档。
---

# 业主工程判断手册

## 一句话需求入口

用户直接描述想做的事即可。按[需求对话协议](references/需求对话协议.md)提取已知事实、推荐最小闭环，只问影响范围或验收的缺口。L0/L1 不强制建档。L2/L3 优先沿用项目已有规格；无现成结构时，按[功能交付模板](assets/功能交付模板.md)整理一份，参照[已填示例](assets/功能交付示例.md)。只讨论时在对话展示草案。每个 T 对应一个或多个 AC，验收人不接收实现者自评。

获准写入项目后，以下 FEATURE 替换成本技能 scripts/检查/feature.py 的绝对路径。new 只创建草案，AI 负责补全。核对用户决定后填写定稿依据，不能根据脚本成功推定获批。按需复制 T 和 AC 小节并顺序编号。每个 AC 的五个字段各写一行，证据放实际路径或操作方法，长说明可链接附件。

```text
python -X utf8 "FEATURE" new . R-012-resume.md --request "继续学习时找回上次的卡点"
python -X utf8 "FEATURE" check . R-012-resume.md
```

按依赖顺序实现并逐步验证。实测结果另写[审查记录](assets/审查记录模板.md)，用同一 AC 编号对照。需要 Orca 时给 team.py brief 添加 `--feature R-012-resume.md`，无需另抄规格。需求变更后重核相关步骤、测试与 AC，派工另开轮次。

**选构建工具时**，优先按用户本次指定，其次沿用既有工程。Qt 6 新项目和示例未指定时优先 CMake。保留 qmake 等路径，排查问题时不主动迁移。

只放硬规则、速查与索引；通用知识在 `references/` 根目录，通用踩坑按分类放 `references/通用踩坑/`，项目专属内容放 `references/板块/`。

## 开场协议 → 已移到全局指令文件

这套协议**不再放在 skill 里**。skill 是按需加载的：模型不加载它，协议就不存在，
"每次会话生效"这个承诺兑现不了。

正文在 `D:\Z_SKILL\protocol\开场协议.md`，用 `python install.py --protocol` 写进
各 harness 每次会话都会注入的全局指令文件（`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`；
DSH 按工作区加载，用 `--workspace <目录>` 额外写一份）。

下面保留的是**项目内**的执行细则，不是开场协议。

## 项目内工作流约定

> 这些是**在某个项目里干活时**的细则。开场该问什么、怎么算有证据，见全局指令文件里的协议。

1. **按需加载**：沿用全局协议分级。已有项目先看状态或最近决策，只加载相关参考。没有全局协议时，查询直接回答、局部修复针对性验证、功能按板块验收、重大变更先确认。
2. **改前披露**：写代码前列出本次读了哪些 `specs/`、`docs/`、`.trae/rules/` 文档，并指明实现依据的条目。
3. **小步闭环**：按全局协议第 4 节确定验收和确认时机，不为只读查询或局部修复增加审批。
4. **决策落库（不在本 skill 内）**：项目级决策写 `docs/decisions/` ADR；证据与验证写 `docs/审查记录/<板块>/`；需求写 `specs/requirements/`；进度只写 `specs/status.md`。本 skill 只沉淀可复用判断与踩坑，不复述项目结论。
5. **经验复用**：维护源库时按[知识复核](references/知识复核.md)查重、更新与退役，只读任务不回写。
6. **提交纪律**：只有所有者明确说“提交”才提交；提交信息 `<type>: <简短中文描述>`。

## 做决策或定位根因时

把“成功”“可用”“更好”换成可观察的判据，再区分直接观察、推断和待证假设。提出一个能区分候选解释的最小实验，写明什么结果会改变决定。简单操作不增加表单。

例如安装器退出 0 只说明进程报告成功。副本一致看哈希，门禁配置看 Git 回读，门禁生效看正反样例。不要用其中一项替代其余两项。涉及多条依赖时，按 `knowledge-map` 的关系图记录条件和反例；未安装该技能也可用文字说明。

## 硬规则（违反即返工）

1. 先有证据再下结论：没有可复核命令输出，只能写“阻塞”，不能写“通过”。
2. 区分产品缺陷与测试口径：符合 spec 的实现不为了让测试变绿而修改。
3. 契约先定后改：以当前项目规范为准，写进结论与测试。投票、认证等业务行为不能从其他项目照搬。
4. 安全必须阻断：伪造 JWT、越权、5xx 内部信息一律拒绝或脱敏，不只记日志。
5. 容量不写死：worker 按可用 CPU/内存探测后计算；超时只能做保护，不能当容量方案。
6. 只在所有者明确说“提交”时提交；所有者自己的改动不进提交。
7. 一个事实只写一处：进度→`specs/status.md`，决策→`docs/决策日志` 或 ADR，证据→`docs/审查记录/`。
8. 知识可能过时先检索：版本、API、规范、云服务限制以官方文档为准，回复与决策日志标注来源与日期。
9. 新项目方向未定时给三种方案和代价。陌生领域先核实一手资料，单纯查证不凑方案。

## 场景规则（仅在对应技术栈和业务约束成立时使用）

以下日志路径、角色名、课程模型和数值示例来自特定项目，不覆盖当前项目契约。

10. 日志必须可定位：`logs/<功能>/<日期>-<场景>.log`，每段结果后写小结分析，同级维护 `问题总结.md`。
11. 跨服务枚举/白名单单一事实源：工具名、状态机、错误码不得在两个服务各手写一份 `Literal`/常量；新增项必须同源生成或由契约测试逐项断言。
12. 同域多实例登录态必须带来源维度：Cookie 作用域不含端口，会话 Cookie 名要含端口或子域；读写共用纯函数，并补跨端口隔离测试。
13. 路由身份与会话角色分离：页面标题与操作分支由路由显式 `mode` 决定，不绑 `me.role`；权限仍由服务端强制，非目标角色先 403。
14. 权限继承分层：后端 `require_roles` 的管理员继承只用于 API 授权，不等于前端页面准入；页面准入单独列矩阵，能力位只开明确子路径，返回链接按学生身份判断。
15. 合并回归防护：权限过滤放在实际渲染组件内，不留在父组件的中间变量；菜单测试断言关键入口而非精确数量；任何错误 detail 先 `buildSummary` 脱敏再落日志。
16. 能力位必须带资源范围：`require_graduate_assistant` 一类能力位只回答“身份够不够”，不能替代“这条资源归不归你”；认证、推荐、评分等写操作必须叠加课程/班级/作者归属校验。
17. BFF 只做白名单前缀转发：路径必须校验首段（如 `api`）并拒绝 `..`；请求头显式白名单，不假设能注入服务 token；5xx 一律脱敏，不原样透传上游正文。
18. 身份缓存必须按主体且只缓存成功：服务端身份查询可缓存，但 key 用 Token（不是不可信的 user id）、只缓存成功结果、TTL 与后端权限缓存同口径、登出按主体显式失效；缓存只影响页面外壳，接口仍逐次鉴权。

## 30 秒自检

```powershell
# 骨架：补缺失目录/文件，或只校验
python .\scripts\骨架\scaffold_skill.py --check

# 新项目：生成三服务 + specs + 决策日志骨架
python .\scripts\骨架\scaffold_project.py --dest <项目路径> --name <项目名>

# 运行日志：建 logs/<功能>/<日期>-<场景>.log 与问题总结.md
python .\scripts\日志\new_run_log.py --root <项目路径> --feature <功能名> --title <场景>

# 压测前：token、后端、worker、访问日志、端口
powershell -NoProfile -File .\scripts\压测\preflight-load-test.ps1

# 提交前：分支、改动、密钥/产物、验收资料忽略、README/.gitignore 是否需同步
powershell -NoProfile -File .\scripts\检查\check-repo-hygiene.ps1

# 证据是否绑定当前 HEAD、是否超期、是否缺环境指纹
powershell -NoProfile -File .\scripts\检查\check-evidence-freshness.ps1 -EvidencePath "z_测试反馈"

# 审查记录：三节是否齐全且有内容
powershell -NoProfile -File .\scripts\检查\check-review-record.ps1 -Path "docs\审查记录\<板块>\<文件>.md"

# 小步冒烟：按改动范围跑测试 + lint（不跑全量）
powershell -NoProfile -File .\scripts\冒烟\smoke-backend.ps1 -TestFiles tests\test_qa_certify_mysql.py
powershell -NoProfile -File .\scripts\冒烟\smoke-frontend.ps1 -TestFiles src/features/auth/LoginForm.test.tsx
powershell -NoProfile -File .\scripts\冒烟\smoke-agent.ps1 -TestFiles tests/registry.test.ts
```

## 脚本目录

```text
scripts/
├── 骨架/    scaffold_skill.py（skill 骨架/新建板块）  scaffold_project.py（项目骨架）  install_skill.py（安装）
├── 日志/    new_run_log.py（运行日志 + 问题总结）
├── 压测/    preflight-load-test.ps1（token/后端/worker/端口/访问日志）
├── 冒烟/    smoke-backend.ps1  smoke-frontend.ps1  smoke-agent.ps1
└── 检查/    feature.py  check-repo-hygiene.ps1  check-review-record.ps1  check-evidence-freshness.ps1
```

新增脚本时放进对应目录，并同步 `scripts/骨架/scaffold_skill.py` 的清单与本节。

## 索引：通用

| 主题 | 文件 | 何时读 |
| --- | --- | --- |
| 项目启动 | [项目启动工作流](./references/项目启动工作流.md) | 新项目：提问、推荐方向、建决策日志 |
| 设计流程 | [设计工作流](./references/设计工作流.md) | 功能 → 架构/协议 → 数据库 → UI 四段设计 |
| 数据库设计 | [数据库设计规范](./references/数据库设计规范.md) | 选型、范式、表结构、索引、迁移评审 |
| 知识时效 | [知识时效与检索](./references/知识时效与检索.md) | 版本、API、规范、外部事实拿不准时 |
| 日志与定位 | [日志与问题定位](./references/日志与问题定位.md) | 跑长任务、读日志、定位根因前 |
| 需求对话 | [需求对话协议](./references/需求对话协议.md) | 需求含糊、行为变更、拿不准时 |
| 陌生领域 | [陌生领域方案协议](./references/陌生领域方案协议.md) | 用户不熟领域、需要 3 方案对比与代价时 |
| 新功能流程 | [新功能流程](./references/新功能流程.md) | 从设计到验收再到返工 |
| 架构规范 | [架构规范](./references/架构规范.md) | 动目录、分层、接口、Agent 边界前 |
| 测试层面 | [测试层面与方法](./references/测试层面与方法.md) | 决定测什么、怎么断言 |
| 证据规范 | [证据规范](./references/证据规范.md) | 写验收结论、归档证据前 |
| 文档与忽略 | [文档与忽略维护](./references/文档与忽略维护.md) | 每次改完代码 |
| PR 规范 | [PR规范](./references/PR规范.md) | 提交、推送、提 PR 前 |
| 结构骨架 | [项目结构骨架](./references/项目结构骨架.md) | 新增目录、确认服务边界前 |

## 索引：通用踩坑（按分类）

| 分类 | 文件 |
| --- | --- |
| 压测与容量 | [压测与容量](./references/通用踩坑/压测与容量.md) |
| 数据库与事务 | [数据库与事务](./references/通用踩坑/数据库与事务.md) |
| 前端与 BFF | [前端与BFF](./references/通用踩坑/前端与BFF.md) |
| 流程与工具 | [流程与工具](./references/通用踩坑/流程与工具.md) |
| 环境与数据 | [环境与数据](./references/通用踩坑/环境与数据.md) |

## 索引：板块（非通用）

| 板块 | 入口 | 内容 |
| --- | --- | --- |
| 板块索引 | [板块索引](./references/板块/板块索引.md) | 现有板块、新建规则 |
| 验收整改 | [板块说明](./references/板块/验收整改/板块说明.md) | 验收反馈、BFF 契约、压测口径；[任务食谱](./references/板块/验收整改/任务食谱.md) |

## 增长规则

- **通用知识**：放 `references/` 根目录；一个主题一个文件，不建子目录。
- **通用踩坑**：放 `references/通用踩坑/<分类>.md`，同一根因合并证据，保留适用范围，不写项目结论。
- **板块**：放 `references/板块/<名称>/`，只放非通用内容；`板块说明.md` 写目标、背景、当前状态、入口。
- **新建板块**：`python scripts/骨架/scaffold_skill.py --section <名称>`，再登记到板块索引。
- **决策落库**：项目级决策进 `docs/决策日志/<项目>/`；架构取舍进 `docs/decisions/` ADR；证据进 `docs/审查记录/`。
- **升级条件**：同类问题出现 2 次以上再建板块；单次经验先写通用踩坑，不急着开板块。
- **自我改进**：每月按[知识复核](references/知识复核.md)检查来源、重复和失效项，不直接删除历史。

## 速查表（项目示例，先核对本地脚本与阈值）

| 项 | 值 |
| --- | --- |
| 后端冒烟 | `uv run pytest tests/test_<模块>.py -q` + `uv run ruff check .` + `uv run lint-imports` |
| 前端/Agent | `npm test -- <相关测试文件>` + `npm run lint` + `tsc --noEmit` |
| 隔离库 | `TEST_MYSQL_DATABASE_URL`，库名必须含 `test`，数据带 UUID，不 drop/truncate |
| 压测门禁 | 成功率 ≥99%，P95 ≤800ms，混合 5 条只读路由，100 VU，keep-alive |
| 压测前置 | `UVICORN_ACCESS_LOG=false`，token 剩余 >5 分钟，`serve.py` 多 worker |
| 响应格式 | `{code, data, message}`，字段蛇形，错误码 200/400/401/403/404/500 |
| 跨服务契约 | 唯一人工源 → 生成物入库并随服务部署 → 消费侧启动校验 → 双向契约测试 |
| 会话隔离 | Cookie 名含端口/来源维度；BFF 与守卫共用纯函数；跨端口用例验证互不读取 |
| 路由身份 | 页面显式 mode；标题/数据分支不绑 `me.role`；非目标角色先 403 |
| 提交格式 | `<type>: <简短中文描述>`，type ∈ feat/fix/docs/refactor/test/chore |
| 决策日志 | `docs/决策日志/<项目>/<序号>-<标题>.md`，只追加不覆盖 |

## assets（提前准备的模板）

- [审查记录模板](./assets/审查记录模板.md)：设计依据 / 验证记录 / 决策说明。
- [方案评估模板](./assets/方案评估模板.md)：领域速览 / 三方案对比 / 推荐 / 本机验证 / 代价与确认。
- [问题总结模板](./assets/问题总结模板.md)：每个功能的结论、阻塞、根因与下一步。
- [功能交付模板](./assets/功能交付模板.md)和[示例](./assets/功能交付示例.md)适用于单模型和多模型协作。
- [决策日志模板](./assets/决策日志模板.md)：背景 / 选项与代价 / 结论 / 待验证。
- [ADR模板](./assets/ADR模板.md)：决策、后果、放弃方案、影响面。
- [PR描述模板](./assets/PR描述模板.md)：变更摘要、证据、回滚、未覆盖项。
