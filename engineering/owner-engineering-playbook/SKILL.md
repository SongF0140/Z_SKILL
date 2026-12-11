---
name: owner-engineering-playbook
description: Owner's engineering judgment, project kickoff and PR workflow with self-check scripts. Use at session start, when starting a new project, judging acceptance failures, or preparing a PR. Do not use for generic coding help.
---

# 业主工程判断手册

只放硬规则、速查与索引；通用知识在 `references/` 根目录，通用踩坑按分类放 `references/通用踩坑/`，项目专属内容放 `references/板块/`。

## 开场协议（每次会话先做）

1. 先问：这次想做什么项目或改动？谁用？在什么场景下用？
2. **新项目**：读 [项目启动工作流](./references/项目启动工作流.md)——先推荐 3 个方向，讨论收敛后建 `docs/决策日志/<项目>/`，再进入需求对话。
3. **已有项目**：先读 `docs/决策日志/` 最新一条与 `specs/status.md`，再判断走哪条路径。
4. **先核对再设计**：涉及版本、API、规范、云服务限制时，先按 [知识时效与检索](./references/知识时效与检索.md) 查官方文档并标注来源。
5. **陌生领域**：用户不熟但要做功能时，先走 [陌生领域方案协议](./references/陌生领域方案协议.md)——3 个差异化方案、写明代价、给本机验证，结尾固定“回复 1/2/3 或‘好的，继续’”。
6. **路径选择**：新功能设计 → [设计工作流](./references/设计工作流.md)；需求不清 → [需求对话协议](./references/需求对话协议.md)；故障排查 → [任务食谱](./references/板块/验收整改/任务食谱.md)；准备提交 → [PR 规范](./references/PR规范.md)。
7. **提前加载**：安装到自动加载目录，或会话开始先读本文件。

```powershell
python .\scripts\骨架\install_skill.py --check          # 查看是否已安装
python .\scripts\骨架\install_skill.py                  # 安装到 Trae 用户级（~/.trae-cn/skills）
python .\scripts\骨架\install_skill.py --scope claude   # 安装到 Claude Code（~/.claude/skills）
python .\scripts\骨架\install_skill.py --scope project  # 安装到当前仓库 .trae/skills
```

## Claude Code 工作流约定（每次会话生效）

1. **开场加载**：先读本文件与 `specs/status.md`；已有项目再读最近一条 ADR/决策。未加载就动手视为流程违规。
2. **改前披露**：写代码前列出本次读了哪些 `specs/`、`docs/`、`.trae/rules/` 文档，并指明实现依据的条目。
3. **小步闭环**：一个板块完成即冒烟（相关测试 + lint）→ 停下等审查；不连续推进多个板块。
4. **决策落库（不在本 skill 内）**：项目级决策写 `docs/decisions/` ADR；证据与验证写 `docs/审查记录/<板块>/`；需求写 `specs/requirements/`；进度只写 `specs/status.md`。本 skill 只沉淀可复用判断与踩坑，不复述项目结论。
5. **改完即更新 skill**：每次踩坑或形成新判断，当天追加到对应 `references/通用踩坑/<分类>.md`（现象 → 根因 → 对策）；同类问题出现 2 次以上再建板块。
6. **提交纪律**：只有所有者明确说“提交”才提交；提交信息 `<type>: <简短中文描述>`。

## 硬规则（违反即返工）

1. 先有证据再下结论：没有可复核命令输出，只能写“阻塞”，不能写“通过”。
2. 区分产品缺陷与测试口径：符合 spec 的实现不为了让测试变绿而修改。
3. 契约先定后改：投票=同值取消/异值改票；认证=幂等；写进结论与测试。
4. 安全必须阻断：伪造 JWT、越权、5xx 内部信息一律拒绝或脱敏，不只记日志。
5. 容量不写死：worker 按可用 CPU/内存探测后计算；超时只能做保护，不能当容量方案。
6. 只在所有者明确说“提交”时提交；所有者自己的改动不进提交。
7. 一个事实只写一处：进度→`specs/status.md`，决策→`docs/决策日志` 或 ADR，证据→`docs/审查记录/`。
8. 知识可能过时先检索：版本、API、规范、云服务限制以官方文档为准，回复与决策日志标注来源与日期。
9. 陌生领域必须多方案：至少 3 个差异化方案 + 代价 + 本机验证计划 + 固定选择入口，不只给一个答案。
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
└── 检查/    check-repo-hygiene.ps1  check-review-record.ps1  check-evidence-freshness.ps1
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
- **通用踩坑**：放 `references/通用踩坑/<分类>.md`，只追加“现象 → 根因 → 对策”，不写项目结论。
- **板块**：放 `references/板块/<名称>/`，只放非通用内容；`板块说明.md` 写目标、背景、当前状态、入口。
- **新建板块**：`python scripts/骨架/scaffold_skill.py --section <名称>`，再登记到板块索引。
- **决策落库**：项目级决策进 `docs/决策日志/<项目>/`；架构取舍进 `docs/decisions/` ADR；证据进 `docs/审查记录/`。
- **升级条件**：同类问题出现 2 次以上再建板块；单次经验先写通用踩坑，不急着开板块。
- **自我改进**：每次踩坑后当天补一条；每月回看一次板块状态与失效条目，删掉被取代的内容。

## 速查表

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
- [需求简报模板](./assets/需求简报模板.md)：grill 结束后的固定格式。
- [决策日志模板](./assets/决策日志模板.md)：背景 / 选项与代价 / 结论 / 待验证。
- [ADR模板](./assets/ADR模板.md)：决策、后果、放弃方案、影响面。
- [PR描述模板](./assets/PR描述模板.md)：变更摘要、证据、回滚、未覆盖项。
