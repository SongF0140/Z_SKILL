# 两项技能融合验收 · 2026-12-19

## 设计依据

依据仓库 AGENTS.md、用户指定的多模型编排 SOP、[MCU 上游固定版本](https://github.com/Soul454/mcu-firmware-skill/tree/ee2cd63ccd84652c2e0abb523a06b93b574cba1e/skill/mcu-firmware) 和两个技能既有约定。按顺序扩展已有入口。未增加同名技能、改全局协议、安装上游依赖或推送。

## 验证记录

- 编排用 `python -X utf8 -m unittest discover -s tests -p "test_orca*.py"` 验证。17 项通过，覆盖角色隔离及 SOP 路由等。此机命令搜索未找到 omp，未测实际模型调用、授权与计费。
- 嵌入式用 `python -X utf8 -m unittest discover -s tests -p "test_embedded*.py"` 验证。源库 9 项，开发工作树 10 项，均通过。层间检查覆盖有效接口、越层、HAL、BSP 实现、缺目录及无源码。仅静态测试，未交叉编译、烧录、上板或验证 HIL。
- 全套 `python -X utf8 -m unittest discover -s tests -v` 在源库通过 77 项，开发工作树通过 81 项。两边 CI 指定的 Ruff 范围通过。扩展至全库的 Ruff 分别报告 56、76 条，位于本轮未修改的文档工具、脚手架、日志及设计脚本。
- 原仓库 `python -X utf8 install.py --check` 退出 0。五个客户端的 85 个受管链接正常，未测试每个客户端交互。

## 决策说明

只同步本轮两处增量、参考资料、检查程序、测试和演进记录，保留各工作树已有改动。主控以影响分级，选用 omp 时才加载专用通道约定。七层检查只适用于自愿采用该布局的项目，避免误判现有工程。
