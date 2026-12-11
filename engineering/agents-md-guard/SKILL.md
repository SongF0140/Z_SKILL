---
name: agents-md-guard
description: 把 AGENTS.md 中反复违反的软约束升级为可执行校验，并接入 pre-commit/CI，失败即拒绝提交。当同类错误重复出现、需要把规则变成 lint/hook、或要设置提交门禁时使用。
agent_created: true
---

# AGENTS.md 约束硬化

软约束不靠提醒，靠门禁。但只在“重复违反”后硬化：第一次修问题，第二次把问题变成检查。

## 何时使用

- 同一类错误第 2 次出现，或同一规则在评审里被反复指出。
- 已有明确反例、明确文件范围和明确失败方式，只是没人每次记得检查。
- 想把 `AGENTS.md` 的硬规则从“文档约定”升级为“提交即拦截”。
- 需要给 pre-commit 或 CI 增加一条低成本、确定性的检查。

不适用：

- 一次性风格偏好，或需要人类判断“写得好不好”。
- 依赖网络、数据库、真实模型才能判断的规则。
- 全量测试、构建、E2E；这些留在 CI，不塞进 pre-commit。
- 还没有反例就先加规则；先修问题，再考虑门禁。

## 硬化门槛

四条同时满足才值得做成门禁：

1. **有证据**：至少一次真实失败，能指向提交、文件、行号或日志。
2. **可判定**：同一输入每次得到同一结果，不依赖模型发挥。
3. **低误报**：失败基本等于违规；如果需要大量例外，先缩小范围。
4. **可修复**：输出能告诉人改哪个文件、哪一行、怎么改。

不满足就继续留在 `AGENTS.md` 或评审清单里，不要为了“看起来严格”加噪音。

## 七步流程

1. **取证**
   - 记录现象、根因、违反的 `AGENTS.md` 条目、触发文件和最小复现。
   - 同类问题出现两次以上，或一次造成数据/权限/安全风险，才进入下一步。

2. **写约束条目**
   - 一条检查只回答一个问题，id 用短横线命名，例如 `agent-no-direct-mysql`。
   - 写清范围、级别（`block` / `warn`）、失败后的修复动作。

3. **选实现**
   - 优先复用现有 lint、架构检查、契约测试。
   - 能用模式匹配解决的，不要写 AST；能用 AST 解决的，不要引入新框架。
   - 检查必须快、离线、可重复。

4. **实现**
   - 项目级检查放仓库内 `campus-overflow-ai/scripts/checks/`，清单放仓库根 `.agents-constraints.json`。
   - 不要把 hook 或 CI 指向个人 `z_SKILL` 路径：CI 机器上没有你的个人目录。
   - 需要复用的 runner 可以从本技能 `scripts/run_constraints.py` 复制到项目内并跟踪提交。

5. **自测检查本身**
   - 正向样例必须通过。
   - 反向样例必须失败，并输出可定位的 `file:line`。
   - 在干净工作区跑一次，确认不会误伤既有代码。

6. **接入**
   - pre-commit 只查暂存文件，单条检查尽量 ≤5 秒。
   - 同一份清单在 CI 再跑一次；hook 是本地的，CI 才是不可绕过的。
   - 失败必须 `exit 1`，不要 `|| true`，不要吞掉错误。

7. **收口**
   - 在 ADR 或审查记录里写清：为什么加、检查什么、误报边界、怎么退役。
   - 新规则先以 `warn` 观察一段时间；稳定后再升 `block`。
   - 规则过期或被新架构取代时删除，不保留“僵尸门禁”。

## 检查手段优先级

1. 现有 lint（`ruff`、`eslint`、`lint-imports`）。
2. 现有测试或契约测试（例如工具清单一致性）。
3. 模式检查：文件范围 + 正则，适合禁止导入、禁止字符串、禁止路径。
4. AST / 类型检查：模式匹配误报高时再用。
5. 自定义 lint 规则：只有在同类检查会反复复用时才做。

不要用 LLM 判断作为门禁。LLM 可以写检查、解释失败，但不能在 pre-commit 里当裁判。

## 本仓库接入点

- 现有 hook：[campus-overflow-ai/scripts/hooks/pre-commit](../../../campus-overflow-ai/scripts/hooks/pre-commit)。
- 后端：`uv run ruff check .`、`uv run lint-imports`。
- 前端：`npm run lint`、`npm run check:rules`。
- Agent：`npm run lint`、`npm run typecheck`、`npm test`、`npm run contract:tools`。
- 新检查清单：仓库根 `.agents-constraints.json`。
- 新检查脚本：`campus-overflow-ai/scripts/checks/`，与清单一起提交。

接入时追加到现有 hook，不要覆盖它：

```bash
# ---- AGENTS 约束门禁 ----
if [ -f "$root/.agents-constraints.json" ]; then
  echo "[pre-commit] AGENTS 约束门禁 ..."
  python "$root/campus-overflow-ai/scripts/checks/run_constraints.py" \
    --root "$root" --staged || exit 1
fi
```

## 快速开始

```bash
# 查看清单支持哪些检查
python <本技能目录>/scripts/run_constraints.py --help

# 列出清单中的检查
python <本技能目录>/scripts/run_constraints.py --root . --manifest .agents-constraints.json --list

# 只检查暂存文件（pre-commit 用法）
python <本技能目录>/scripts/run_constraints.py --root . --staged

# 全量检查（CI 用法）
python <本技能目录>/scripts/run_constraints.py --root .
```

示例清单见 [constraints.example.json](./assets/constraints.example.json)。

## 反模式

- 只检查注释或文档，不检查真实代码路径。
- 正则过宽，把测试、mock、文档里的示例也判失败。
- 把全量测试塞进 pre-commit，提交变慢后大家开始 `--no-verify`。
- 检查失败只打印“失败”，不打印文件、行号和修复方式。
- 只装本地 hook，不接 CI；换台机器门禁就消失。
- 规则加了不写测试，检查自己坏了没人知道。
- Agent 自己使用 `--no-verify` 绕过门禁；只有人类可以临时绕过并记录原因。

## 完成标准

- 清单中每条 `block` 检查都有正反样例。
- pre-commit 在暂存模式下能在数秒内完成。
- CI 使用同一清单全量执行。
- 失败输出能直接定位到文件与行号，并带修复建议。
- ADR 或审查记录写清引入原因、误报边界和退役条件。

## 参考

- [约束到校验映射](./references/约束到校验映射.md)
- [接入与运行](./references/接入与运行.md)
