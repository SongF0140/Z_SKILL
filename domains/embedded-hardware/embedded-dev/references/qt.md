<!-- review: 2026-12-18 -->
# Qt 6 上位机联调

## qt-io · 确定版本，再接数据

1. 从项目的 CMake 缓存核对 `Qt6_DIR`、编译器与位数。检查目标链接到实际用到的模块，例如 `Qt6::SerialPort`、`Qt6::SerialBus` 和 `Qt6::Sql`。先让最小程序完成构建和一次事件循环。区分配置成功、moc/uic/rcc 生成、链接成功、运行时插件加载和独立部署。构建目录换 Kit 时另建，避免旧缓存。
2. 对照实际 Kit 下的 `qmake6 -query QT_VERSION` 和 `qmake6 -query QT_INSTALL_DOCS`。多套 Qt 共存时不要依赖 PATH 中第一个 qmake。用 `python -X utf8 scripts/lookup.py qt-io --qt-docs "<返回的目录>"` 找本地 HTML，核对标题中的版本。也可用 Qt Assistant 打开相应模块的 QCH。
3. 在线查询用 [Qt 官方 MCP 配置说明](https://github.com/TheQtCompanyRnD/agent-skills/blob/main/docs/mcp/setup-manual.md) 中的 Streamable HTTP 地址 `https://qt-docs-mcp.qt.io/mcp`。只查询公开符号。先用 `qt_documentation_search` 指定 query、version，再用 `qt_documentation_read` 指定返回的 file、同一 version 和可选 symbol。若缺版，回到对应 Kit 的本地文档、头文件和编译结果。不要把默认版本的接口直接套到旧版项目。
4. 开串口前先做[分片与异常回放](transport.md)。把输入保留为 `QByteArray`，读到多少追加多少，按协议逐帧取出。只有文本字段才按约定解码。对照含零字节、非 ASCII 和分片输入的十六进制结果。串口错误要保留错误码和连接状态。
5. 日志分别记录 connect 成功、信号发出、槽进入和结果入队。核实 QObject 的父子关系、线程归属与事件循环。worker 移动前不能有父对象，串口与定时器在所属线程创建并使用。GUI 不做阻塞等待。若停止按钮失效，先查长循环是否占住接收槽所在的线程。验证拔线、取消、重新连接和退出，确认不会重复绑定或遗留工作线程。

## qt-ui · 从有效帧到可见结果

- 用固定序列替代设备输入，包含零、量程边缘、越界和无效样本。每个样本携带序号、原始值、单位和时间。解析失败保留错误状态，不能显示成有效零值。
- 业务数据与重绘解耦。GUI 线程更新状态后调用 `update()`，在 `paintEvent` 绘制。比较最后接收和最后绘制的序号。仅拖动窗口才刷新时检查主动重绘路径。仪表用最小值、中点和最大值核对映射，单独处理量程为零。合并重绘允许跳过中间画面，原始采集计数独立。
- 用窗口缩放和资源脱离源码目录运行检查布局和 RCC。鼠标坐标统一参考系。按键先看焦点与事件传播，未处理事件交回基类。按钮测试要观察槽的结果。定时器模拟数据时固定输入以便复现。
- Qt 6.5 中 SQLite 连接由使用它的线程创建，使用独立连接名和明确的数据库路径。检查驱动、open、绑定、写入和 commit 的结果。关闭后重开查询条数、序号与数值。模拟重复帧或写入失败，检查回滚和报错。退出前处理待写队列并释放查询和连接。

**建议验收记录**。运行环境与构建标识、输入向量、预期帧数、实际成功/拒绝数、最后显示值、数据库回读、退出结果。未运行的环节逐项标出。离线回放无法证明物理串口和真实设备可用。

参考 Qt 6.5 [QSerialPort](https://doc.qt.io/qt-6.5/qserialport.html)、[QThread](https://doc.qt.io/qt-6.5/qthread.html)、[QWidget](https://doc.qt.io/qt-6.5/qwidget.html)、[SQL 线程约束](https://doc.qt.io/qt-6.5/threads-modules.html)。
