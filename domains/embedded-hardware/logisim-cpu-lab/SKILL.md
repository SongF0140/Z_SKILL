---
name: logisim-cpu-lab
description: 面向 Logisim 2.7.1 的数字逻辑与计算机组成原理实验生产线：提供高耦合子电路设计规范、.circ 静态巡检（工具栏/离网引脚/多输入门树）、工具栏一键补全、以及遵循 humanizer-zh 去 AI 味规范的 Word 实验报告巡检与定点润色。当用户要搭建 Logisim 电路、排查红线 E/引脚断连/工具栏缺失、重构低耦合 2 输入门树、或编写/去 AI 味润色计组与数电实验报告时使用。
agent_created: true
---

# Logisim 计组与数电实验生产线

把「电路搭建」「自动化仿真验证」「实验报告写作」三条线按同一套硬规则串起来：电路坚持**高耦合子电路复用 + 单个多输入门（禁用 2 输入门树）+ 完整 9 项工具栏**，验证坚持**零重叠、零红线 `E`、真实 Logisim 仿真数据**，报告坚持**事实先行 + `humanizer-zh` 去 AI 味 + 定点润色不破坏排版**。

## 何时使用

- 需要从实验指导书搭建或重构 Logisim 2.7.1 `.circ` 工程（数电基础部件、玩具处理器、RV32I 单周期 CPU）。
- 打开 `.circ` 时发现工具栏缺失无法用戳针测试、引脚连不上、连线报红 `E` 或器件重叠。
- 需要检查 `.circ` 是否存在难读的 2 输入 OR/NOR 门树、多余中间隧道、未复用子电路或跨阶段冗余电路。
- 需要把实验结果整理成无 AI 味、贴合真实电路的 Word（`.docx`）实验报告，或对已有 `.docx` 报告做定点去 AI 味润色。

## 快速开始

```bash
S=<本技能目录>

# 1) 初始化新实验目录与报告骨架
python $S/scripts/init_lab.py lab1-数字逻辑 --dir D:/cpu_lab

# 2) 静态巡检单个或整目录 .circ（工具栏 / 离网引脚 / 2输入门树 / 复用关系）
python $S/scripts/audit_circ.py D:/cpu_lab/lab1/01.circ

# 3) 若工具栏或映射缺失，一键补全 Logisim 2.7.1 标准 9 项工具栏
python $S/scripts/patch_toolbar.py D:/cpu_lab/lab1/01.circ

# 4) 巡检实验报告 .docx 的 AI 模板词、图片数与表格数
python $S/scripts/audit_report_zh.py D:/cpu_lab/报告/实验1.docx

# 5) 对已有 .docx 报告做保留样式/图片/表格的定点替换
python $S/scripts/patch_report_docx.py D:/cpu_lab/报告/实验1.docx --list
python $S/scripts/patch_report_docx.py D:/cpu_lab/报告/实验1.docx --json edits.json
```

## 工作流

1. **读指导书定阶段边界**：严格按当前实验要求建电路，不提前塞入后续实验的模块（例如实验 6 不含控制器/分支/RAM，实验 7 不含分支/RAM，实验 8 不含分支）。
2. **高耦合搭电路**：
   - 能复用的子电路必须真正实例化（`加减法器` 实例化 4×`全加器`、`计数器` 复用 `REG4+加减法器+比较器+4选1`、`32位ALU` 复用 `ALU控制部件`）。
   - 3～7 路或/或非合并一律用**单个多输入 `OR Gate` / `NOR Gate`（`size=50`）**，禁用 2 输入门树与 `zb00`/`_L0_`/`_s0_` 中间隧道。
   - 全部引脚坐标与子电路封装 `pitch` 必须是 `10` 的倍数（如 `pitch=20` 或 `30`，严禁 `25` 或 `465`），详见 `references/01-Logisim271坐标与元件规范.md`。
3. **静态巡检**：跑 `audit_circ.py`，确认工具栏 9 项、映射 3 项、离网引脚为 0、树状中间隧道为 0。工具栏缺失时运行 `patch_toolbar.py`。
4. **仿真验证与截图**：在真实 Logisim 2.7.1 中跑通测试用例，确认 `overlaps=0`、`errors=0`，再采集带状态的清晰截图；并行跑多个仿真脚本时，临时脚本路径必须隔离（见 `references/02-踩坑清单.md` #15）。
5. **写报告与去 AI 味**：按 `assets/lab-report-outline.md` 组织正文，只写实测现象、数据和调试记录；用 `audit_report_zh.py` 扫描模板腔与夸大词，已排版好的 `.docx` 用 `patch_report_docx.py` 定点润色，不整份覆盖破坏图片与表格。
6. **交付核对**：按 `references/04-交付检查清单.md` 逐项勾选后交付。

## 硬规则

- **工具栏完整**：每个 `.circ` 必须包含 Logisim 2.7.1 默认 9 项 `<toolbar>` 与 3 项 `<mappings>`，保证打开即可直接用戳针测试。
- **10px 网格铁律**：所有引脚、元件锚点、子电路外观引脚坐标必须落在 10px 网格上；离网坐标会导致静默断连且不报红线。
- **禁用低耦合门树**：多路信号合并禁止用 2 输入 OR/NOR 级联并制造大量中间隧道；统一改为单个 3～7 输入 `OR Gate` / `NOR Gate`。
- **子电路暴露真实 `CLK` 引脚**：被上层复用的时序子电路（如 `REG4`、`计数器`、`通用寄存器组`、`寄存器堆`、`取指部件`、`数据存储器`）严禁内置隐藏 `Clock` 元件，必须暴露 `CLK` 输入 `Pin`；只在顶层综合电路放一个 `Clock` 并用导线实连到全部时序芯片。
- **优先直连、少用隧道**：综合电路与中等规模子电路（如 `计数器`、`数列求和`、`电子时钟`）应在同一主体上用正交导线直连，禁止把每个芯片拆成被大量隧道标签包围的孤岛。
- **译码器高阻防护**：Logisim 2.7.1 的寄存器使能端按“不等于 FALSE”判定，所有译码器的 `disabled` 属性必须设为 `0`（不能用默认高阻 `Z`）。
- **报告真实与去 AI 味**：不编造未实测的数据或经历；禁「不仅……更是、至关重要、无缝、闭环、彻底、显著、一目了然、通过本次实验我学到了」等套话；实作与指导书有差异时如实写明（见 `references/03-高耦合设计与报告文风规范.md`）。
- **过程文件隔离**：生成脚本、临时测试文件留在工作目录，不污染最终交付目录。

## 文件清单

```
logisim-cpu-lab/
├── SKILL.md
├── scripts/
│   ├── init_lab.py           建实验目录 + 复制报告骨架
│   ├── audit_circ.py         静态巡检 .circ（工具栏/网格/门树/中间隧道/复用）
│   ├── patch_toolbar.py      补全 Logisim 2.7.1 标准 9 项 toolbar + 3 项 mappings
│   ├── audit_report_zh.py    按 humanizer-zh 规则巡检 .docx 报告
│   └── patch_report_docx.py  保留样式与图片的 .docx 定点润色工具
├── references/
│   ├── 01-Logisim271坐标与元件规范.md   10px 网格、OR/NOR(size=50) 引脚偏移、toolbar XML
│   ├── 02-踩坑清单.md                  18 条真实踩坑记录，按现象索引
│   ├── 03-高耦合设计与报告文风规范.md   高耦合复用原则 + humanizer-zh 去 AI 味对照
│   └── 04-交付检查清单.md              电路 / 仿真 / 截图 / 报告交付前核对
└── assets/
    ├── default-toolbar.xml             Logisim 2.7.1 默认 9 项 toolbar + 3 项 mappings
    └── lab-report-outline.md           计组/数电实验报告源稿骨架
```

依赖：Python 3.10+；`audit_circ.py`、`patch_toolbar.py`、`init_lab.py` 仅用标准库；`audit_report_zh.py` 与 `patch_report_docx.py` 需 `python-docx`。

## 故障速查

| 现象 | 处理 |
|---|---|
| 打开 `.circ` 没有顶部工具栏，无法点击测试 | 缺 `<toolbar>`/`<mappings>`，运行 `patch_toolbar.py`（踩坑 #1） |
| 输出脚报红 `E`，输入为 0 时正常、非 0 就冲突 | 输出 Pin 漏设 `output="true"` 被当成输入源短路（踩坑 #2） |
| 子电路输出恒为 0，导线为绿但没报错 | 子电路引脚或封装 `pitch` 离网（非 10 的倍数），见踩坑 #3 |
| 寄存器在未选中时也被意外改写 | 译码器 `disabled` 未设为 `0`，高阻 `Z` 被当成有效使能（踩坑 #4） |
| 5/6 输入 OR/NOR 门中间两条线短接 | 扇入折线按浮点四舍五入撞在同一 `x` 列，改用整数步进（踩坑 #5） |
| `beq`/`bne` 正数比较误判相等 | ALU 的 `Zero` 错接了 SLT 输出而非减法器差值全零（踩坑 #8） |
| 冒泡排序结果部分有序或全错 | 4 个 `.hex0~3` 错装进同一 RAM，需按小端分别装入 RAM0～RAM3（踩坑 #12） |
| 并行跑两个仿真脚本报 `Unknown command` | 共享了同一临时运行脚本路径，改为按任务传独立路径或顺序执行（踩坑 #15） |
