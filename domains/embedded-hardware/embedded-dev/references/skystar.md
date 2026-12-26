<!-- review: 2026-12-26 -->
# 天空星 STM32F407VET6 开发

适用于立创梁山派·天空星的 STM32 版。先核对板上丝印和工程 Device。资料中的 `原理图必读.md` 指明 VET6 与 C8、C9 的装配差异。只给出 F407、GD 版、Discovery 或 F407VG 验证工程时，不能沿用本板接线和链接范围。

## 先找匹配的工程

工作区根是含 `01_MCU` 的目录。本机可直接打开 `D:/EMBEDDED_WORKSPACE/01_MCU/STM32/Materials/F407VET6/index.html`，或在技能目录运行以下只读命令。脚本根据 `catalog.json` 核对实际路径，无须解压或执行厂商脚本。

```text
python -X utf8 scripts/skystar.py SHT20
python -X utf8 scripts/skystar.py 010 DMA
python -X utf8 scripts/skystar.py 014 硬件SPI
python -X utf8 scripts/skystar.py 原理图
python -X utf8 scripts/skystar.py RM0090 --workspace "<嵌入式工作区>"
```

多个词取交集。退出码 0 表示有结果，1 表示没有匹配，2 表示参数或资料有问题。缺库时先看用户指定的工程和[STM32 参考](stm32.md)，说明缺哪些原件，不推断板上已经接好模块。查询编译记录只能说明归档时的结果。

## 对照源码和板图

以下均为本批示例中的配置。原理图页码按 2024-01-17 版 PDF 计。先查该工程的 `app/main.c`、`bsp` 与实际纳入 Target 的文件，再对照板图、引脚分配图和实物。

| 要做的事 | 从哪里开始 | 容易弄错的地方 |
|---|---|---|
| 模板、点灯、按键 | 搜 `模板`、`002`、`006`，原理图第 2 页 | 模板已有 LED 和串口输出。示例 LED 用 PB2，按键用 PA0。PB2 兼有 BOOT1 标注 |
| 串口打印与 DMA 接收 | 搜 `005`、`010`，原理图第 1、8 页 | 010 在 main.c 配 USART1，PA9/PA10，115200。核对空闲中断、DMA2 Stream5 接收和 Stream7 发送，均选 Channel 4。再走[串口验证](serial-can.md) |
| 软件 I²C | 搜 `SHT20`，对比两个 `bsp/bsp_sht20.h` | 基础 012 的 SCL/SDA 为 PB6/PB7，传感器模块案例为 PA1/PA2。BH1750 的 `bsp/bsp_gy30.h` 定义 PB9/PB8，不能套用硬件 I²C 的引脚顺序 |
| ADC、SPI Flash | 搜 `011` 和 `014`，原理图第 4 页 | ADC 示例和 Flash 时钟均用 PA5。两个 014 分软件与硬件 SPI，均会擦写 W25Q128 的扇区 0。只查 ID 时先隔离写入路径，保护已有数据 |
| 屏幕与其他模块 | 搜 `显示 硬件SPI`、`MPU6050` 或驱动名 | 按控制器、接口、尺寸选版本。比较片选、复位、时序与已占用资源，按[总线排查](transport.md)逐个接入 |

查封装与复用用 DS8626 Rev 9 第 41 页起。查寄存器用 RM0090 Rev 19，F407 的 RCC 从第 213 页开始，GPIO 第 267 页，DMA 第 302 页，I²C 第 839 页，SPI 第 873 页，USART 第 965 页。换版后按章节名重新定位。

## 复用和验证

1. 修改前把选定的**整个工程目录**复制到 `01_MCU/STM32/Projects/F4/<新项目>` 或实验目录，保留相对目录结构。模板位于 `Templates/F4/JLC_F407VET6_Template`，例程位于 `Materials/Examples/F4/SkyStar`，均相对 STM32 根。厂家包内有同名顶层目录，禁止叠在一起解压。
2. 在 `project/MDK(V5)` 选择工程。厂家 `Project.uvprojx` 指定 ARMCC 5.06 Update 7，配套 `Local_AC5.uvprojx` 只把编译器选择改为本机 Update 5。切换编译器后重新构建全部文件。核实 Target `Project`、Device `STM32F407VETx`、DFP 2.17.1、`USE_STDPERIPH_DRIVER`、`STM32F40_41xxx` 和实际引用的 `startup_stm32f40xx.s`。核对 IROM 长度 `0x80000`。只根据文件夹里的启动文件名或 Pack 版本无法判断实际编译配置。
3. 先保留工程自带的 `libraries`。离线固件包目录标 V1.9.0，工程与离线包内 `stm32f4xx.h` 的版本宏均为 1.8.0。分别核对源码与发布说明。原理图第 5 页和模板 HSE_VALUE 均为 8 MHz，工程 Cpu 字段写 CLOCK(12000000)，运行时频率仍需实测。
4. 移植到现有 HAL/LL 工程时复用器件命令和协议，按目标工程重接 GPIO、时钟、中断、延时与总线，避免并入第二套启动和初始化。默认新项目仍按[STM32 工程起步](stm32.md)选工具。
5. 对照该工程日志记录错误和警告，区分编译、板上观察和实物条件。无线示例检查本地配置后再用，不输出凭据。擦写、驱动电机、运行下载工具和连接探针都需单独确认目标与授权。
