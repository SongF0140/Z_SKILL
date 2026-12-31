---
name: lab-report-docx
description: 按课程固定模板把 Markdown 转成 Word 实验报告，支持封面和七章排版、并排图片、代码灰底、图注编号、源稿自检、成品页数核对及 docx 定点替换。
metadata:
  agent_created: "true"
---

# 实验报告 Word 生产线

把「做实验」与「写报告」解耦：md 源稿是唯一事实来源，docx 是随时可重建的产物。脚本把版式、图号、字体、行距全部固化，人只负责内容；静态自检先拦住缺章、缺图、图注错位与口语化表达，再谈排版。

## 何时使用

- 需要按学校/课程固定模板产出实验报告 Word（封面 + 七章结构）。
- 已有 md 稿，要转成带封面、图注、代码块的规范 docx。
- 要检查一份报告源稿的结构、图注配对、代码行宽、文风。
- 已交付的 docx 要改几段文字，且不能破坏版式。
- 需要把多份实验合订成一份、或把同一套流程复用到另一门课。

## 快速开始

```bash
S=<本技能目录>

# 1) 建目录 + 源稿骨架
python $S/scripts/init_report.py 报告一-看门狗 --dir D:/lab/reports

# 2) 写完后自检（结构 / 文风 / 图注 / 行宽）
python $S/scripts/audit_report.py D:/lab/reports/源稿/报告一-看门狗.md

# 3) 生成 docx
python $S/scripts/build_report.py D:/lab/reports/源稿/报告一-看门狗.md D:/lab/reports/docx/报告一.docx

# 4) 导 PDF、报页数、渲染关键页
python $S/scripts/check_report.py D:/lab/reports/docx/报告一.docx --pages 0,1,-1
```

## 工作流

1. **备料**：工程能编译、构建日志留档、截图按 `R{n}-NN` 命名归档到 `截图/报告N/`、截图清单写明每张图证明什么。素材不齐就先补，写稿阶段不编数据。
2. **建骨架**：`init_report.py` 建 `源稿/ 截图/ 截图清单/ docx/ 构建日志/`，并从 `assets/report-source-template.md` 复制一份可填骨架。骨架里的多行 `<!-- -->` 注释不会印进正文，可放心当填写说明。
3. **写源稿**：封面 `<!--COVER-->` 块 + `# 实验一 名称` + 七章 `## 一、…`。七章固定：实验目的 / 实验准备 / 实验器材 / 实验内容 / 软件流程与代码分析 / 实验步骤与结果 / 实验总结。写法细节见 `references/01-源稿格式与版式.md`。
4. **自检**：跑 `audit_report.py`，ERROR 必须清零（缺章、图片文件缺失、图片组末缺图注、图号重复），再逐条看 WARN（文风口语词、代码超 78 列、占位未回填）。
5. **生成**：`build_report.py <src.md> <out.docx> [--template 模板.docx] [--cover-trim 1] [--break-before-experiment]`。合订稿要每个实验另起一页时加最后那个开关。
6. **核对**：`check_report.py` 导 PDF 报页数、渲染封面与关键页；按 `references/04-交付检查清单.md` 逐条过，然后 `present_files` 交用户终审。
7. **返工**：要改内容改源稿重跑；**用户手改过的成品走 `patch_para.py` 定点替换**，绝不整份重建。

## 硬规则

- **语体**：只写现象、数据、判定、问题。禁「让我/使我/我们/收获/体会/心得/真正/巧妙/扎实/一目了然」，禁「通过本次实验我学到了」开头；「掌握 XX 方法」这类大纲口径不算口语。对照表见 `references/03-文风与证据规范.md`。
- **证据分级（仅工科/硬件实验）**：A 断点 + 变量值 ＞ B 终端输出随物理输入因果变化 ＞ C 照片。照片不得单独作主证据，只能作辅助并加字母后缀编号；其他课程按本课实验证据口径调整。
- **真实性**：未实测不写「实测」；编译截图必须与构建日志对得上；未完成的条目整体删除，不留「未采集」占位。
- **代码**：只贴最终编译通过的实码，与工程文件逐字一致；单行 ≤ 78 列（脚本不折行，超了就是硬溢出）。
- **图**：图片行在前、图注行在后；连续图片行自动并排，并排组共用一个图注；源稿写 `图 R1-01`，成品自动换「图一」。
- **docx 是产物**：任何内容修改都落回 md。手工改 docx 会在下次生成时被覆盖。

## 文件清单

```
lab-report-docx/
├── SKILL.md
├── scripts/
│   ├── init_report.py     建目录 + 复制源稿骨架
│   ├── audit_report.py    源稿静态自检（章节/文风/图注/行宽/占位）
│   ├── build_report.py    md -> docx，按模板版式（核心）
│   ├── check_report.py    docx -> PDF，报页数 + 渲染关键页
│   └── patch_para.py      docx 定点替换（--list 定位 / json 批量改）
├── references/
│   ├── 01-源稿格式与版式.md   COVER/标题/图片/表格/版式参数 + 换模板
│   ├── 02-踩坑清单.md         34 条，按现象索引
│   ├── 03-文风与证据规范.md   公文语体对照表 + A/B/C 证据分级 + 截图裁剪
│   └── 04-交付检查清单.md     交付前逐条打勾
└── assets/
    ├── template-A4-cover.docx    模板底版（换成自己学校的即可用）
    └── report-source-template.md 源稿骨架
```

依赖：Python 3.10+、`python-docx`（见 `requirements.txt`）；`check_report.py` 另需 Word（Windows COM）与 `pymupdf`。默认脚本与 `CHAPTERS` 面向工科七章实验报告；其他课程用 `--template` 与 `audit_report.py --chapters "章1,章2,..."` 覆盖。

## 故障速查

| 现象 | 处理 |
|---|---|
| 页数比预期多 2 页、边距/页码全乱 | 删骨架时误删了 `w:sectPr`，见 `02-踩坑清单.md` #3 |
| 封面日期跑到第 2 页 | 标题折行多占一行，`--cover-trim 2` |
| 封面姓名/学号空白 | COVER 字段不在行首，且值里带了空格 |
| 图注被甩到下一页 | 图片段 `keepNext` + 图注段 `keepLines` 缺一不可（#9） |
| 并排图变竖排 | 两图之间隔了文字或图注（#11） |
| 图片变灰「【待截图】」 | 引用路径相对源稿目录算，文件不存在即是占位 |
| 代码顶出灰底框 | C/C++ 单行超 78 列，按 `audit_report.py` 报的行号改 |
| 中文显示成宋体以外的字体 | run 少设 `w:eastAsia`，走 `set_run()`（#6） |
| Word 报文件被占用 | COM 进程残留，`Close($false)` + `Quit()` 成对（#24） |
| 换学校模板后封面错位 | 确认模板含「写实验名称」「实验报告（序号）」「年 月 日」特征文字 |

## 复用到其他课程

换成别的模板只需三步：把模板转成 docx（`.doc` 用 Word `SaveAs2(path, 16)`）→ 确认封面有上文三处特征文字 → `--template` 指过去（或直接替换 `assets/template-A4-cover.docx`）。首次用新模板必须跑一份样例，核对封面四行信息、日期位置、正文首段无模板残留。若课程章节不同，给 `audit_report.py` 传 `--chapters "章1,章2,..."` 覆盖默认七章；语体规范仍可沿用。
