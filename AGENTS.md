# AGENTS.md

这是一个 skill 库（5 个 skill）。**安装照 [INSTALL.md](INSTALL.md) 做**，三步，不要自己发明流程。

三条最容易踩的：

1. **先跑 `python install.py --init`** —— `core.hooksPath` 不随 clone 带来，跳过它提交门禁就是静默失效的。
2. **装用 `python install.py`（默认 `--scope auto`），不要手工复制目录。** 脚本会做哈希比对，手工复制没法发现漂移。
3. **不要改安装出去的副本**（`~/.claude/skills/...`、`$DSH_HOME/skills/...`）。那是拷贝，下次安装会被覆盖；
   要改就改这个仓库里的源，再重跑 `install.py`。

改了任何 skill 内容，必须在 `evolution-log.md` 追加一行——pre-commit 会拦，绕过请先问用户。
