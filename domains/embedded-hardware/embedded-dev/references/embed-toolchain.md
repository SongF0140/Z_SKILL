# 嵌入式工具链契约、调试决策与分析（融合 embed-ai-tool）

蒸馏自 [LeoKemp223/embed-ai-tool](https://github.com/LeoKemp223/embed-ai-tool)（提交 `7684d0e`，2026-12-19 核对）。本页只吸纳方法契约、决策树与离线分析脚本；不引入自动烧录器、不自动连接探针或执行写设备命令。

## 1. 工程画像与统一动作词

先读现有画像或配置文件再动手，避免重复探测。显式用户输入始终覆盖自动探测结果。

| 核心字段 | 含义 |
| --- | --- |
| `workspace_root` / `workspace_os` | 固件工作区绝对路径与宿主 OS（`windows` / `linux` / `macos`） |
| `build_system` / `toolchain` | `cmake` / `idf` / `keil` / `makefile` / `platformio` / `iar` 与编译器家族 |
| `target_mcu` / `board` / `rtos` | 精确料号、开发板与 RTOS（`freertos` / `rt-thread` / `zephyr`） |
| `artifact_path` / `artifact_kind` | 产物路径与格式（**优先级：`ELF` > `HEX` > `BIN`**） |
| `probe` / `openocd_config` / `jlink_device` | 调试器、OpenOCD 配置顺序、J-Link 设备与 `SWD`/`JTAG` |
| `serial_port` / `baud_rate` | 串口设备（Windows `COMn`、Linux `/dev/ttyUSBn`）与波特率 |
| `idf_path` / `idf_version` / `idf_target` | ESP-IDF 安装根、精确版本与目标芯片 |

**硬规则**：
- **绝不猜测 `BIN` 烧录基地址**；基地址未知时必须阻塞询问。
- 探测到多个同等合理的板卡、探针、串口或 preset 时，**返回阻塞并列出候选项**，禁止静默任选。
- 统一动作词：`detect` → `build` → `flash` → `attach` → `monitor` → `reset` → `verify`。

## 2. 统一结果状态与 7 类失败分流

结论归入四种状态之一：`success`、`partial_success`、`blocked`（存在高风险未知项主动停下）、`failure`（信息已足够但执行失败），并配套 `summary`、`evidence`、`next_action` 与 `failure_category`：

| `failure_category` | 触发场景 | 必须给出的信息 |
| --- | --- | --- |
| `environment-missing` | 缺 `cmake`/`openocd`/`gdb`/`pyserial` 等 | 缺失依赖、探测方式与最小安装路径 |
| `project-config-error` | preset 损坏、工具链文件缺失、OpenOCD 配置无效 | 具体出错配置文件或缺失项，禁止猜测 |
| `connection-failure` | 探针未接、USB claim 失败、串口消失 | 尝试过的端口/探针与最可能物理/驱动原因 |
| `artifact-missing` | 缺 ELF、多 HEX 候选、`BIN` 缺基地址 | 搜索范围、候选列表或缺失路径 |
| `target-response-abnormal` | 校验不一致、无法停核、循环复位、符号不匹配 | 异常发生阶段与下一步诊断动作 |
| `permission-problem` | 串口不可写、USB 被拒、构建目录只读 | 被拒绝资源与最小权限修复 |
| `ambiguous-context` | 多板卡/多串口/多 preset 并存 | 完整候选列表及解除阻塞所需的唯一问题 |

## 3. 调试决策树（GDB / OpenOCD）

- **代码有明显标志/触发变量** → 先查源码逻辑，别急着拉调试器。
- **第 N 次循环 / 定时 / 空指针 / 非零错误码崩溃** → 首选 **GDB 条件断点**（一次命中，附完整栈与寄存器）：
  - `break main.c:100 if loop_count >= 100`
  - `break driver.c:50 if ptr == NULL`
  - `break hal_i2c.c:75 if error_code != 0`
  - `break main.c:200 if HAL_GetTick() > 10000`
- **单步分析控制流** → GDB 普通断点 + `stepi`（确认使用 `-g` 且 `-O0`/`-Og`，**必须用 ELF 而非 HEX**）。
- **只确认程序是否在跑** → OpenOCD Telnet 快速 `halt` / `reg pc` / `resume`（禁止用 Telnet 反复暂停赌循环进度）。

## 4. RTOS 故障速查与关键内核变量

- **栈溢出**：查 `uxTaskGetStackHighWaterMark()`、SP 是否越界、栈底 `0xa5a5a5a5` 填充是否被覆写；大数组改 `static` 或堆池。
- **优先级反转**：共享资源用 `xSemaphoreCreateMutex()`（支持优先级继承），勿用二值信号量充当互斥锁。
- **ISR 误用阻塞 API**：中断内仅用 `*FromISR` 版本并配合 `portYIELD_FROM_ISR(xHigherPriorityTaskWoken)`。
- **内核定位符号**：
  - FreeRTOS：`pxCurrentTCB`、`pxReadyTasksLists`、`xDelayedTaskList1/2`、`xSuspendedTaskList`、`uxCurrentNumberOfTasks`
  - RT-Thread：`rt_current_thread`、`rt_thread_ready_priority_group`、`rt_object_information`
  - Zephyr：`_kernel`、`_kernel.current`、`_kernel.ready_q`

## 5. 离线固件内存报告（`scripts/map_report.py`）

纯标准库、只读解析 **GCC `.map`**（`Memory Configuration` + 段大小/符号）与 **Keil ARMCC/ARMCLANG `.map`**（`Total RO/RW/ROM Size` 与 `Code/RO/RW/ZI-data`）：

```bash
python -X utf8 scripts/map_report.py path/to/app.map --top 10
python -X utf8 scripts/map_report.py new.map --compare old.map --flash-bytes 65536 --ram-bytes 20480
```

退出码：`0` 成功，`1` 超过 `--warn-percent`（默认 85%），`2` 参数或无法解析。

## 6. 串口 Shell / 逻辑分析仪关键核查

- **串口 Shell 交互**：默认 `utf-8` + `LF`；乱码先试 `gbk` 再看 `--hex`；无响应试 `CRLF`；RS-485 半双工需关注 RTS 换向延迟与逐字符回显。
- **逻辑分析仪（Saleae Logic 2）**：通道映射属于物理接线（AI 无法探测），须明确说明 `SCL/SDA` 或 `CLK/MOSI/MISO/CS` 或 `RX/baud`；采样率建议 I2C/UART/CAN ≥ 4 MHz、高速 SPI ≥ 16~24 MHz；**采集窗口内必须有真实通信**，默认产物落到 `.captures/logic-analyzer/`。

## 7. MISRA-C 2012 高频审查红线（速查）

- **原型与链接**（8.4 / 8.7 / 8.9）：外部函数必先在头文件声明；仅单 TU 使用的函数/对象加 `static`；仅单函数使用尽量局部化。
- **类型与移位**（10.3 / 10.4 / 11.3 / 12.2）：禁隐式缩窄和混符号比较；禁跨类型指针强转（用 `memcpy`）；禁移位 ≥ 位宽。
- **控制流与返回值**（14.4 / 15.7 / 16.4 / 17.7）：条件显式写 `!= NULL`；`else if` 链补 `else`；`switch` case 补 `break` 或显式注释 fallthrough；忽略返回值须显式 `(void)`。
- **宏与动态内存**（20.7 / 21.3）：宏参数必须加括号；MCU 运行期尽量避免 `malloc`/`free` 防碎片，优先静态分配或内存池。
