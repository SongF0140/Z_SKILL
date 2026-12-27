# 维护 Z_SKILL

这里只管技能源库。跨项目协作见[开场协议](protocol/开场协议.md)，安装见 [INSTALL.md](INSTALL.md)。只查询时不写入。

## 规则与执行机制

| 规则 | 强制机制（未覆盖项标人工） |
| --- | --- |
| 改技能必追加 [evolution-log.md](evolution-log.md)，不改历史 | `pre-commit` 与 [CI](.github/workflows/quality.yml) 调 `tools/check_evolution.py` |
| 常驻文本不虚胖、`SKILL.md` 元数据与本地链接有效 | `pre-commit` 与 CI 调 `tools/check_structure.py` |
| 技能目录、依赖组合与链接一致 | `tests/test_catalog.py`、`install.py --check` |
| 全局指令改源文件，勿手改客户端托管段 | `install.py --protocol --check`（获准才运行 `--protocol`） |
| 先核源库状态、保留并发改动、个人资料留个人库 | 人工判断（涉及外部状态与意图边界） |
| 提交与推送分别需明确授权 | 人工判断（勿绕过 hook） |

## 常用入口

- 只改源文件；`SKILL.md` 留常用判断与红线，细则下沉 `references/`，经验按[知识复核](workflows/development/owner-engineering-playbook/references/知识复核.md)查重。
- 克隆先 `python install.py --init` 装钩子；默认链接安装，新增技能重跑并 `--check`，不手工复制或覆盖漂移副本。
- 改完运行 `python -B -X utf8 install.py --check` 及受影响测试；共享逻辑按 [CI](.github/workflows/quality.yml) 验证。
