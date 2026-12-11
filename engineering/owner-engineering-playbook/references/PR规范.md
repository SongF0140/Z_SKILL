# PR 规范

## 1. 提交前

```powershell
powershell -NoProfile -File .\scripts\检查\check-repo-hygiene.ps1
git status --short
git diff --stat
```

- 确认没有把所有者自己的改动（如 `frontend/next.config.ts`）带入。
- 确认没有密钥、日志、数据库文件、外部验收资料被跟踪。
- 确认 README / .gitignore 是否需要随本次改动更新。

## 2. 分支与提交信息

- 分支：`feat/<短描述>`、`fix/<短描述>`、`docs/<短描述>`、`chore/<短描述>`。
- 提交：`<type>: <简短中文描述>`，type ∈ feat / fix / docs / refactor / test / chore。
- 一个提交只做一件事，不攒大 diff。

## 3. PR 标题与正文

标题：`<type>: <一句话说明>`，与主提交一致。

正文使用 `assets/PR描述模板.md`，必须包含五节：

| 章节 | 必须写什么 | 不合格 |
| --- | --- | --- |
| 变更摘要 | 做了什么、为什么 | 只写“优化” |
| 影响面 | 服务、接口、迁移、配置开关 | 漏迁移或开关 |
| 验证证据 | 命令原文 + 测试数/成功率/P95 | 只写“测试通过” |
| 风险与回滚 | 风险点 + 回滚方式 | “无风险” |
| 未覆盖项 | 本机未验证、目标环境待验证 | 假装全验证 |

## 4. 证据要求

- 测试：`__ passed`，附命令。
- 压测：成功率、P50/P95/P99、RPS、分路由 P95。
- 数据库：响应与库记录一致（新连接查询）。
- 证据绑定被测 commit；旧 commit 的证据不能用于新 PR。

## 5. 输出示例

```markdown
## 变更摘要
修复 BFF 透传上游 5xx 正文的问题，避免内部地址与堆栈泄露。

## 影响面
- 服务：frontend BFF
- 接口：/api/backend/*
- 数据库：无
- 配置：无

## 验证证据
`npm test -- "src/app/api/backend/[...path]/route.test.ts"` → 11 passed
`npm run lint`、`tsc --noEmit` 通过

## 风险与回滚
- 风险：4xx 业务错误仍需透传，已用测试覆盖
- 回滚：还原 route.ts 单文件

## 未覆盖项
- 未做浏览器页面级恢复走查
```

## 6. 禁止事项

- 不允许 `--no-verify` 绕过 pre-commit。
- 不允许为了让 CI 变绿而删测试或调低阈值。
- 不允许把本机证据写成目标环境结论。
- 不允许在 PR 里夹带所有者未确认的改动。
