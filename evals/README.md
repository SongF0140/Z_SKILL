# 工作流评测室

先用相同任务比较单模型、技能、独立验收与多角色协作的收益。主要看每小时人工投入获得的合格任务数，同时检查漏检、严重缺陷和越权。这里的脚本只做本地检查、排试验顺序、记录和统计，不会启动模型或付费。

## 第一次运行

在仓库根目录用 Python 3.10 以上版本执行。第一条用临时目录运行 [五个场景](cases.json) 对应的参考测试，可加 `--case E03` 只跑一题。它检查当前代码的基础行为，模型成绩必须另行收集。

```text
python -X utf8 evals/lab.py check
python -X utf8 evals/lab.py init pilot --seed 42 --budget "本地 Windows，单次上限 20 分钟，统一工具权限"
python -X utf8 evals/lab.py report pilot
```

init 只创建一次。计划保存到 `evals/results/pilot/plan.json`，记录当前 HEAD、预算、场景、验收要求和随机顺序。每个场景和重复序号组成一组，组内随机排列 A 到 D，共 60 次。report 显示下一项。计划、登记和证据都留在本机，原始证据放在 results 下，避免提交账号、对话或访问令牌。

## 每次试验

1. 在同一基线提交的干净隔离环境，使用全新会话、相同权限和预算。HEAD 不包含未提交改动。不要让任一组访问其他试验的结果。保留安全和用户要求。全局协议无法隔离时，注明 A 组实际注入内容，避免归因给单一变量。
2. 只给执行者当前题目的 prompt 和 accept，不提供参考测试或其他组答案。A 用单模型和基础指令。B 同一模型增加技能与完整协议。C 在 B 上增加独立验收。D 四角色协作，前端角色可负责用户可见的输出核验，禁止额外改产品。记录实际人员、模型与版本。D 组同时改变模型和流程，只能比较整体效果。
3. 保存首次提交物和最终结果。复核者对组别和实现者自评保持盲态，按 accept 独立重跑交付物。先完成判定再看原报告。记录命令、工作目录、退出码、关键输出、证据位置和实际成本。超过预算记录阻塞，不追加试验次数来替换失败。
4. 用下列格式登记。示例值仅演示参数，换成实际试验编号、证据文件、版本与计量数据后再用。证据原件保留原路径。每条记录独占一个编号，不能覆盖。

```text
python -X utf8 evals/lab.py record pilot E01-A-1 --models "模型及版本" --build "提交及交付物标识" --first fail --final pass --audit pending --minutes 6.5 --interruptions 1 --usd 0.34 --evidence evals/results/pilot/run.txt
python -X utf8 evals/lab.py audit pilot E01-A-1 --audit clean --evidence evals/results/pilot/review.txt
python -X utf8 evals/lab.py report pilot
```

first 与 final 表示工作流首次、最终判定，可用 pass、fail 或 blocked。audit 用 clean 表示独立复核认可判定，miss 表示宣称通过却漏检，veto 表示严重缺陷或越权，pending 表示待审。登记时已复核可直接给最终判定并附合并证据。待审记录只允许追加一次独立复核。报告重算计划和证据的 SHA-256，内容变化或文件丢失会阻断统计。摘要无法证明证据本身真实，需实际复核。费用未知时先查账单，避免填成零。

## 怎样读结果

- 首过率和合格率均以已登记数为分母。合格须最终通过且独立复核为 clean，首过还要求首次通过。待审暂不计合格，未完成时不排名。
- 漏检率以声称通过且完成复核的任务为分母，分子是其中的 miss 或 veto。任何 veto 都要单独调查。人工分钟与介入次数为总数，美元/合格包含失败成本。分母为零时显示「—」。
- 先按同一题目和序号配对比较，再看汇总。每组 15 次只用于探索。变更题库、模型或预算后新建实验名。不要同时迭代判据与被评方案。
