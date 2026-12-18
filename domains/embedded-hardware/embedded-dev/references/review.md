<!-- review: 2026-12-18 -->
# 只读审查

用户要求审查时只用现有文件、构建产物、日志和离线样本。按涉及的部分选一节。不要启动编译或下载工具、打开串口、连接探针、发送帧、写寄存器或改变设备状态。资料不足的项标“待验证”，同时给出能消除歧义的一份证据。

## ESP32 工程、引脚与分区

- **确认审查对象**。记录工程版本、目标、SDK、板卡和模组变体。对比目标配置、生成的 `project_description.json` 和启动横幅。记录不一致时先排除旧构建。芯片系列相同也不能直接套用另一变体的 GPIO 表。
- **引脚逐个核对**。从板级定义、条件编译分支和运行时初始化还原“信号 → 实际 GPIO → 方向 → 使用阶段 → 共用者 → 原理图或手册页码”。重点查启动绑带、Flash/PSRAM 占用、调试接口和外围上下拉。区分同一总线的合法共享、分时复用和同时驱动。未提供模组型号时保留不确定项，不推荐替代引脚。
- **容量用最终产物算**。比较生成分区表和配置表，按偏移排序检查对齐、区间重叠以及末地址与实际 Flash 的关系。按目标槽大小减去最终待写入的应用镜像字节数，含签名时以签名后大小为准。若走 OTA，逐个核对可能写入的槽与回退条件。不要用 ELF 文件大小或整片 Flash 容量代替。
- **崩溃只绑定原构建**。找首个异常和前序事件，分开记录复位原因、异常类型、CPU 核和 PC。核对启动日志给出的应用 ELF 摘要与留存 ELF，再按架构选对应的地址解析工具。缺失或摘要不匹配就止于异常分类。栈顶函数可能是检测出错的位置，沿调用者和输入条件追到可证实的原因。

例如，目标槽 1 MiB，镜像 202 304 字节，则余量 846 272 字节。这个结论只适用于该槽的空间检查。若没有实物 Flash 信息，不能断言整张分区表适合实物。

核对依据为乐鑫 [GPIO](https://docs.espressif.com/projects/esp-idf/en/v5.1.2/esp32s3/api-reference/peripherals/gpio.html)、[分区表](https://docs.espressif.com/projects/esp-idf/en/v5.1.2/esp32s3/api-guides/partition-tables.html) 与 [异常定位](https://docs.espressif.com/projects/esp-idf/en/v5.1.2/esp32s3/api-guides/fatal-errors.html)。

## 串口和 CAN 记录

1. 先确认文件来源、捕获时间范围、时钟基准、接口参数、丢帧计数和过滤规则。优先读取已有原始记录。部分开发板在打开串口时会受 DTR/RTS 影响而复位，[乐鑫说明](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/boot-mode-selection.html)给出了电路条件。
2. UART 分方向列出时间、字节偏移、长度、Hex 和解码结果。按[通信分层](transport.md)离线重组。若材料只有终端截图，就无法证明不可打印字节是否存在。多个读取者可能争用端口，先核实原采集者。
3. CAN 对照通道、标准/扩展帧、标识符、经典 CAN/CAN FD、DLC 与实际数据长度。按通道、帧格式和 ID 分组统计总数与相邻时间差。解码标注 DBC 版本、位序、缩放和单位。未知字段保持原始值，不猜测物理意义。
4. 例如，同组帧出现在 0、10、30 ms，间隔分别为 10、20 ms。若契约是每 10 ms 一帧，20 ms 附近缺少一次观测。先查采集丢包、过滤和时钟。单凭这份日志不能判定发送端漏发。

## Qt C++ 审查

从一个真实入口追踪到一个可观察结果。记录文件与行号、触发条件、对象寿命、执行线程和错误路径。每个发现都说明如何用已有证据复核。

| 场景 | 核对点 | 用来排除误报的证据 |
|---|---|---|
| 设备重连后一次更新两次 | 比较首次连接和重连的 connect 路径、连接句柄及旧对象的销毁时机 | 如果旧发送者已销毁，检查是否存在两次真实输入，不能仅凭两处 connect 判重 |
| 窗口关闭后仍收到数据 | 对照 lambda 捕获对象、连接的 context 和接收者寿命，查已排队事件与关闭顺序 | 有 context 时 Qt 会在其销毁后自动断开，但仍要检查独立捕获的指针是否更早失效 |
| 停止卡住或界面冻结 | 分清 QThread 对象所在线程和工作线程，核对跨线程投递、阻塞等待、定时器与 SQL 连接 | 画出谁在等谁。仅出现 wait 或 moveToThread 无法证明死锁 |
| 显示成功但未落库 | 沿信号、解析、写入、提交和错误反馈逐步追踪相同序号 | 确认是否设计为抽样显示、批量提交或主动丢弃无效帧 |

参考 Qt 6.5 [QObject](https://doc.qt.io/qt-6.5/qobject.html) 与 [线程和 QObject](https://doc.qt.io/qt-6.5/threads-qobject.html)。验证方案见[上位机联调](qt.md)。

## 来源与复核

2026-12-18 核对以下版本的方法，在本库独立编写检查步骤。没有引入上游脚本、插件、系统提示或硬件权限。上游更新或本地 SDK 变更时重新核实相关条目。

- [ESP32 Workbench 的引脚、发布与崩溃审查](https://github.com/agodianel/esp32-claude-workbench/tree/5aed385c6be4d533aee01d4e2852f18cf5a06993/skills)
- embeddedskills 的[串口](https://github.com/zhinkgit/embeddedskills/blob/1f3566d33654f8a10b3467da78a11d1b04143fac/serial/SKILL.md)和 [CAN](https://github.com/zhinkgit/embeddedskills/blob/1f3566d33654f8a10b3467da78a11d1b04143fac/can/SKILL.md)记录与解码
- [Qt 官方 C++ 审查](https://github.com/TheQtCompanyRnD/agent-skills/blob/6b14b705c2cda548cf7d40d0473320ffea5bb642/skills/qt-cpp-review/SKILL.md)
