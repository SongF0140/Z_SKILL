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


