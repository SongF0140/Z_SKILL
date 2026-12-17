# 能力目录与学习入口

[分类与依赖](catalog.json)用标准库 JSON 管理。运行 `python -X utf8 install.py --list` 取得本机实际可用路径。图谱原件保留在个人 Obsidian 库，学习记录不进技能源库。

| 入口 | 用途 |
|---|---|
| [学习](../workflows/learning/README.md) | 六模式、素材、应试、地图 |
| [开发](../workflows/development/README.md) | 工程判断、可执行门禁 |
| [协作](../workflows/collaboration/README.md) | 多模型协作 |
| [专业领域](../domains/README.md) | 3D 建模与动画、机械设计、嵌入式与硬件及三种合作模式，随学习演进 |
| [软件操作](../applications/cad/cad-sketch/SKILL.md) | CAD 练习、SVG 几何核验 |
| [连接器](../connectors/README.md) | 本地依赖诊断，单独验证授权 |
| [交付](../deliverables/README.md) | 实验报告、演示录屏 |
| [评测](../evals/README.md) | 分开统计个人能力和模型表现 |

## 维护

旧技能通过分类入口访问，保留 documents、knowledge、engineering 下的原路径和历史，避免现有联接失效。新源文件按 workflows、domains、applications、connectors 下的“子类/技能名/SKILL.md”放置。deliverables 使用“技能名/SKILL.md”。重名按大小写不敏感处理。统一发现、复核与提交检查以 tools/catalog.py 为准。catalog.json 登记能力、依赖、标签和组合。新增后跑完整测试。

在长期源库初始化门禁后使用 `python -X utf8 install.py --scope codex --profile student`，加 --check 只读验证。组合 core、student、developer、mechanical、3d-art、embedded、researcher、creator 是增量选择，不移除其他已有技能。单个 --skill 不递归装依赖。部署时若遇其他来源的链接，先核对原始目标和目录，再显式用 --relink-from，切勿通过覆盖目录修复。

```text
python -X utf8 install.py --scope codex --skill good-learning --relink-from "原技能目录"
```

仅在原入口实际指向给定源时替换。原源文件不动，旧入口保存在命令输出的 .z-skill-backup-* 目录。要退回时关闭正在写入的客户端，先确认当前入口仍指向新源且备份指向原源，再将新入口移到 skills 外未占用的位置，把备份中的旧入口移回原名。检查真实链接目标并新开会话。全局协议只改 protocol 下的源，使用 --protocol 同步并加 --check 核对。
