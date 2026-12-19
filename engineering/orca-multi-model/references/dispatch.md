# 让多模型按依赖执行，并保留 Token 账本

## 选对入口

- Orca 项目实现、可写工作树或实机验收沿用 team.py，授权范围和验收角色不变。
- 跨 CLI 文本提案、质疑、同题审查与汇总才用 [dispatch.py](../scripts/dispatch.py)。不接受任意 shell 命令，不修改项目，不替用户批准设计或发布。未授权时只预览或跑脱机回放。
- 在技能目录运行，依赖 Python 3.10+。每次 --out 必须是新目录。示例完全虚构，价格、模型和回复均为测试数据。

```powershell
python -X utf8 scripts/dispatch.py assets/dispatch-demo.json
python -X utf8 scripts/dispatch.py assets/dispatch-demo.json --replay --out demo-01
python -X utf8 scripts/dispatch.py assets/dispatch-demo.json --doctor
```

第一条检查依赖图，输出摘要，不启动 CLI。第二条按 [样例](../assets/dispatch-demo.json) 同时运行两个独立提案，二者完成后才汇总。第三条只核对选定 CLI 的帮助和必要参数，缺任何一个返回非零。CLI 可选。未配置 omp 时可以另建只有 Codex 和 Claude 的计划，不能把原有角色悄悄换掉。

## 建立计划与授权

1. 明确目标、非目标、单一事实问题、预期证据和独立性。每个任务写 id、backend（codex、claude、omp）、model、prompt、timeout（秒）、cap_usd。parallel 限 1–8。budget_usd 为本轮美元额度。确认模型目录、角色、预算、代理地址、输入内容和可以接收上游材料的服务。敏感信息留在本地。
2. needs 只等待依赖。share 必须是 needs 的子集，才将指定答案转发给下游。两个独立提案的 share 均为空。不得把实现者自评交给独立验收者。例子里的 review 是综合判断，不能代替独立审查。
3. 使用真实计划前去掉 replay 和 delay，填可用的精确模型 ID。Claude 单独走 Claude CLI，不给 omp 配置任何 Claude 选择器。Codex 必填当前经核实单价 usd_per_million。四个正数按未缓存输入、输出、缓存读取、缓存写入排序，未使用的类别填同输入单价并注明假设。特殊工具费或多档价格无法用一组值精确表示。
4. 用可信的原生可执行文件，必要时设置 ROUTE_CODEX_BIN、ROUTE_CLAUDE_BIN、ROUTE_OMP_BIN。Windows 支持识别本机两个常见的 cmd 包装入口并定位原生 exe。先跑 --doctor 与预览，展示任务、依赖、分享边界和费用。只有用户明确授权本轮外发、模型及预算，才可用 `python -X utf8 scripts/dispatch.py plan.json --live <已核对的计划SHA256> --out run-01`。摘要只能防止计划在核对后被改写。
5. 进程使用临时工作目录，Claude 与 omp 关闭工具，Codex 用 read-only 沙箱。客户端仍会使用各自的登录、网络与本机设置，临时目录不等同于系统级隔离。涉及敏感资料或不受信任的客户端时不要运行。计划不会自动安装客户端、登录、修改全局配置或切换账号。

## 观察与恢复

- 控制台及 events.jsonl 逐事件追加，status.json 为当前全局累计，id.txt 是成功输出。requested_models 来自计划，observed_models 来自回执，缺失时为 null，不能推定已核实。模型不匹配阻止后续派工。
- Token 顺序见 token_order。Codex 用 turn.completed 扣除输入内已包含的缓存，Claude 只记 result，omp 只记每个 assistant 的 message_end，不重复累加 agent_end。usage 事件内是该任务累计量，勿跨行再求和。只有回执到达后才刷新，部分 CLI 到回合结束才给用量。
- reported 表示服务方回执，estimate 表示按用户维护的费率估算，unknown 不当作免费。known_usd 只汇总已知部分，incomplete 或 pending_usage 表示尚不能结算。回放数字绝非真实账单。
- 派发前按任务上限预留费用。Claude 和 omp 同时传各自上限。Codex 依赖回执后停止，不能保证在一次请求内硬性截断。超额或真实调用用量不明时阻止待派任务，已在运行的请求可能继续扣费。
- 在输出目录新建 STOP 或 STOP-任务ID 取消全部或指定任务。超时、取消或失败阻断依赖，避免自动重发。终止本地进程不保证服务端取消。保留日志，核对费用再按新一轮授权重跑。退出码 0 仅表示任务回收完毕，复核每个事实和证据后才作产品判断。

## 接口依据

2026-12-19 核对本机 CLI 帮助、[Codex 非交互事件](https://developers.openai.com/codex/noninteractive/)、[Claude CLI 参数](https://code.claude.com/docs/en/cli-reference) 与 [omp 源码](https://github.com/can1357/oh-my-pi/tree/main/packages/coding-agent/src/modes)（本次查阅 npm 19.8.2 的 print-mode.ts 及 launch 参数）。版本升级后先重新预检并脱机回放。
