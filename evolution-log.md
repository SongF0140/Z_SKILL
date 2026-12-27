# z_SKILL 进化日志

每次使用 skill 后按需追加一行：日期 | skill | 变更摘要 | 变更文件。只有已通过验证的经验才写入。

| 日期 | skill | 变更摘要 | 变更文件 |
| --- | --- | --- | --- |
| 2026-12-07 | 全部 5 个 | 首次安装到 Claude 默认 skills（owner-engineering-playbook / agents-md-guard / dsh-plugin-runtime-diagnosis / lab-report-docx / knowledge-map），每个 skill 内置"进化协议"，新会话使用时核对源目录版本并回写 | 本文件 |
| 2026-12-07 | owner-engineering-playbook | 对 campus-overflow-ai 设计审查后新增 3 条通用踩坑：SSE 续接游标重放、双 BFF 非对称加固、fencing 租约未绑定写路径（容量调用方控制） | references/通用踩坑/前端与BFF.md；references/通用踩坑/数据库与事务.md |
| 2026-12-11 | 全部 | z_SKILL 从 `class/workplace/` 独立到 `D:\Z_SKILL`，纳入独立 git 仓库（原先被父仓库 gitignore 忽略，无版本历史）；新增统一安装器 `install.py`（支持 dsh / claude 两个 scope + 哈希漂移检测）；新增 pre-commit 门禁，改 skill 内容不写本日志即拒绝提交 | install.py；README.md；.gitignore；.githooks/pre-commit；本文件 |
| 2026-12-11 | owner-engineering-playbook | 修搬家后失效的路径推导：`WORKSPACE_ROOT = SKILL_ROOT.parents[2]` 在 `D:\Z_SKILL\engineering\<skill>` 下会算到 `D:\`；改为 `--scope project` 直接取 `Path.cwd()`，不再按层级数推导 | scripts/骨架/install_skill.py |
| 2026-12-11 | owner-engineering-playbook | 同上一条的教训回写：原来的"取 parents[2]"本身就会随目录搬家失效，改为"别数层数，向上找 `.git`/`pyproject.toml` 标志文件" | references/通用踩坑/流程与工具.md |
| 2026-12-11 | owner-engineering-playbook | 结构图里 z_SKILL 不再位于项目仓库内，补一句独立位置与安装方式 | references/项目结构骨架.md |
| 2026-12-11 | 全部 | 首次全量安装到 DSH（`D:\DSH\data\skills`）与 Claude（`~/.claude/skills`），5 个 skill 两侧哈希一致 | install.py |
| 2026-12-11 | 全部 | 修安装器遇到 junction 崩溃：Claude 侧 `owner-engineering-playbook` 原先是指向旧目录 `class\workplace\z_SKILL` 的 junction，`shutil.rmtree` 直接抛 `Cannot call rmtree on a symbolic link`。改为链接只拆链接（`os.rmdir`），不跟进去删目标；顺带消掉了"Claude 一直在加载旧目录"的隐患 | install.py |
| 2026-12-11 | 全部 | 移植性修复：① 实测克隆体发现 `core.hooksPath` 不随 clone 带来，提交门禁在新机器上静默失效 → 新增 `install.py --init` 并在 README 写成第一步；② 去掉 `D:\DSH\data` 硬编码，改为 DSH_HOME + 探测，找不到明确报错；③ 新增 `--dest` 与 trae/codex scope，不再只认 dsh/claude；④ 新增 `.gitattributes` 固定 LF/CRLF，防止钩子被 autocrlf 改成 CRLF 后 sh 报错；⑤ README 去掉 `D:\Z_SKILL` 绝对路径 | install.py；README.md；.gitattributes |
| 2026-12-11 | dsh-plugin-runtime-diagnosis | 两个诊断脚本去掉写死的 `D:\DSH\data` 和 gh 路径：改为 DSH_HOME 优先、常见位置探测、找不到给明确提示退出；gh 改为 PATH 优先 | scripts/diagnose-superagent.ps1；scripts/restore-superagent-gh.ps1 |
| 2026-12-11 | 全部 | 按真实用法（克隆后丢给 codex/claude 说"帮我装"）做适配：① 新增 `INSTALL.md`，写给 Agent 看的三步 + python 探测 + 失败对照 + "不要手工 cp / 不要改副本"；② 新增 `AGENTS.md` 指向 INSTALL.md（Codex 类 agent 进仓库先读它）；③ `install.py` 新增 `--scope auto` 并设为默认，自动探测 dsh/claude/codex/trae 后全部安装，探测不到则明确报错要求指定 | INSTALL.md；AGENTS.md；install.py；README.md |
| 2026-12-11 | owner-engineering-playbook | **把"每次会话生效"的协议移出 skill**：skill 是按需加载的，模型不加载它协议就不存在，"未加载即违规"这句无法执行。协议正文抽到 `protocol/开场协议.md`，新增 `install.py --protocol` 写进 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`（标记块幂等，不覆盖用户已有内容），DSH 按工作区加载故支持 `--workspace`。SKILL.md 只留项目内细则 | protocol/开场协议.md；install.py；engineering/owner-engineering-playbook/SKILL.md |
| 2026-12-11 | 全部 | 职责分离：仓库根 `AGENTS.md` 只讲"仓库怎么装怎么改"（会引向 INSTALL.md），协议归 `protocol/` 与全局指令文件，两者标题与首段互相点明边界，避免两套"agent 须知"同名混淆 | AGENTS.md |
| 2026-12-11 | knowledge-map | 按"薄正文 + references"重构：SKILL.md 9045 → 2980 字节（-67%），11 个二级标题收敛到 5 个；绘图参数、笔记模板、坑表分别拆进 references/绘图与布局.md、笔记结构与链接.md、常见坑与验收.md。同时修掉原文重复出现的"### 第一步：拆领域"标题。原文备份在 `.archive/knowledge-map/SKILL-20261211-orig.md` | knowledge/knowledge-map/** |
| 2026-12-15 | knowledge-map | 取消数量配额，新增概念边界、条件与证据校验及关系图模式，保留领域导航 | knowledge/knowledge-map/**、tests/test_map.py |
| 2026-12-15 | owner-engineering-playbook | 将判别方法用于排障，区分进程成功、副本一致与实际生效 | engineering/owner-engineering-playbook/SKILL.md |
| 2026-12-15 | owner-engineering-playbook | 按风险分级验收，区分项目示例与通用规则，增加只读知识复核和退役流程 | protocol/开场协议.md、SKILL.md、references/知识复核.md、tools/review_knowledge.py |
| 2026-12-18 | orca-multi-model | 新增 Orca 四模型协作与单技能安装。离线复现了同轮换规格和空验收项仍能生成任务书，改为检查摘要、编号与正文。Orca 1.4.312 实测 DSH 返回提供方和模型组成的数组字符串，按完整 ID 核对。10 项专项测试和本机 doctor 通过，未做真实派工和桌面实测。 | engineering/orca-multi-model/、install.py、tests/test_orca_multi_model.py、tests/test_install.py、README.md、INSTALL.md |
| 2026-12-18 | orca-multi-model | 分级选角、初验隐藏实现方案、按共同提交预览独立工作树、两次失败复盘与三次阻断。用临时项目和五项历史场景验证，独立记录模型试验，未派工。 | engineering/orca-multi-model/、evals/、tests/test_orca_multi_model.py、tests/test_lab.py、.github/workflows/quality.yml |
| 2026-12-18 | knowledge-map | 旧导航生成器直接重写同名文件，现拒绝覆盖。学习模式只读旧图、增量写独立轨迹，保留人工修改。两个真实主题的六张图在临时副本测试中哈希未变。 | knowledge/knowledge-map、tests/test_learning.py、evals/learning.py |
| 2026-12-18 | good-learning | 整合 MIT 应试模块与六模式单题校准，新增分类、组合与定向保留旧链接迁移。 | workflows/learning/good-learning、protocol、registry、install.py、tools、tests |
| 2026-12-18 | domain-learning | 将选择、解释、反例和迁移复测接入非应试教学，按证据跟踪七日复测。 | workflows/learning/domain-learning、evals、tests/test_outcomes.py |
| 2026-12-18 | study-material-workflow | 按本库学习入口转交，不再优先使用旧的外置应试路径。 | knowledge/study-material-workflow |
| 2026-12-18 | mechanical-design | 将对称双孔板的尺寸约束与软件命令分离，添加设计变式。 | domains/mechanical-engineering/mechanical-design |
| 2026-12-18 | cad-sketch | 加入可重跑的参数化 SVG 练习，验证两种板宽和孔相切等非法输入。 | applications/cad/cad-sketch、tests/test_plate.py |
| 2026-12-18 | good-learning | 引入李继刚 md 分支 c84ca0d 的五个方法及 MIT 许可，统一保存位置，校验文件摘要和篡改拒绝。 | workflows/learning/good-learning、tests/test_ljg.py |
| 2026-12-18 | domain-learning | 教学按需读伴读、拆概念、机制、地图和体验教学方法，沿用同课目标。 | workflows/learning/domain-learning/SKILL.md |
| 2026-12-18 | study-material-workflow | 已取到正文的学习任务从来源定位转入伴读、关系判断和练习。 | knowledge/study-material-workflow/SKILL.md |
| 2026-12-18 | knowledge-map | 新增带条件和依据的关系记录，临时库验证更新关系保留旧图与掌握度，错误引用被拦截。 | knowledge/knowledge-map、tests/test_ljg.py |
| 2026-12-18 | owner-engineering-playbook | 将需求简报并入单份交付模板，修正重复提问和自动提交冲突。补充白话复述、术语、理想结果与证据。缺少覆盖的验收项由脚本拦截。 | protocol、engineering/owner-engineering-playbook、tests/test_feature.py |
| 2026-12-18 | orca-multi-model | 直接读取统一交付单。临时空项目曾因 briefs 父目录缺失而失败，补建目录后实现者和验收者可按同一份标准分开交接。 | engineering/orca-multi-model、tests/test_feature.py |
| 2026-12-18 | orca-multi-model | Fable 开始产品设计或切换新想法时先原样询问是否采访，续谈和执行不重复问。同步全局协议、技能入口与启动提示。 | protocol/开场协议.md、engineering/orca-multi-model/ |
| 2026-12-18 | orca-multi-model | 旧默认让紧耦合功能多一次交接。默认改为全栈交付和独立验收，显式 full 才拆分。事前独立提案与质疑单列，L3 复核核对同一构建。岗位盲测分开统计漏检和误报，收益待实测。 | engineering/orca-multi-model、tests/test_orca_multi_model.py、evals/roles.py、tests/test_roles.py |
| 2026-12-18 | good-learning | 新增学习成果向专业领域工作流线演进的沉淀路径，明确经实战验证与用户授权后才进入 domains/，个人学习记录不进技能源库。 | workflows/learning/good-learning/SKILL.md、domains/README.md、protocol/开场协议.md |
| 2026-12-18 | good-modeling | 新增 3D 建模与成片统一入口及 pipeline.py：支持代做/陪做/教学三模式、按作品类型路由 Sculta 与 Blender、Orca 岗位映射，并拦截未填占位符和待确认设计推测。 | domains/3d-art/good-modeling/、registry/catalog.json、tests/test_modeling.py |
| 2026-12-18 | concept-to-3d | 新增原画视觉拆解与粗模 Blockout 技能，强制将单张原画未展示结构标为设计推测交由原作者选定，确认轮廓后再进入精细建模。 | domains/3d-art/concept-to-3d/SKILL.md |
| 2026-12-18 | technical-art | 新增 3D 技术美术技能与工具参考，梳理 Sculta 与 Blender MCP 选型、资产技术检查清单，并登记 connectors/3d 只读连接器探测。 | domains/3d-art/technical-art/、connectors/3d/catalog.json、tests/test_connectors.py |
| 2026-12-18 | animation-director | 新增绑定测试、分镜预演 Playblast、单帧定调与序列帧渲染成片流程，防止未确认节奏直接高成本渲染返工。 | domains/3d-art/animation-director/SKILL.md |
| 2026-12-18 | knowledge-map | 去掉 gen_knowledge_map.py 多余 shebang（始终用 python 调用，文件无执行位），修复 CI EXE001；新增根级 ruff.toml 固定 target-version=py310，避免 3.13 任务按解释器推断版本误报 UP017 而破坏 3.10 兼容。 | knowledge/knowledge-map/scripts/gen_knowledge_map.py、ruff.toml |
| 2026-12-18 | embedded-dev | 基于个人嵌入式与通信协议笔记脉络新增嵌入式领域轻量探索起步技能及只读连接器，预留后续随实战演进的空间。 | domains/embedded-hardware/embedded-dev/SKILL.md、connectors/embedded/catalog.json、registry/catalog.json |
| 2026-12-18 | embedded-dev | 将固件、总线和 Qt 上位机笔记提炼为按症状排查与离线回放步骤。IDF 任务栈按字节核对，Qt 官方 MCP 缺版时按实际 Kit 查本地文档。新增只读主题索引和 qmake6 探测。 | domains/embedded-hardware/embedded-dev/、connectors/embedded/catalog.json、tests/test_embedded.py、tests/test_connectors.py |
| 2026-12-18 | embedded-dev | 参考 ESP32 Workbench、embeddedskills、Qt C++ 审查方法，新增只读的引脚与分区核对、崩溃构建匹配、串口与 CAN 记录分析和对象生命周期检查。记录上游版本，未安装插件。 | domains/embedded-hardware/embedded-dev/references/review.md、tests/test_embedded.py |
| 2026-12-18 | embedded-dev | 新增 STM32F103C8 与 Keil SPL 排查入口，区分 HAL 和 LL。补充 UART 自环、RS-485 换向、Modbus RTU 功能码 03 离线校验和 CAN 回环与双节点验证。 | domains/embedded-hardware/embedded-dev/references/、domains/embedded-hardware/embedded-dev/scripts/rtu.py、tests/test_embedded.py |
| 2026-12-15 | owner-engineering-playbook | 本轮实战踩坑回写：校验层序（放宽上限没解决问题，该改的是归一放在 schema 之前）、按 zod issue code 分级降级（类型错可降级 / 越界必须硬失败）、幂等分支吞掉状态不一致、收尾三件事原子性、部署目录落后仓库的全量对齐、远程长脚本走 base64 分块、低配机构建堆上限 | references/通用踩坑/流程与工具.md |
| 2026-12-15 | owner-engineering-playbook | 数据库侧：唯一键冲突冒 500、审批状态与执行结果不一致被静默返回 200、收尾三写非原子、凭记忆猜表名列名 | references/通用踩坑/数据库与事务.md |
| 2026-12-15 | owner-engineering-playbook | 环境侧：只同步改动文件的部署陷阱、远端执行通道对引号换行的处理、raw.githubusercontent 超时改 contents API、生产环境无 pytest、Verification 脚本必须自带还原 | references/通用踩坑/环境与数据.md |
| 2026-12-15 | owner-engineering-playbook | BFF 流式：event-stream 被契约判定拦成 502、流式路由复用 60s 超时、代理缓冲导致一次性吐完 | references/通用踩坑/前端与BFF.md |
| 2026-12-15 | owner-engineering-playbook | 日志定位：按事件名而非错误类型分组（同一错误类型跨事件复用会串台）、软失败要单独计数、单条日志不足时回查落库字段；新增「端到端验证要打真实入口」一节 | references/日志与问题定位.md |
| 2026-12-16 | demo-video | 新增技能：把 CampusOverflow 结项演示视频的制作与三轮返修沉淀为「演示视频」技能——先写词再录；提权交互桌面 + mss 区域抓帧；旁白按动作拆句、逐句落位并自检重叠/空档（最长 3.1s）；底部 120px 黑带单行字幕（像素抽检）；失败功能分段补录 + 同页同态衔接；逐 0.5s 旁白/截断核对 | documents/demo-video/**、README.md |
| 2026-12-16 | demo-video | 讲清边界：本技能是真机录屏（画面 100% 来自真实系统操作）+ TTS 配音 + 字幕，不是 AI 生成视频/文生视频/数字人；AI 只用于台词、配音与校验；补「录屏 vs 生成视频」对照、为何结项验收必须录屏、对流程的影响 | SKILL.md、references/02-录屏与现场.md、references/05-案例-CampusOverflow.md、README.md |
| 2026-12-17 | study-material-workflow | 新增学习素材入口：复用视频笔记和文档读取，串联 knowledge-map 与 good-learning，保留来源定位和依赖降级路径。 | knowledge/study-material-workflow/SKILL.md |
| 2026-12-19 | orca-multi-model | 融合本地多模型编排 SOP，按影响选路，区分代码审查与黑盒初验，隔离 omp 和 Orca 授权。 | engineering/orca-multi-model/、tests/test_orca_sop.py |
| 2026-12-19 | embedded-dev | 融合 Soul454/mcu-firmware-skill 的固件验证方法，新增可选七层静态初筛和正反例。 | domains/embedded-hardware/embedded-dev/、tests/test_embedded_layers.py |
| 2026-12-19 | embedded-dev | 从 Qt 与视觉适配切入，加入七层 C 工程、模拟硬件、交叉构建、容量门禁、工具诊断与故障定位。验证 MinGW 的 ARM 链接模式，未上板。 | domains/embedded-hardware/embedded-dev/、tests/test_embedded_lab.py |
| 2026-12-19 | orca-multi-model | 补充跨 CLI 文本任务依赖调度、受控分享、用量与成本记录、取消和失败隔离，新增离线回放及本地子进程测试。 | engineering/orca-multi-model/、tests/test_orca_dispatch.py |
| 2026-12-19 | embedded-dev | 增加分段串口回执、错误校验静默与观察窗口核验，Qt 命令行显式输出结果。 | domains/embedded-hardware/embedded-dev/assets/vision-link/、tests/test_embedded_lab.py |
| 2024-12-18 | owner-engineering-playbook | 融合 awesome-design-md 和 OpenUI 理念，在 UI 设计阶段增加视觉设计系统部分，新增 DESIGN.md 模板、视觉设计系统参考文档和 awesome-design-md 快速索引 | references/视觉设计系统.md, references/awesome-design-md索引.md, assets/DESIGN.md模板.md, references/设计工作流.md |
| 2026-12-18 | embedded-dev | 新项目优先 CubeMX 与 Qt 6 CMake，保留既有工具链。按编号提炼 19 项 CC3200 实验证据，单列三项仅有方案的实验，报告与答辩沿用同一证据。 | domains/embedded-hardware/embedded-dev/、tests/test_embedded.py、tests/test_interaction.py |
| 2026-12-18 | good-learning | 区分短稿、模拟答辩和系统备考，教学沿用本课校准。补充从代码到现象的口头说明与追问方法。 | workflows/learning/good-learning/SKILL.md、workflows/learning/good-learning/references/答辩.md |
| 2026-12-18 | good-modeling | 复核作品与术语查询直接处理，实作只补分工和创作意图的缺口。 | domains/3d-art/good-modeling/SKILL.md |
| 2026-12-18 | owner-engineering-playbook | 补充 Qt 6 通用项目构建偏好，新建默认 CMake，保留明确指定和既有工程的方式。 | engineering/owner-engineering-playbook/SKILL.md |
| 2026-12-19 | embedded-dev | 深度融合 LeoKemp223/embed-ai-tool（工程画像契约、7 类失败分流、GDB 条件断点决策树、RTOS 内核符号、逻辑分析仪/串口 Shell 核查、MISRA-C 2012 速查），新增离线 GCC/Keil `.map` 内存与增量报告脚本。 | domains/embedded-hardware/embedded-dev/references/embed-toolchain.md、domains/embedded-hardware/embedded-dev/scripts/map_report.py、domains/embedded-hardware/embedded-dev/SKILL.md、tests/test_embedded_map.py |
| 2026-12-19 | embedded-dev | 修复 CI windows-latest 下 8.3 短路径（RUNNER~1）被 `folder.resolve() != folder` 误判为链接的问题，改为逐级检查 symlink/junction；将 `test_embedded_map.py` 改为 `unittest.TestCase` 以纳入 CI 发现执行。 | domains/embedded-hardware/embedded-dev/scripts/mcu.py、tests/test_embedded_map.py |
| 2026-12-21 | logisim-cpu-lab | 新增 Logisim 2.7.1 计组与数电实验生产线技能：沉淀 10px 网格、多输入 OR/NOR 门引脚偏移、Decoder disabled=0、高耦合子电路复用与 18 条踩坑清单，提供 `.circ` 静态巡检、标准 9 项工具栏补全及遵循 humanizer-zh 的 `.docx` 实验报告巡检与定点润色脚本。 | domains/embedded-hardware/logisim-cpu-lab/、registry/catalog.json、tests/test_logisim_cpu_lab.py |
| 2026-12-22 | logisim-cpu-lab | 沉淀实连 CLK 与零隧道直连规范：要求被复用子电路暴露真实 CLK 输入 Pin（禁用隐藏 Clock）、优先正交直连避免隧道孤岛，在 `audit_circ.py` 中新增子电路隐藏 Clock 拦截并补 5 条踩坑记录与单元测试。 | domains/embedded-hardware/logisim-cpu-lab/、tests/test_logisim_cpu_lab.py |
| 2026-12-26 | embedded-dev | 接入天空星 STM32F407VET6 的本地工程、板图和编译记录。两份 SHT20 的 SCL/SDA 定义不同，按例程分别定位。增加只读查询与缺件、错板、越界测试。 | domains/embedded-hardware/embedded-dev/、tests/test_embedded_skystar.py |
| 2026-12-26 | embedded-dev | 对齐 DSH `dsh-firmware`（兼容旧 `.dsh-stm32`/`stm32_*`）口径，补充底层共用与 Keil/CMake 双后端、桌面壳边界及 CLI 版本分叉提示。 | domains/embedded-hardware/embedded-dev/SKILL.md、domains/embedded-hardware/embedded-dev/references/stm32.md |
| 2026-12-26 | embedded-dev | 基于 ST AN2586/AN4488 与 GitHub 开源 bring-up 清单（`donghuixin/low-power-iot-hardware-design`、`tocksin/placard`、`Pikafu/pcb_design`），补齐上电、接线、5V 容忍、防倒灌与感性负载防烧板核对单。 | domains/embedded-hardware/embedded-dev/references/power-safety.md、domains/embedded-hardware/embedded-dev/SKILL.md |
| 2026-12-26 | embedded-dev | 在防烧板核对单中补齐嵌入式 Linux 开发板/SoC（树莓派/香橙派/RK3506/i.MX）专项：`1.8V/3.3V` 电平与串口陷阱、PMIC 时序与禁双路供电、CSI/DSI FPC 禁热插拔、散热/电源功率、`sync; poweroff` 及 `dd`/`RKDevTool`/`i2cset` 防损。 | domains/embedded-hardware/embedded-dev/references/power-safety.md、domains/embedded-hardware/embedded-dev/SKILL.md |
| 2026-12-26 | owner-engineering-playbook | 将首屏任务、设计值来源和实测例接入 UI 设计。修正助手会自动遵循文件的假设、18px 与 18pt 混用及白字主按钮对比不足。区分 WCAG 2.2 AA 目标尺寸及例外与 48px 触控建议。 | references/设计工作流.md、references/视觉设计系统.md、assets/DESIGN.md模板.md |
| 2026-12-27 | protocol | 缩短常驻规则，按需读取细则。授权内修复并复测，保留关键决定和高风险边界。同步时保留协议段外的换行、空格和并发编辑。 | protocol/开场协议.md、AGENTS.md、README.md、INSTALL.md、install.py、tests/test_interaction.py、evals/interaction.md |
| 2026-12-27 | owner-engineering-playbook | 合并工程判断和验收入口，按需读取案例、工具与模板。已定方向直接推进，保留接口、权限和可复核证据。 | SKILL.md、assets/方案评估模板.md、references/项目结构骨架.md、项目启动工作流.md、需求对话协议.md、陌生领域方案协议.md、设计工作流.md、新功能流程.md、知识复核.md、知识时效与检索.md、证据规范.md、文档与忽略维护.md、PR规范.md |
| 2026-12-27 | orca-multi-model | Fable 新产品开场原文移到按需读取的参考。续谈和执行不重问，区分本地修复与再次派工。 | SKILL.md、references/fable.md |
| 2026-12-27 | agents-md-guard | 精简重复检查项，按项目现状选择验证方式。说明暂存路径筛选和工作区读取的区别，将创建标记放到 metadata。 | SKILL.md、references/接入与运行.md |
| 2026-12-27 | good-learning | 合并单题校准与续课说明。用户可跳过，课程中仅在获准后写入个人库。 | SKILL.md |
| 2026-12-27 | knowledge-map | 区分只读续接、对话内画图和获准落盘。写后读回，按需呈现变化，保留掌握度证据要求。 | SKILL.md |
| 2026-12-27 | good-modeling | 陪做保留预览、回退与阶段确认，按需讲术语。学习记录和派工分别遵守授权范围。 | SKILL.md |
| 2026-12-27 | dsh-plugin-runtime-diagnosis | 压缩触发说明，将创建标记放到 metadata 以兼容技能校验。 | SKILL.md |
| 2026-12-27 | lab-report-docx | 压缩触发说明，保留课程版式与核对要求。将创建标记放到 metadata，按仓库规则使用 LF。 | SKILL.md |
| 2026-12-27 | logisim-cpu-lab | 本轮仅精简入口描述并将创建标记放到 metadata，保留实验与报告流程。 | SKILL.md |
| 2026-12-27 | logisim-cpu-lab | 补记已有排障清单第 24–26 项，涵盖四向导线交汇、长线穿过端口和 32 位输出引脚重叠。 | domains/embedded-hardware/logisim-cpu-lab/references/02-踩坑清单.md |
| 2026-12-27 | agents-md-guard | 吸收 `@poteto` 与 `pstack`（`no-prose`/`correct`）：补充修复层级优先级、存量文本三分法（含红线保护）与例外三件套。 | engineering/agents-md-guard/references/约束到校验映射.md |
| 2026-12-27 | owner-engineering-playbook | 吸收 `@poteto` 与 `pstack`（`sharpen`/`reframe`/`create-formal-verification-skill`/`explain-the-number`）：补目标与过程分离、需求深化、进阶验证选型表及测量三问。 | engineering/owner-engineering-playbook/references/需求对话协议.md、engineering/owner-engineering-playbook/references/测试层面与方法.md |
| 2026-12-27 | agents-md-guard | 修复 pattern 检查零匹配静默通过的空真问题（默认失败，须显式 `allow_empty`），并报告扫描文件数及补齐单测。 | engineering/agents-md-guard/scripts/run_constraints.py、tests/test_agents_md_guard.py |
| 2026-12-27 | orca-multi-model | 吸收 `pstack`（`worker.md` 与 `interrogate`）：明确以冻结 AC 为唯一验收门槛，缺陷须附可重跑命令与实测/预期输出。 | engineering/orca-multi-model/assets/evaluator.md |
| 2026-12-27 | agents-md-guard | 修复 `run_constraints.py` 先计入 `seen_files` 再 `exclude` 导致的零扫描误报通过漏洞，并修复 `matches_any` 中 `**/` 与 `Path.glob` 不一致（Python 3.10 兼容），补齐单测。 | engineering/agents-md-guard/scripts/run_constraints.py、tests/test_agents_md_guard.py |
| 2026-12-27 | orca-multi-model | 将冻结 AC 为唯一门槛、基线旧问题单行报备及实跑缺陷举证纪律同步至复核与实现者角色模板。 | engineering/orca-multi-model/assets/reviewer.md、engineering/orca-multi-model/assets/implementer.md、engineering/orca-multi-model/assets/frontend.md |
| 2026-12-27 | dsh-plugin-runtime-diagnosis | 瘦身并修复结构错误（重复 `## 排查流程`、`六个`与实际十个陷阱不符）：将 ①–⑩ 细则拆入 `references/已验证陷阱.md`（保留验收清单、自愈脚本与装包日志位置），入口 `SKILL.md` 10,436 → 2,855 B（-72.6%）；隔离 A/B/C 消融（同模型家族 `gemini-helium-xhigh`，transcript 验真）：B 与 A 同为 8/8 且确实打开参考文件，C 仅 3/8。 | engineering/dsh-plugin-runtime-diagnosis/SKILL.md、engineering/dsh-plugin-runtime-diagnosis/references/已验证陷阱.md |
| 2026-12-27 | orca-multi-model | 落地非 `workflows/learning/` 层独立注释复核方案（5 条留存白名单、禁止作者自审）：新增 `references/注释复核.md` 并接入 `SKILL.md`/`assets/reviewer.md`，删除已被 `test_fresh_review_on_same_build` 锁定的 `team.py` 注释。 | engineering/orca-multi-model/references/注释复核.md、engineering/orca-multi-model/SKILL.md、engineering/orca-multi-model/assets/reviewer.md、engineering/orca-multi-model/scripts/team.py |
| 2026-12-27 | agents-md-guard | 在约束映射表中登记非 `learning` 层 Python 分隔横幅注释拦截规则（由 `tools/check_structure.py` 执行并排除 `workflows/learning/`）。 | engineering/agents-md-guard/references/约束到校验映射.md |
| 2026-12-27 | demo-video | 按独立注释复核清理 `check_audio.py`、`check_subs.py`、`grab_rec.py` 的 4 条分隔横幅与叙事注释，保留公开契约文档注释。 | documents/demo-video/scripts/check_audio.py、documents/demo-video/scripts/check_subs.py、documents/demo-video/scripts/grab_rec.py |
| 2026-12-27 | lab-report-docx | 按独立注释复核清理 `audit_report.py`、`build_report.py`、`check_report.py`、`patch_para.py` 中的分隔横幅、编号步骤、过期/叙事注释；保留 OOXML/python-docx 外部怪癖与 `# noqa: E402` 指令，并将未测约束单独报备。 | documents/lab-report-docx/scripts/audit_report.py、documents/lab-report-docx/scripts/build_report.py、documents/lab-report-docx/scripts/check_report.py、documents/lab-report-docx/scripts/patch_para.py |
| 2026-12-27 | lab-report-docx | P1/P2 收尾：新增 `requirements.txt` 与无 Word 依赖单测 `tests/test_lab_report_docx.py`（覆盖七章/`--chapters`、直引号保护、日期重建、`w:sectPr` 保留与 `--keep-pdf`）；修 `check_report.py` 死旗标、裸 `# noqa` 与 docstring 漂移；`audit_report.py` 支持 `--chapters` 解耦工科默认七章并写清证据分级范围；删去已测的 `build_report.py` 两条约束注释。 | documents/lab-report-docx/requirements.txt、documents/lab-report-docx/SKILL.md、documents/lab-report-docx/scripts/audit_report.py、documents/lab-report-docx/scripts/check_report.py、documents/lab-report-docx/scripts/build_report.py、tests/test_lab_report_docx.py |
| 2026-12-27 | orca-multi-model | 为 `dispatch.py` 的 `cli()` 补齐可信原生可执行文件安全单测（拒绝相对路径、异名、注入参数与非白名单 `.cmd` 包装），锁牢后移除最后一条待测约束注释。 | engineering/orca-multi-model/scripts/dispatch.py、tests/test_orca_dispatch.py |
| 2026-12-27 | owner-engineering-playbook | 吸收 LINUX DO #1782304 与关联前帖 #604327 的演示文稿方法，补充四段流水线、Bento 网格规则、SVG/HTML/python-pptx 选型与中文折行/模板/离线验收清单。 | engineering/owner-engineering-playbook/references/演示文稿与信息排版.md、engineering/owner-engineering-playbook/SKILL.md、engineering/owner-engineering-playbook/references/视觉设计系统.md |
| 2026-12-27 | owner-engineering-playbook | 完成 #1782304 与 #604327 全文逐字复读、楼主 20 条回帖及 16 张静态配图核查，补充 PPT 前置判断、选择题需求单、占位框防幻觉闸门、禁 HTML→SVG、算法原位替图与撞字/冒号/小字/Emoji 验收项。 | engineering/owner-engineering-playbook/references/演示文稿与信息排版.md |
| 2026-12-27 | ppt-craft | 新增独立 PPT 技能：以 deck.json 为单一真相源，提供 init/inspect-template/check/build/audit 确定性工具链，内置 12 种页型、4 套 WCAG 主题、a:ea 东亚字体绑定、原生图表/表格、策划稿线框模式、离线 HTML 预览与 PowerPoint COM 导图验收。 | documents/ppt-craft/、registry/catalog.json、deliverables/README.md、tests/test_ppt_craft.py |
| 2026-12-27 | ppt-craft | 新增 `requirements.txt`；按独立注释复核清理 `ppt_kit.py` 19 条叙事/分隔/过期注释与内部 docstring（保留 OOXML `a:ea` 与 `a:effectRef` 外部怪癖及 CLI docstring），并将 `shape_type == 13` 与 `32` 编码为 `MSO_SHAPE_TYPE.PICTURE` 与 `PP_SAVE_AS_PDF`。 | deliverables/ppt-craft/requirements.txt、deliverables/ppt-craft/SKILL.md、deliverables/ppt-craft/scripts/ppt_kit.py |
| 2026-12-27 | 全部 | 完成 9 个旧 2 层目录技能的物理路径收口（对齐 `registry/catalog.json`）：`knowledge/*`→`workflows/learning/*`、`engineering/{agents-md-guard,owner-engineering-playbook}`→`workflows/development/*`、`engineering/orca-multi-model`→`workflows/collaboration/*`、`engineering/dsh-plugin-runtime-diagnosis`→`connectors/runtime/*`、`documents/*`→`deliverables/*`；修复 `team.py` 跨目录引用、`约束到校验映射.md` 相对链接、仓内/CI/测试/文档及 `Z_ROOT` 与 Obsidian 活跃引用，并重链 5 个客户端的全部 45 个联接。 | workflows/、connectors/runtime/、deliverables/、domains/、README.md、AGENTS.md、INSTALL.md、.github/workflows/quality.yml、evals/、tests/ |
| 2026-12-27 | ppt-craft | 将 `validate_deck` 禁用 Emoji 校验从标题/徽章/标签扩展至全部可见正文与列表/表格/图表字段（跳过路径、版式标识与 `notes`），并补齐单测。 | deliverables/ppt-craft/scripts/ppt_kit.py、tests/test_ppt_craft.py |
| 2026-12-27 | owner-engineering-playbook | 修复迁入 `workflows/` 后暴露的 4 个历史脚本 35 项 Ruff 告警（Python 3.10 类型注解、导入整理、精确异常、`check=False`、带时区日期），并将 CI 与 README 的 `ruff check` 恢复覆盖完整 `workflows/`。 | workflows/development/owner-engineering-playbook/scripts/design_lint.py、design_wizard.py、日志/new_run_log.py、骨架/scaffold_skill.py、.github/workflows/quality.yml、README.md |
| 2026-12-27 | owner-engineering-playbook | 沉淀本轮提交与目录迁移踩到的 7 类真实坑（并发 `evolution-log.md` 交错行、拆分路径/`parents[N]`、悬空联接、Ruff glob 扩张、`--index` 视图、PowerShell 引号剥离、unittest/代理推送）。 | workflows/development/owner-engineering-playbook/references/通用踩坑/流程与工具.md |
| 2026-12-27 | agents-md-guard | 接入两枚配套维护脚本 `tools/stage_safe.py`（默认预览、按标记分离暂存/重排 `evolution-log.md`）与 `tools/check_migration_refs.py`（查斜杠/编码/拆分字面量与失效 `file:///` URL），并补齐单测。 | tools/stage_safe.py、tools/check_migration_refs.py、tests/test_repo_maintenance.py、workflows/development/agents-md-guard/SKILL.md |
