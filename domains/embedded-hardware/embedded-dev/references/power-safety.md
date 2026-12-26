<!-- review: 2026-12-26 -->
# 上电、接线与防烧板核对单（MCU + 嵌入式 Linux）

> 软件工具（`dsh-firmware`、CubeMX、Keil、`RKDevTool`、SSH）**看不见**真实电源、杜邦线、FPC 排线和外部负载。凡涉及首次上电、改接线、接探针/调试串口、接 CSI/DSI/HAT、接 5V 模块或驱动电机/继电器，先过一遍本页。

参考来源（方法蒸馏，未引入外部脚本）：
- ST 官方硬件设计指南：[AN2586](https://www.st.com/resource/en/application_note/an2586-getting-started-with-stm32f10xxx-hardware-development-stmicroelectronics.pdf)（F1）、[AN4488](https://www.st.com/resource/en/application_note/an4488-getting-started-with-stm32f4xxxx-mcu-hardware-development-stmicroelectronics.pdf)（F4）
- GitHub 公开实践：[donghuixin/low-power-iot-hardware-design](https://github.com/donghuixin/low-power-iot-hardware-design)（`bringup-production.md`）、[tocksin/placard](https://github.com/tocksin/placard/blob/main/docs/hardware/BRINGUP.md)、[Pikafu/pcb_design](https://github.com/Pikafu/pcb_design)、[lf-edge/eve](https://github.com/lf-edge/eve)（`docs/HARDWARE-BRINGUP.md`）

## 1. 断电检查（未插 USB、未接电源）

- **目视**：核对芯片 1 脚朝向、电解/钽电容与二极管极性、细间距引脚有无连锡/虚焊、杜邦线是否插偏一排。
- **万用表测短路**：打到通断/电阻档，测 `3.3V-GND`、`5V-GND`、`VBAT-GND` 以及**不同电源轨之间**。大电容刚接触时瞬低属正常；持续接近 `0 Ω` 或长鸣必须停下排查，**严禁通电碰运气**。
- **核对接口线序**：对照丝印确认 SWD 排针（`VREF/3.3V`、`SWDIO`、`GND`、`SWCLK`、`NRST`）与探针一一对应，再插线。**禁止带电插拔排线**（极易瞬间偏移，把 5V 戳进 GPIO）。
- **防静电**：接触裸板前先释放静电（防静电手环/垫或先触接地的金属）。

## 2. 受控首次上电（冒烟测试）

- **先裸板后外设**：断开所有扩展板、传感器、屏幕、电机和舵机，只给最小系统板供电。
- **限流上电**：优先用可调稳压电源并设低限流（空载 STM32 建议先设 `50–100 mA`）。若一上电立刻进入恒流限流（CC）或 LDO / MCU 明显发烫，**立刻断电**。
- **逐级量电压**：用直流电压档依次核实 `VIN/5V → 3.3V → VDDA` 在目标范围内，以及 `NRST` 为高电平（未被意外拉低）。
- **最小固件**：验证供电与 SWD 读出芯片 ID 后，先跑最小闪灯/串口例程，再**一次只接一个**外设模块。

## 3. 多电源、探针与串口防倒灌

- **明确唯一供电来源**：USB、外部电源、探针 `3.3V` **不得盲目并联**（部分 ST-Link/DAPLink 克隆版会直出 `3.3V`，与板载稳压打架会烧稳压芯片或 USB 口）。先确认探针 `VREF` 是检测脚还是供电脚。
- **防信号倒灌（Back-powering）**：独立供电的 USB 转串口、传感器或另一块板，若在 MCU 断电（`VDD = 0`）时仍向 GPIO 输出高电平，会经内部寄生/ESD 二极管倒灌。不同电源域尽量同步上电，或加隔离/支持掉电高阻（`Ioff`）的电平转换芯片。
- **先共地再接信号**：非隔离 TTL UART / I2C / SPI 必须共地；**RS-232（±12V）严禁直连 TTL UART**；**RS-485 A/B 与 CANH/CANL 严禁短接电源**。

## 4. GPIO 耐压、推挽对顶与感性负载

- **查清是否 5V 容忍（`FT`）**：不能凭印象假设 STM32 引脚耐 5V。查数据手册引脚表确认是否为 `FT`（**模拟/ADC 脚与非 `FT` 脚严禁直连 5V**）；且 `FT` 容忍通常以芯片已正常上电（`VDD > 0`）为前提。
- **`FT` 接 5V 上拉只能用开漏**：不要把推挽输出或冲突的内部上拉直接接到 5V；需留意数据手册的注入电流（`I_INJ`）上限，噪声或高压接口串限流电阻。
- **禁止推挽对顶**：接外部模块信号脚前先核对输入/输出方向，避免两端同时配成推挽输出且一高一低造成短路。
- **感性/大电流负载隔离**：直流电机、舵机、继电器、电磁阀必须**独立供电 + 共地 + 驱动芯片/续流二极管**，严禁直接从 MCU IO 或板载 `3.3V` 排针取电。未确认机械限位和电流前不启动执行器。

## 5. STM32 最小系统与防锁死（AN2586 / AN4488）

- **去耦与核心电容**：确认每组 `VDD/VSS` 就近有去耦电容（常见 `100 nF` + 总体储能电容）、`VDDA` 滤波良好；F4 等带内部稳压器的型号确认 `VCAP` 电容按手册装配且 ESR 达标。
- **启动脚与复位脚**：`BOOT0` 不悬空（正常运行通常经下拉电阻接地）；`NRST` 检查滤波与复位按键未卡死。注意天空星等开发板 `PB2` 兼有 `BOOT1` 复用。
- **调试口不锁死**：常规固件保留 `PA13/PA14`（`Serial Wire`）。烧录前确认 `dsh-firmware` SWD 守卫通过；遇 Option Bytes、读保护（RDP）或擦除操作先停下确认恢复路径。
- **风险例程单独核对**：如天空星 `014` 两个 SPI Flash 例程会擦写 `W25Q128` 扇区 0，只读 ID 时先隔离写入路径；所有下载、擦写与驱动执行器均需单独授权。

## 6. 嵌入式 Linux 开发板 / SoC 专项（树莓派 / 香橙派 / RK3506 / i.MX）

Linux SBC 芯片多为先进制程、带多路电源管理（PMIC）和高速接口，比普通 MCU 更容易一插错就废片：

- **`1.8V` / `3.3V` / `5V` 逻辑电平陷阱（最高发）**：
  - 树莓派标准 40 针 GPIO 和大多数调试串口是 **`3.3V`（非 5V 容忍）**；Rockchip（如 RK3506/RK3588）、NXP i.MX、Jetson 等平台的**部分 GPIO 银行 / 摄像头控制 / 音频或 UART 口可能是 `1.8V`**。
  - **接 USB 转串口前必须查当前板卡原理图**：严禁拿 `5V` 档接 Linux 板；若板侧为 `1.8V` 银行，拿 `3.3V` 适配器直接插也会击穿 IO 或 SoC。混合电平必须用双向电平转换芯片，且上拉接对电源轨。
- **PMIC 上电时序与禁双路供电**：
  - 禁止同时从 **GPIO 5V 排针** + **USB-C / 圆口电源 / PoE** 并联供电（会绕过板载保护芯片或让 PMIC/稳压打架）。
  - Linux 板先接好主电源上电，再接独立供电的 USB-TTL/传感器（防信号脚经 ESD 二极管**倒灌**到 `1.8V` / `3.3V` 轨引发 PMIC 闩锁损坏）。
  - 自研底板/核心板按 `VIN/5V → 3.3V → 1.8V → DDR/VDD_SOC` 逐级量电压与 `PWR_GOOD` / `RESET_OUT#`，绝不往 `1.8V` 轨外接乱灌电。
- **CSI / DSI / FPC 排线与高速口禁热插拔**：
  - **断电彻底后再插拔** CSI 摄像头、DSI 屏幕、eMMC 模块、M.2 / PCIe 与 HAT 扩展板（热插拔瞬态极易击穿 MIPI D-PHY）。
  - **不要假设同名 FPC 口线序相同**：不同品牌板卡/相机排线可能金手指朝向相反或供电脚错位；插偏一格把 `3.3V/5V` 送进 MIPI 差分对会直接烧毁 SoC 接收端。扣卡扣前目视对齐再轻推锁紧。
- **供电功率、散热与大电流隔离**：
  - 选用额定电流充足且稳压的电源（树莓派/香橙派常见 `5V 3A–5A`）；欠压会导致反复重启、掉盘或损坏 SD/eMMC。
  - 跑高负载/AI 推理（如 YOLO、模型测试）前装好散热片或风扇，留意 SoC 与 PMIC 温升；GPIO 排针 `3.3V` / `5V` 不得直驱电机、继电器、舵机。
- **系统关机与刷机防损（软件也会变砖/毁盘）**：
  - 尽量用 `sync; poweroff` 安全关机后再拔电，避免在写 SD/eMMC 时直接断电造成文件系统损坏。
  - 刷写镜像（`dd`、`SDDiskTool`、`RKDevTool`、Imager、`flashcp`）前**双重核对目标设备号/盘符/容量**，严防误擦宿主系统盘或误刷错误电压的 eMMC/SPI Flash 镜像。
  - 慎用 `i2cset` / `devmem` 直接改 PMIC 寄存器或电源域电压（调高核心电压可直接烧毁 SoC），写入前必须对照当前芯片手册与设备树（`.dts`）并单独确认。

## 八条红线速记

1. 没测电源-GND 短路前，不首次上电。
2. 不断电，不插拔杜邦线、SWD、CSI/DSI FPC 排线、eMMC 或 HAT。
3. 不确认供电唯一性，不同时插 USB / 外部电源 / GPIO 5V / 探针 3.3V。
4. 不查原理图/手册确认电压域（`1.8V` / `3.3V` / `FT`），不接信号或 USB-TTL（尤其 `5V` 与 ADC 脚）。
5. 不独立供电和加驱动/续流，不直接带电机/舵机/继电器。
6. 不同板卡的 FPC 排线不盲插，扣锁前核对金手指方向与引脚对齐。
7. Linux 刷机（`dd`/`RKDevTool`）与写 PMIC（`i2cset`/`devmem`）前双重核对目标与电压。
8. 烧录/关机前不确认 SWD 未关、擦写范围与 `sync; poweroff`，不贸然操作或拔电。
