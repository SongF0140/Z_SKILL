---
name: cad-sketch
description: CAD 入门、草图几何、参数化尺寸和对称双孔板练习。生成可检查的 SVG 对照图。需要操作特定 CAD 客户端时先核验软件与版本。
---

# 参数化草图练习

配合 mechanical-design 的课堂练习。确认软件、版本、单位和目标格式。用户没有指定软件时可用本目录 scripts/plate.py。只想学原理时用纸笔或口述。真实软件的菜单、约束状态及文件兼容性以相应版本文档和实际操作为准。

1. 先让学习者用矩形、圆和尺寸约束表达意图。以左下角为原点，水平垂直的边确定宽高，两孔等径且纵向居中，标注两侧相同边距。
2. 改宽度，预测移动的圆心坐标。生成两张对照图检查尺寸关系。脚本使用 mm，底边为 y=0。
3. 在实际软件检查欠约束、重复约束、闭合轮廓、圆心和单位。只生成 SVG 时明确未验证原生 CAD 文件，不能声称已启动 AutoCAD 或 SolidWorks。

```text
python -X utf8 scripts/plate.py first.svg
python -X utf8 scripts/plate.py wide.svg --width 100
```

输出目录由用户选定。文件重名时保留旧图。仅作几何教学。
