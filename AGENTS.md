# 维护 Z_SKILL

这里只管技能源库。跨项目协作约定来自[开场协议](protocol/开场协议.md)，安装方法见 [INSTALL.md](INSTALL.md)。只查询时不写入。

## 修改与验收

- 先核对源库状态，保留用户改动。只改源文件，已验证的共享链接会立即反映变化，独立副本不回写。
- 常用判断和权限边界放在 `SKILL.md`，专项步骤和案例按需链接。维护经验按[知识复核](engineering/owner-engineering-playbook/references/知识复核.md)查重。个人资料留在个人库。
- 改技能后按技能名逐一追加 [evolution-log.md](evolution-log.md)，保留历史。运行 `python -B -X utf8 install.py --check` 和受影响的测试。改共享逻辑时按 [CI](.github/workflows/quality.yml) 验证，测试使用隔离目录。提交和推送分别需要授权。

## 安装与协议

- 获准安装时，Git 克隆先用 `python install.py --init` 核对钩子。仅向获准的客户端安装，默认链接，`--copy` 为独立副本。新增技能按原范围重装并核对，勿手工复制或覆盖漂移副本。
- 全局指令改源文件，勿手改客户端托管段。`python install.py --protocol --check` 只读检查 Claude 和 Codex。获准同步两者时运行 `python install.py --protocol`，再检查。`--workspace` 会额外写指定工作区。`--setup` 也会同步相应协议，单独安装技能不必使用。
