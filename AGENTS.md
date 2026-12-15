# AGENTS.md — 在这个仓库里干活

> **这里只讲"怎么操作这个仓库"**：安装、修改、提交门禁。
> **干活时的开场协议不在这里**，见 [protocol/开场协议.md](protocol/开场协议.md)，
> 它由 `python install.py --protocol` 写进各 agent 的全局指令文件。
> 两者别混：一个是仓库的操作说明，一个是跨项目的做事规矩。

## 装（用户说"帮我装一下"时）

照 [INSTALL.md](INSTALL.md) 走，三步：`--init` → `install.py` → `--check`。

三条最容易踩的：

1. **先跑 `python install.py --init`** —— `core.hooksPath` 不随 clone 带来，跳过它提交门禁就是静默失效的。
2. **装用 `python install.py`（默认 `--scope auto`），不要手工复制目录。** 脚本做哈希比对，手工复制没法发现漂移。
3. **默认共享源目录**。验证链接后可从客户端修改源文件。`--copy` 独立副本不能回写。

## 改

- 改 skill 内容：只改本仓库里的源文件。
- 改后运行 `python install.py --check`。新增技能重跑安装。先核对源库状态，避免并发编辑同一文件；日志、审查和明确授权的提交均在原仓库完成。
- **改了任何 skill 内容，必须在 `evolution-log.md` 追加一行**——pre-commit 会拦。

## 协议

`protocol/开场协议.md` 是"每次会话生效"的协议正文。它**不随 skill 安装**，用：

```bash
python install.py --protocol                         # 写进 ~/.claude/CLAUDE.md 和 ~/.codex/AGENTS.md
python install.py --protocol --workspace <目录>       # 额外写进该目录的 AGENTS.md（DSH 按工作区加载）
```

文件里用 `<!-- z_SKILL:protocol:begin -->` 标记块包裹，重复执行幂等，不会覆盖目标文件里你自己写的内容。
