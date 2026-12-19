# R-002 · MCU 与跨 CLI 编排融合验收

## 设计依据

2026-12-19 用户要求补足两项技能，以从 Qt 和视觉软件适配转向 MCU 为优先场景。参考本地多模型编排 SOP、[MCU 固定版本](https://github.com/Soul454/mcu-firmware-skill/tree/ee2cd63ccd84652c2e0abb523a06b93b574cba1e)、技能内注明的 ST PM0056、Codex 非交互模式、Claude CLI 文档与 omp 19.8.2 源文件。技能只扩展原入口。

## 验证记录

| 验收项 | 实测 | 未覆盖 |
|---|---|---|
| AC1 | 新目录生成、重复生成拒绝、七层检查、主机 C 用例、Python 编码与 Qt 6.5.3 独立回放，三帧返回 ACK 42 1 和 ACK 43 0。Clang 18.1.5 交叉构建 Cortex-M3 参考 ELF，Flash 490 字节，静态 RAM 28 字节，预留栈 2048 字节。Unicorn 2.1.4 在 RAM 预填非零的条件下跑到 0xAC002A01。超小 Flash 预算被拒 | 真实 YOLO 推理、远程 CI 和具体板卡固件构建未测 |
| AC2 | 找到宿主 GCC、Clang、LLD、Keil 和 STM32CubeProgrammer。无匹配探针时 --probe 返回 1。合成异常的 ELF 摘要一致，定位至 service/vision.c 的 feed。错版 ELF、异常栈损坏和不支持的内核拒绝定位。离线串口记录含坏帧静默和分段回执正反例 | 无探针、无真实串口和 HIL。未烧录、未复位、未读取设备。参考 ELF 禁止上板 |
| AC3 | 本机两个 CLI 必要参数通过帮助检查，omp 缺失使三路 doctor 返回 1。三路事件回放与本地模拟子进程管道验证依赖、费用、缓存、超时、取消、缺计量、超支及失败。虚拟回放未缓存输入 1500、输出 190、缓存读取 300、写入 0，示例费用 0.0067 美元 | 未对外派工，未验证真实模型、账号、计费及硬限额。按 CLI 发出用量事件的频率更新 |
| AC4 | 开发工作树 96 项、源库 92 项单测通过。两边 evals/lab.py check 各 5 项及仓库 CI 范围 Ruff 均通过。源库 install.py --check 验证 85 个链接 | 现有两工作树原本不同，未合并其他未提交改动 |

本地证据在 D:/Z_ROOT/Z_MANAGER/evidence/deep。参考工程在 D:/Z_ROOT/Z_PROJECTS/vision-link-lab。Windows 上 MinGW 版 LLD 默认未按 ARM ELF 模式链接，改为显式 -flavor gnu -m armelf 后复现通过。

## 决策说明

把可运行工程与诊断脚本放在 embedded-dev，完整上游归档留在本机 Z_RESOURCES 并保留 MIT。使用现有 Qt 6 Kit。串口记录核验只证明日志满足约定，不证明来源真实。外调与 Orca 原有写入任务分离。跨平台调度仅处理经批准的文本任务，预览与回放不发请求。未修改模型账号、全局协议或仓库绑定。快照位于本机 Z_MANAGER/snapshots/20261219-deep。
