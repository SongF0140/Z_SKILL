# 用 Qt 和 YOLO 的经验接手第一块 MCU

学过上位机但刚接触固件时，先把一个已知输入从桌面送到 MCU 逻辑，再追到线路。用户要代做就直接交付证据。陪做时每一步只解释当前观察值、预期和失败分支。明确要学习时再进入教学校准。

## 从软件到板子

| 熟悉的做法 | 到固件后先看什么 | 能排除什么 |
|---|---|---|
| YOLO 输出类别与置信度 | 固定输入为类别 3、置信度 90%，用序号 42 跟踪 | 去掉摄像头和推理波动 |
| Qt 按 readyRead 分片拼包 | IRQ 或 DMA 负责搬运，解析器跨调用保留状态，消费端检查计数 | 区分分帧错误和丢字节 |
| QTimer 或事件循环 | 核对真实时基、回绕和队列延迟 | 区分毫秒时基错误与任务阻塞 |
| Qt Kit 和动态库 | 对照启动文件、SDK、链接脚本、ABI、目标内核 | 区分主机编译成功和目标能启动 |
| 断点调试与调用栈 | 保留固件摘要、异常帧、ELF 与 map | 防止把另一个版本的地址当作定位结果 |

## 可以直接跑的工程

在 embedded-dev 技能根目录执行。初始化只接受全新目录。把最后一行的路径换成自己的新位置。没有探针先不加 --probe。工具清单只证明命令路径存在。Windows 可重复传 --bin-dir 指向 Keil 或程序员工具目录，它只影响探测。

```powershell
python -X utf8 scripts/mcu.py doctor --require host
python -X utf8 scripts/mcu.py doctor --require arm
python -X utf8 scripts/mcu.py init D:/Z_ROOT/Z_PROJECTS/my-first-vision-link
```

进入生成目录，先从 README.md 和 test/check.c 查看期望结果。依次运行以下命令。

```powershell
python -X utf8 gate.py host
python -X utf8 gate.py ci
python -X utf8 tools/fault.py build/synthetic.json --elf build/vision.elf
```

按主机 → Qt → ARM → 可选模拟器 → 真板顺序。主机测 CRC、错帧、回绕、恢复和全部 256 个序号。Qt 6 工程在 qt/CMakeLists.txt，运行参数指向已生成的 replay 程序。ARM 门禁生成参考 ELF，检查 Flash 和静态 RAM，预留栈。CI 文件只在生成的工程中，上传或发布另行授权。可选的 gate.py ci --emulate 需要 Unicorn 和 llvm-objcopy。模拟器核对内存回执，不证明时钟、外设或电气条件。

## 从样例移植到真板

1. 先确定芯片完整料号、板图、供电、调试口、恢复方式、SDK 及生效构建目标。已有 CubeMX、Keil、SPL、GD32 或 CH32 工程保持原工具链。缺 SDK 从芯片厂商核对准确系列和许可，在模板内先测协议。不会自动下载或装驱动。
2. 运行 `python -X utf8 scripts/mcu.py doctor --probe`，Windows 检查 PnP 枚举与问题码，Linux/macOS 按设备名枚举。无匹配返回 1，信息获取失败不推断硬件损坏。只有串口设备也不能当成 SWD 已连接。RISC-V 可用 --require riscv 查编译器，ARM 示例不能直接给 RISC-V 使用。
3. 经确认后用厂商最小工程验证时钟、已有指示灯和串口。每次只加一项外设。保留板端构建标识、复位原因、输入字节和时间戳。不要烧录本例参考 ELF。按生成目录 README 的说明用实际 BSP 替换假时基和回执。
4. Qt 发 A5 5A 2A 03 5A 04，应收到 ACK 42 1。只把末字节改成 05，应无回执。再发 A5 5A 2B 03 3F 53，应收到 ACK 43 0。对齐发送、硬件接收、解析成功、回执到达四个计数。第一处不相符就是下一项实验。无真实板端日志标为未上板。
5. 交付前用实际固件的 map 文件核 RAM、Flash、配置页、Bootloader 和中断向量。检查断电恢复、失败回退及临时诊断移除。版本、协议、证据和未测项一起存档。

## HardFault 离线定位

只接受 Cortex-M3 的基本异常帧，现场 JSON 示意见生成的 build/synthetic.json。frame 按 R0、R1、R2、R3、R12、栈中 LR、PC、xPSR 的次序，exc_return 是异常入口的 LR。现场需另核 SP 范围及内存可信性。cfsr 与 hfsr 为捕获值，bfar 和 mmfar 按各自有效位显示。先只传快照读标志，使用真实记录的 elf_sha256 再传 --elf。无匹配证据不反查。压栈异常禁止定位，非精确错误和向量读取问题不把 PC 当作根因。参见 [ST PM0056](https://www.st.com/resource/en/programming_manual/cd00228163-stm32f10xxx-20xxx-21xxx-l1xxxx-cortex-m3-programming-manual-stmicroelectronics.pdf)。

## 上游深入阅读

[固定版本原始参考](https://github.com/Soul454/mcu-firmware-skill/tree/ee2cd63ccd84652c2e0abb523a06b93b574cba1e/skill/mcu-firmware/references) 的 16 篇资料及完整模板保存在本机 Z_RESOURCES/mcu-firmware-ee2cd63.zip。按下面的文件名在 skill/mcu-firmware/references 内查找。把原文当案例核对，示例脚本不自动运行，参数、烧写和提交按当前工程授权。

| 场景 | 参考文件名（省略 .md） |
|---|---|
| 识别工具与板型 | windows-toolchain、gd32-and-ch32、bringup-and-review |
| 分层、协议与测试 | layered-architecture、protocol-design、host-testing |
| 构建与内存 | build-and-ci、linker-and-memory |
| 真板异常 | hil-debugging、hardfault-debugging、power-and-reliability |
| 并发、缓存与实时性 | interrupts-and-dma、rtos-freertos |
| 更新与交付 | bootloader-and-ota、change-log-and-docs、git-and-release |

本机 Qt 所带 MinGW 的 ld.lld 直接传 -T 会拒绝链接。显式指定 GNU 驱动模式和 -m armelf 后成功生成 ARM ELF。该结论依据本机 LLVM 18.1.5 与参考工程，不替代实际芯片的厂商链接方案。
