---
name: ppt-craft
description: 从主题、大纲或长文档制作高质量、可编辑、排版不翻车的演示文稿（PPT）。采用顾问式需求单 → 金字塔大纲 → 策划稿（虚线占位）→ 防幻觉与对比度门禁 → 同源编译原生 .pptx / 离线 16:9 HTML / 可选 SVG → 逐页渲染看图验收。适用于答辩、汇报、技术分享与报告可视化。
metadata:
  agent_created: "true"
---

# PPT 制作与演示文稿工程（ppt-craft）

**把「想清楚讲什么」和「画得好看、能改、不翻车」拆开。** `deck.json` 是唯一事实来源；确定性脚本 `scripts/ppt_kit.py` 负责坐标计算、东亚字体绑定（`a:ea`）、原生表格/图表、防幻觉校验与多格式出片，不再让模型手敲散乱坐标或凭空编造图表数字。

## 先判是否真需要 PPT

- 两句话用 Markdown 或一页纸能同步清楚的事项，停在文档，不强行做幻灯片。
- 需要现场讲解、答辩评审、方案拍板、团队复盘或长报告可视化时才启动本流程。
- 若用户已有学校/公司 `.pptx` 母版，先跑 `inspect-template` 读取尺寸、版式和品牌规范，不要从零重做覆盖。

## 快速开始

```bash
S=<本技能目录>

# 1) 初始化工作区（outline.json / deck.json / sources.md / assets/ / out/）
python -B -X utf8 "$S/scripts/ppt_kit.py" init ./deck-work --title "项目季度复盘" --theme blueprint-blue

# 2) （可选）若已有母版，先只读检查尺寸、版式与占位框
python -B -X utf8 "$S/scripts/ppt_kit.py" inspect-template existing.pptx

# 3) 构建前强门禁（schema / WCAG 对比度 / 来源防幻觉 / 禁用 Emoji / 防单调 / 字宽估算）
python -B -X utf8 "$S/scripts/ppt_kit.py" check ./deck-work/deck.json

# 4) 先出策划稿（浅色线框 + 虚线占位框），确认结构与数据后再出终稿
python -B -X utf8 "$S/scripts/ppt_kit.py" build ./deck-work/deck.json --out ./deck-work/out --mode draft
python -B -X utf8 "$S/scripts/ppt_kit.py" build ./deck-work/deck.json --out ./deck-work/out --mode final --svg

# 5) 构建后验收（PPTX 越界与 a:ea 字体回读 + HTML 渲染/窄屏/打印 + 可选真 PowerPoint 转 PDF 出图）
python -B -X utf8 "$S/scripts/ppt_kit.py" audit ./deck-work/out --render-pptx
```

## 六步工作流

1. **顾问式调研与需求单**：先做背景检索（有长 PDF/报告则先消化成结构化分析摘要），信息不全时用 **3–5 道选择题**确认受众、目标、页数、使用场景（暗光舞台 / 亮室投影 / 传阅编辑）与既有模板。细则见 [01-顾问式调研与大纲](references/01-顾问式调研与大纲.md)。
2. **便利贴金字塔大纲**：写结论型页面标题（不说「背景」，说「充电排队占单轮耗时 4 分钟」），删掉拿走也不影响论证的凑数页，标明每页证据来源与用户原图槽位。
3. **填 `deck.json` 并过 `check` 门禁**：为每页选最匹配内容结构的版式（12 种页型见 [02-版式选型与视觉规范](references/02-版式选型与视觉规范.md)）。缺数据或待拍原图必须标 `placeholder: true` 或先留槽位，绝不编造数字。把讲稿口播细节写进 `notes`，页面只留结论与支撑要点。
4. **先出 `--mode draft` 策划稿核对**：高风险汇报（答辩、预算审批、对外路演）在策划稿阶段停下来人工确认逻辑、口径与占位状态，再进终稿。
5. **出 `--mode final` 多格式产物**：同源生成原生可编辑 `deck.pptx`（显式写 `a:ea` 中文字体防回退宋体）、离线单文件 `preview.html`（零 CDN、支持方向键/`N` 演讲备注、`prefers-reduced-motion` 与 `@media print`），按需附加 `--svg`。用户指定原图直接填相对路径，由脚本**按比例原位插入**，不让生图模型重绘。
6. **跑 `audit --render-pptx` 并逐页看图**：脚本校验之外，必须亲眼查看生成的 `pptx_contact_sheet.png` 或逐页 PNG，确认无撞字、无压边、字号远看清晰、图表与来源对得上。常见坑见 [03-排障与质量闸门](references/03-排障与质量闸门.md)。

## 硬规则

- **防幻觉**：含数值的 KPI 卡、`native_chart` 与 `native_table` 必须带 `source`（或显式标 `demo: true` / `placeholder: true`），否则 `check` 直接拦截退出。
- **禁 HTML 硬转 SVG**：SVG 语料少、`<text>` 不自动折行且易出语法笔误；交付需二次编辑时优先原生 `python-pptx`，`--svg` 仅用于封面、架构图等简洁矢量参考。
- **禁功能性 Emoji**：标题与卡片头部不用 Emoji 当图标，改用编号徽章、几何标记或统一线框矢量。
- **禁缩字硬塞**：卡片说明字不低于 `12pt`（投影场景建议 `13–14pt`），单卡超过 4–5 条要点就拆页或精炼句式。
- **防单调节奏**：连续 3 页正文不要复用同一种版式（`check` 会告警）。
- **视觉验收不盲信**：未实际渲染并查看页面截图（尤其是真实 PowerPoint / PDF 输出），不得宣称视觉验收通过。

## 目录与依赖

```text
ppt-craft/
├── SKILL.md
├── scripts/ppt_kit.py                 init / inspect-template / check / build / audit
├── references/
│   ├── 01-顾问式调研与大纲.md
│   ├── 02-版式选型与视觉规范.md
│   └── 03-排障与质量闸门.md
└── assets/deck-example.json           8 页多版式完整示范（显式标 demo: true）
```

依赖：Python 3.10+、`python-pptx`（见 `requirements.txt`）；`audit` 网页截图需 `playwright`；`audit --render-pptx` 真 PowerPoint 渲染需 Windows Microsoft PowerPoint + `pywin32` + `pymupdf` + `Pillow`（缺某项时如实报告未测，不伪造通过）。
