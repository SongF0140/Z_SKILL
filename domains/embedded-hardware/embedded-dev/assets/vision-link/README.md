# Vision Link · 从检测框到固件回执

本例模拟 YOLO 已经给出的检测结果。PC 只传序号、类别和置信度，不传图像。MCU 校验字节流并决定是否超过阈值，Qt 读取回执。没有摄像头、模型权重或板子也能完成前四步。

## 1 · 先看行为

在这个目录用 Python 3.10+ 运行 `python gate.py host`。需要 GCC 或 Clang。先读 test/check.c，再看 service/vision.c。可修改 config/settings.h 中的阈值，观察 70% 的边界用例如何发现行为变化。改回后重跑。

| 来源 | 帧或输出 |
|---|---|
| 序号 42，类别 3，置信度 90% | A5 5A 2A 03 5A 04 |
| 同一帧末字节变成 05 | CRC 错，丢弃，不应产生回执 |
| 序号 43，类别 3，置信度 63% | A5 5A 2B 03 3F 53 |
| 接收端预期 | 第一行 ACK 42 1，第二行 ACK 43 0 |

六个字节依次为双字节同步头、序号、类别、0–100 的整数百分比、前五字节的 CRC-8/SMBUS。序号和类别各限 0–255。检测框从推理端取出后调用 `bridge.encode(seq, int(label), float(confidence))`，序号可按 256 回绕。未定义无目标帧、重传、鉴权或执行器指令。类别只随帧传入，不参与本例判定。连续两字节相隔达到 50 ms 即丢弃半帧。每个有效帧回一行 ASCII，重复序号也回执。训练数据、浮点阈值和串口数据分开排查。

## 2 · 复用 Qt 经验

用 Qt Creator 打开 qt/CMakeLists.txt，选择 Qt 6 的桌面 Kit，给程序传入 build/replay.exe 的绝对路径（Linux 下为 build/replay）。也可用 CMake 配置并构建。程序通过 QProcess 测试宿主进程，脚本里的“间隔 十六进制字节”仅用于注入测试。实际串口发送原始六字节，按换行缓存 ACK。一次 readyRead 可能只到半条或多条。演示中的阻塞等待仅用于命令行回归。

## 3 · 从桌面到 Cortex-M3

`python gate.py ci` 使用 Clang、LLD、llvm-size、llvm-nm 做 ARM 参考链接与预算检查。build/build.json 含 ELF 指纹、容量与符号，build/vision.map 用于定位占用。可加 `--flash 100` 验证超预算失败。预算单位为字节，静态 RAM 之外预留 2048 字节栈，未测实际峰值。需要 Unicorn 和 llvm-objcopy 时才加 `--emulate`，模拟器执行从复位向量开始的指令，预期邮箱 0xAC002A01。

**不要把本例 ELF 烧到板子。** mcu/sim.c 用自增计数模拟时间，app/main.c 只放最小向量表，没有真实中断、外设和芯片初始化。参考内存布局只为离线实验服务。

## 4 · 用合成现场验证调试工具

运行 `python tools/fault.py build/synthetic.json --elf build/vision.elf`。预期在 feed 定位到 service/vision.c，DIVBYZERO 和 FORCED 来自手工构造的状态字。该函数并未真实除零。换错版本应被 SHA-256 拦截。实际现场不能事后拿候选 ELF 的摘要填回去。没有构建证据就先去掉 --elf，仅解读寄存器。

## 5 · 迁入真实工程

保留 CubeMX、Keil 或厂商工程原本的启动、时钟与链接文件。仅引入 common、config、driver、service 和 bsp 接口。以项目的毫秒时基实现 tick_ms，按行异步发 ACK 实现 write_ack。生产代码排除 app/main.c、mcu/sim.c、test 和合成数据。中断只记时间和入队，主循环消费时保留真实到达间隔。若队列有积压，将接收时间作为显式参数传给解析器。先用串口回放固定两帧和坏帧，再接推理结果。未确认板型、串口电平、恢复方式和操作权限之前不连接或烧录。

## 验收记录

把板卡版本、SDK、工具链、镜像摘要、测试输入、实测字节与时间、失败位置、回退方法分别记录。程序默认无 HIL 结论。CI 仅运行主机和 ARM 参考构建，真实板型需另接厂商构建命令及实测证据。

## 6 · 离线核验串口记录

运行 `python check_trace.py test/simulated.jsonl`。这份记录是模拟数据。用真实分析仪导出的文件时，每行填写单调递增或相同的毫秒时间 ms、方向 dir 和十六进制 hex。tx 每行一个完整请求，rx 可分段，最后一行用 end 表示观察结束。固定按正确、高分帧坏校验、正确低分的顺序。默认每次发送后至少观察 100 ms，超过窗口才回执或坏帧被接受均报错。该窗口是样例约定，可用 --window-ms 调整。检查器仅证明日志满足约定，必须另存板型、构建摘要和采集来源才能作为上板证据。
