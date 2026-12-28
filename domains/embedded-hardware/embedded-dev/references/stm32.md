<!-- review: 2026-12-26 -->
# STM32 工程起步与调试

## 立创梁山派·天空星 STM32F407VET6

已知是天空星或明确要查配套资料时，先按[天空星板级索引](skystar.md)选工程和板图。仅给出 F407 系列时，先核对后缀和板号。标准库例程、F407VG 的 CubeMX 验证工程与下文 F103C8 示例各有独立配置。

若是 **STM32F103 + CubeMX / HAL 从零渐进学习**（GPIO → 中断 → 定时器/PWM → UART 阻塞/IT/DMA → ADC → 显示屏），转[渐进学习路线](stm32-hal-learning.md)。

## 新建时先从 STM32CubeMX 开始

1. 对照具体芯片或开发板、封装和板图。先定调试接口、时钟源和引脚冲突，再配置需要的外设。串口例子先核对 TX/RX、时钟与帧格式，按实际收发方式决定是否配中断或 DMA。
2. 记录 `.ioc`、工具和固件包版本，按实际开发环境选择输出工程。用 CubeMX 不限定 IDE、编译器或 HAL/LL。先让最小工程构建，再单独验证设备收发。
3. 已有 `.ioc` 时先核对它与实际编译的初始化代码是否一致。重生成前保留可恢复基线，检查用户代码区及区外改动，获准后先在隔离副本比较差异。不能因为现场有 `.ioc` 就直接覆盖工程。

配置入口见 ST [STM32CubeMX](https://www.st.com/en/development-tools/stm32cubemx.html)。

## 既有工程先认出配置与构建方式

| 证据 | 应走的路径 | 首查项目 |
|---|---|---|
| `.ioc`、`HAL_Init`、`HAL_UART_*` | CubeMX / HAL | 芯片与时钟树、生成的初始化与 MSP、用户代码区、中断和回调是否衔接 |
| `.uvprojx`、`USE_STDPERIPH_DRIVER`、`stm32f10x_*.c` | 标准外设库 SPL | 当前 Target、Device、Pack、编译器版本、启动汇编、预处理宏、包含目录和实际参与构建的源文件 |
| `LL_*` 或直接访问寄存器 | LL / 寄存器 | 使能时序、位定义、标志清除和外设所有权 |

Keil 是开发环境。工程后缀不足以判断驱动库。混用库时先找出每个外设的实际初始化者，不为修复串口就迁移框架、升级编译器或重新生成工程。

## 与 DSH `dsh-firmware` 的共用边界

本机若同时装有 DSH 的 `dsh-firmware`（原 `dsh-stm32`），不是两套完全割裂的环境，而是**底座共用、后端分流**：

| 维度 | `dsh-firmware`（CMake/GCC 路线） | Keil / `.uvprojx`（ARMCC/Armclang 路线） |
|---|---|---|
| 底层工具与数据 | 共用用户配置（`~/.dsh-firmware/config.json` 或兼容旧 `~/.dsh-stm32/config.json`）、CubeMX 与固件库、MSYS2（`arm-none-eabi-gcc`/`gdb-multiarch`/`openocd`） | 同机保留 Keil MDK 5 与 DFP；不改动 `dsh-firmware` 配置 |
| 构建后端 | 仅支持工程自带 CMake Presets（Ninja + `arm-none-eabi-gcc`），无 Keil/UV4 后端 | 用本机 `UV4.exe` 按 `.uvprojx` / Target 构建（例如天空星 34 个标准库工程） |
| 桌面壳子 | 调试台 UI、画布、斜杠命令、会话事件总线仅在 DSH 桌面端运行；`headless` profile 默认未装该插件 | 命令行脚本可直接调用 `dsh-firmware/lib/engine/*`（零外发、零额度）或 `UV4.exe` |

使用 DSH CLI 时先核对实际命中版本（避免 PATH 指向旧版 `dsh.cmd` 而官方桌面版自带新版 CLI）。仅做本地体检、`.ioc` 解析或构建时，优先直接调引擎或本机脚本，不触发外部模型调用。

## Keil 与 STM32F103C8 示例

以下实例面向 STM32F103C8 的 Keil MDK 工程。其他型号重新查对应参考手册与板图。项目文件说明编译目标，不能据此认定桌上的板卡、晶振或接线。

1. **只读基线**。对 F103C8，核对 64 KiB Flash、20 KiB SRAM、链接地址与实际引导方式。使用 SPL 3.5.0 时检查中容量启动文件 `startup_stm32f10x_md.s`、有效的 `STM32F10X_MD` 定义及 `system_stm32f10x.c`。宏可能来自头文件。检查工程选定 ARMCC 5 还是 Armclang 6，不能以安装目录中有哪个编译器推断正在使用哪个。
2. **构建证据**。先看原有构建日志、MAP、AXF 与源代码时间。需要重编译时用获准的隔离输出，记录 Target、首条错误和最终尺寸。找不到符号先检查源文件是否加入当前 Target。重复向量表先查是否选中了两份启动文件。未开启 HEX 输出的工程可以只生成 AXF。
3. **时钟链**。从晶振或内部时钟、PLL、AHB、APB 分频推到 PCLK。查看 `SystemInit`、`HSE_VALUE`、`SystemCoreClock` 与运行时 RCC 值。区分工程窗口填的频率、源码里的期望值与实际工作频率。F103 的 USART1 在 APB2，USART2/3 和 bxCAN 在 APB1。不要给 USART 或 CAN 套用定时器的倍频规则。
4. **引脚与方向**。先对板图、封装及 AFIO 重映射。F103C8 的 USART1 默认 TX/RX 为 PA9/PA10，重映射可到 PB6/PB7，检查 I2C1 冲突。CAN 默认 RX/TX 为 PA11/PA12，可重映射至 PB8/PB9。复核 USB 共用资源和板载接线。重映射时检查 AFIO 时钟。表中示例不能代替实物确认。
5. **断点与串口**。经授权后才连接调试器、复位或烧录。记录探针、目标电压参考、SWD 接口和工程镜像。沿复位入口、`SystemInit`、`main`、外设初始化、第一次发送逐步缩小范围。调试器暂停可能破坏通信时序，时序问题优先看时间戳、计数与波形。
6. **接收异常**。SPL 从轮询到中断再到 DMA，一次只换一种方式。核对外设和 GPIO 时钟、复用推挽 TX 与输入 RX、发送接收使能、RXNE、NVIC 和启动文件中的处理函数名。查 ORE/FE/NE/PE 及对应清除顺序。中断只搬运字节、记溢出，解析留给主循环或任务。后续按[串口和 CAN 调试](serial-can.md)验证。

交付时分别列出工程证据、构建结果、探针连接、设备响应与未测项。遇到读保护、擦除、选项字节或调试口复用，先停止写入，说明影响和恢复路径。

依据为 ST [F103x8/xB 数据手册](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf)、[RM0008 参考手册](https://www.st.com/resource/en/reference_manual/rm0008-stm32f101xx-stm32f102xx-stm32f103xx-advanced-arm-based-32-bit-mcus-stmicroelectronics.pdf)、[STM32F10x 标准外设库](https://www.st.com/en/embedded-software/stsw-stm32054.html)。查 RCC、AFIO、USART、bxCAN 和具体封装表。
