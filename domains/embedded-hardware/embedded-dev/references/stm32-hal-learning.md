<!-- review: 2026-12-28 -->
# STM32F103 CubeMX / HAL 渐进学习路线

面向刚上手 **STM32F103 + CubeMX + HAL** 的学习者，提炼“概念自检 → HAL API → 最小实验 → 变式排障”的渐进主线。配合 `good-learning`（单题校准、先预测再改动）和 `knowledge-map`（把验证过的判断挂进个人笔记库）使用。

> 下文涉及的引脚、晶振和外设映射均为学习核对示例，**不是默认接线**。动手前先核对当前芯片型号、封装表、板卡原理图及[上电与防烧板核对单](power-safety.md)。工程配置与既有 SPL/Keil 分流见 [STM32 工程起步与调试](stm32.md)。

## 学习闭环（每个模块按四步走）

1. **先验连接**：先问“这和之前学过的哪块知识相连”（例如 EXTI 连着轮询、DMA 连着 CPU 搬运、PWM 连着定时器计数）。
2. **概念辨析**：用一句话复述核心机制，并说出**一条失效条件或易混边界**（不背定义）。
3. **API 与工程联动**：看清 CubeMX 生成了哪三处——`MX_<PERIPH>_Init()`（参数）、`HAL_<PERIPH>_MspInit()`（时钟/引脚/DMA/NVIC）、以及 `stm32f1xx_it.c` → 回调链。用户代码只放 `/* USER CODE BEGIN/END */` 保护区。
4. **最小对照与变式**：先跑通基线现象，再**只改一个条件**预测差异（如改上拉/下拉、触发沿、PSC/ARR、阻塞改 IT/DMA），记录“预期 → 实测 → 差异原因”。

---

## 一、模块与渐进实验总表

| 阶段 | 模块 | 核心概念辨析 | 重点 HAL API 家族 | 最小可复核证据与变式 |
|---|---|---|---|---|
| 0 | 环境与 C 语言前置 | 指针、结构体、`typedef`、宏操作与位掩码 | `printf` 重定向（区分缓冲与发送） | 能独立编译并看到确定输出；解释指针解引用与结构体成员访问 |
| 1 | GPIO 与总线 | AHB / APB1 / APB2 时钟域；寄存器 vs SPL vs HAL；浮空 / 上拉 / 下拉 / 推挽 / 开漏 | `HAL_GPIO_Init`、`ReadPin`、`WritePin`、`TogglePin` | 测/观察 LED 翻转与按键输入；变式：改变输出默认电平与上下拉，说明按键有效电平如何反转 |
| 2 | 中断与事件 (EXTI / NVIC) | 中断源 vs 事件；抢占优先级 vs 响应优先级与分组；EXTI 挂起标志与边沿触发 | `HAL_NVIC_SetPriorityGrouping`、`SetPriority`、`EnableIRQ`、`HAL_GPIO_EXTI_Callback` | 触发单次/多次中断并核对计数；变式：将下降沿改上升沿或上拉改下拉，解释为何不触发或反相触发 |
| 3 | 定时器与计数 | 基本 / 通用 / 高级定时器分类；时基单元（PSC / ARR / CNT）；向上 / 向下 / 中央对齐；内部时钟 vs 外部脉冲 (ETR) | `HAL_TIM_Base_Init` / `MspInit`、`HAL_TIM_Base_Start_IT`、`HAL_TIM_ConfigClockSource` | 对照公式 `T = (PSC+1)(ARR+1) / f_TIM` 与实测周期；变式：同时跑两路不同周期定时器，或从内部时钟切 ETR 计数 |
| 4 | PWM 输出 | 占空比 `CCR / (ARR+1)`；PWM Mode 1 vs 2；输出极性 High vs Low；频率与亮度变化 | `HAL_TIM_PWM_Init`、`HAL_TIM_PWM_Start`、`__HAL_TIM_SET_COMPARE` | 不同 CCR 下核对占空比或波形（亮度仅作辅助）；变式：用按键步进调 CCR，明确上下界饱和处理 |
| 5 | 串口 (UART) 收发 | 异步 vs 同步；帧结构（起始/8 数据/校验/停止）；波特率；TX/RX 方向与交叉；阻塞 vs 非阻塞 IT vs DMA | `HAL_UART_Init` / `MspInit`、`Transmit` / `Receive`、`_IT`、`IRQHandler`、`TxCpltCallback` / `RxCpltCallback` | 分别用轮询、IT、DMA 发同一批固定字节（如大数组），比对 CPU 占用、完成时机与完整字节；接收端区分定长中断与不定长接收 |
| 6 | DMA 搬运 | 外设↔内存 / 内存↔内存；普通 vs 循环模式；带宽与中断开销；缓冲生命周期 | `HAL_DMA_Init`、`HAL_DMA_IRQHandler`、`HAL_UART_Transmit_DMA`、`Receive_DMA`、`HAL_UARTEx_ReceiveToIdle_DMA` | 确认目标缓冲内容与完成事件一致，不只看启动调用；变式：说明发送源缓冲在传输完成前被改写会产生什么竞态 |
| 7 | ADC 采集 | 采样 / 量化 / 编码；量程、分辨率、精度、转换时间；规则通道组 vs 注入通道组；单次 / 连续 / 扫描模式 | `HAL_ADC_Init` / `MspInit`、`ConfigChannel`、`Start` / `_IT` / `_DMA`、`PollForConversion`、`GetValue`、`HAL_ADCEx_Calibration_Start` | 输入已知参考电压（GND / 3.3V / 分压点），对照原始码 `0..4095` 与换算电压；变式：做多段阈值指示，确认所有区间连续无漏洞 |
| 8 | 显示屏与取模 | 总线驱动（软件/硬件 SPI 或并口）；初始化与刷新；显存/字节布局；字模与图片数组 | 屏幕清屏、画点/线/圆、字符与图像绘制接口（以实际驱动为准） | 先清屏与基本几何图形，再显示自定义字符与 1:1 图像；核对单色字模与 RGB565 图模字节数（如 `16×16` 单色 = `32 B`，`100×100` RGB565 = `20000 B`） |

> 涉及串口/CAN/485 异常、乱码、ORE 或跨端字节比对时，转[串口与 CAN 调试](serial-can.md)。涉及 DMA 缓冲竞态与 HardFault 时，转[固件工程与板端验证](mcu.md)。

---

## 二、常见教材/课程坑与自检题

学习旧版 F103 实验指导书或开源例程时，重点核对这五件事：

1. **引脚文字与数据手册冲突**：不要照搬文档里的引脚名。例如在 STM32F103（RM0008）中，**`TIM1_CH1` 默认在 `PA8`**，而 `PA0` 对应 `TIM2_CH1_ETR` / `TIM5_CH1` / `WKUP`（部分资料会把 `TIM1_CH1` 误写成 `PA0`）。每次都在 CubeMX 与芯片数据手册引脚定义表中核对。
2. **APB1 时钟与定时器倍频混用**：经典 F103 外部 `8 MHz` 晶振 `×9` 到 `72 MHz`、`APB1 = /2 = 36 MHz` 时，**APB1 上的定时器时钟会自动 ×2 变成 `72 MHz`**（如 TIM2/3/4），而 USART2/3 与 bxCAN **不倍频**，仍是 `36 MHz`。因此 `PSC = 72-1`、`ARR = 500-1` 在该配置下才是 `500 us` 周期。
3. **阈值逻辑留死区**：做电压/ADC 分段控制时（如 `<1V`、`1V–2V`、`>3V`），容易漏掉 **`2V–3V`** 区间导致状态保持错乱或边界抖动。写完分支先列全覆盖真值表，并考虑迟滞（滞回）防闪烁。
4. **把 CubeMX `USER CODE` 外手改丢掉**：重生成工程时勾选“保留用户代码”只保护 `/* USER CODE BEGIN/END */` 内的代码；改过时钟、中断或外设初始化逻辑的工程先留可对比基线。
5. **只看工具名和旧截图**：指导书常固定写旧版 Keil/CubeMX 小版本号或特定串口助手名；实际使用以本机安装版本、目标芯片包（DFP）和通用串口终端为准，不需要下载不明来源或破解工具。

---

## 三、如何用于答辩 / 讲解 / 实验复盘

每个实验讲透五件事即可（不强求固定格式）：
1. **目标与现象**：做了什么输入、观察到什么输出（附关键数值或波形，不空口说“正常”）。
2. **配置与初始化链**：`MX_*_Init` 设了哪些关键参数、`MspInit` 打开了哪些时钟/引脚/NVIC/DMA。
3. **运行流程**：区分主循环、ISR 与回调谁做了什么，标清阻塞点。
4. **对比结论**：例如阻塞 vs IT vs DMA 在同一数据量下的差异与适用条件。
5. **问题与未测项**：如实记录踩过的坑、定位依据与本次尚未实机验证的部分。

依据为 ST [RM0008 参考手册](https://www.st.com/resource/en/reference_manual/rm0008-stm32f101xx-stm32f102xx-stm32f103xx-advanced-arm-based-32-bit-mcus-stmicroelectronics.pdf) 与 [STM32F103xC/xD/xE 数据手册](https://www.st.com/resource/en/datasheet/stm32f103rc.pdf)。课程实验框架已脱敏去重，不含任何学校专属模板、原始图片数组或第三方二进制工具。
