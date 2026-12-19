# 通用踩坑：前端与 BFF

只追加“现象 → 根因 → 对策”，对策必须写到可执行的改动点与验证方式。

| 现象 | 根因 | 对策 |
| --- | --- | --- |
| 上游 500 HTML 把堆栈/内网地址带给用户 | BFF 原样透传 | 捕获上游 5xx 后不读正文，统一走 `gatewayError(503/502)` 固定文案；记录 `bff_upstream_error` 与 `x-trace-id`；补 500 HTML、503、502 三档测试，断言正文不含堆栈与内网地址 |
| 上游 200 返回非 JSON 被当前端数据 | 契约异常未拦截 | BFF 对非文件导出的 2xx 校验 `content-type` 并解析 JSON，失败一律返回 502；补 `text/html`、空 body、非法 JSON 三个用例 |
| 登录按钮连点发多次请求 | 无 pending 早退 | 提交入口加 `if (pending) return;`，`try/finally` 复位；按钮期间禁用；测试连续两次点击只发一次 `fetch` |
| 申诉页预检失败无路可走 | 只有错误文案 | 错误态渲染“重新加载”（调用原 `load()`，真正发请求）与“返回首页”两个入口；预检失败保留原查询参数；测试点击重试后 `fetch` 次数 +1 |
| 错误态重试无效 | 重试未触发请求 | 用递增 `attempt` 作为 effect 依赖，或按钮直接调用请求函数；测试第二次点击后 `fetch` 次数 +1、loading 态重新出现 |
| 同域多端口并行登录互相顶掉 | Cookie 作用域不含端口，三处硬编码同名 Cookie | Cookie 名统一由 `tokenCookieName(url)` 生成 `co_token_<port>`；BFF 写入、proxy 读取、server-auth 读取共用该纯函数；补 3000/3010 跨端口隔离测试 |
| 生产构建 HTTP 下点登录无反应 | Cookie 强制 Secure，浏览器拒绝写入 | 写入默认 `Secure`；仅 `COOKIE_SECURE=false` 显式关闭，并限定隔离环境；部署检查清单标注 HTTPS 前置条件 |
| 已登录打开登录页被弹回旧角色首页 | 守卫把残留 Cookie 当不可撤销事实，没有换号出口 | 登录页先用服务端验签身份判断；同端口切号提供 `?switch=1` 强制显示表单，不无条件 302；补残留 Cookie 与 switch 两条测试 |
| 教师路由出现“治理助手”，管理路由出现“教学助手” | 页面标题和聊天分支按 `me.role` 决定，会话串号时路由身份被污染 | 路由页面显式传 `mode="teacher"` 或 `mode="admin"`，标题与聊天分支按路由决定；权限仍由服务端强制；补两端路由渲染测试 |
| 管理端助手报“服务器会话暂不可用” | 非 admin 先进入需要 admin 的 server chat，再在数据层报通用错误 | 页面先判角色，非目标角色直接 403/无权限页，不初始化 chat 数据请求；补非 admin 访问测试，断言没有数据请求 |
| 管理员能进教师壳，且返回链接指向学生端 | 把后端 `require_roles` 的管理员继承当成前端页面准入 | 维护页面权限矩阵；管理员教师业务入口迁到 `/admin`；边缘只判登录、服务端 layout 判角色，双层拦截；补 admin 访问 `/teacher` → 403 测试 |
| 认证助教被放行整个 `/teacher/**` | 能力位只判断“是不是助教”，没有限定可访问子路径 | 能力位只放行工作台/只读课程/教学助手子路径；课程详情与写接口继续按后端能力位 + 课程归属校验；补子路径准入矩阵测试 |
| 教师看到“返回学生端” | 返回链接按路由或粗角色判断，没有区分学生身份 | 仅 `role === "student" && isGraduateAssistant` 时渲染；教师不显示、管理员不进入教师壳；补三种角色渲染测试 |
| 权限过滤抽组件后失效 | 过滤在父组件算好，新抽取的卡片组件直接遍历全量数据 | 过滤放进实际渲染组件（卡片使用 `visibleItems`），不在父组件预过滤；测试断言最终 DOM 不出现无权条目，不断言中间变量 |
| 合并 main 后菜单测试误报 | 测试写死菜单精确数量，main 新增一项就失败 | 断言关键入口存在、禁止前缀不存在，不锁总数；新增入口不应导致失败 |
| BFF 能访问 `/internal/*`，绕过入口网关的 `deny all` | 转发目标由 `path.join("/")` 直接拼接，不校验首段、不归一化 `..` | `isAllowedPath` 硬校验 `path[0]` 属于白名单并拒绝 `.`/`..`，再做归一化；补 `/internal/*`、`../`、双重编码三组用例 |
| 管理壳可被伪造 Cookie 渲染 | 边缘守卫只 base64 解 JWT payload、不验签，就按 `role` 放行 | 边缘只判“有无登录 Cookie”；`/admin`、`/teacher` 在服务端 layout 读 Cookie 调 `/users/me` 验签后再决定；补伪造 role 的 layout 测试 |
| 认证助教能认证/推荐任意课程的回答 | 能力位只校验“是不是助教”，没有课程归属 | 能力位 + 资源归属双校验：写操作按 `course_id` 查成员关系；补跨课程认证/推荐 403 测试 |
| Agent BFF 把上游 500 正文带给浏览器 | 只透传 `resp.body`，没有 5xx 脱敏；无 token 也转发 | 与 backend BFF 共用 5xx 脱敏与固定文案；无 token 直接 401；补 500 正文不透传、无 token 401 两条测试 |
| 以为 BFF 能替客户端注入服务 token | BFF 请求头是显式白名单（content-type/authorization/x-trace-id） | 服务间 token 由服务自身配置持有；BFF 头白名单不加入服务 token；补头白名单测试，确认不会注入 |
| 新增的静态 GET 返回 400/422，像是参数校验错误 | 同前缀已有 `/{course_id}` 动态路由，且注册在另一个 router 更早位置 | 静态路径保证段数/字面前缀可区分（如 `/assistant-applications/inbox`），并调整 router 注册顺序让静态路由先匹配；加一条路由命中测试 |
| 固定返回的字段在 OpenAPI 里变成非必填 | Pydantic 字段写了默认值 `= []` | 契约要求必返的字段不设默认值，构造处强制传值；OpenAPI 测试断言 `required` 包含该字段 |
| 服务端 layout 每次渲染都请求 `/users/me`，页面切换放大往返 | 只做了验签，没有缓存身份查询 | `getServerMe` 外层加按 Token 的 10s TTL 缓存（容量 2048、LRU），同一 Token 用 `inflight` Promise 合并并发；TTL 与后端 `principal_cache_ttl_seconds` 对齐；补命中/过期/并发三条测试 |
| 401/超时等失败结果被缓存，坏凭证或后端抖动被放大 | 把“未登录”和“后端故障”都当成可缓存的结论 | `fetchMe` 仅在 `response.ok` 且解析出 `data` 时 `writeServerMeCache`；401/超时/异常直接返回 null，不写缓存；补“401 后下一次仍重新校验”测试 |
| 多端并行时跳错端或身份错乱 | Cookie 不按端口隔离，按前缀兜底可能取到另一端口的 Token | `pickToken` 先按 `co_token_<port>` 精确匹配；未命中时仅 `candidates.length === 1` 才兜底，多候选返回 null；补多候选/单候选两条测试 |
| 登出后仍以旧身份渲染页面外壳 | 只清了 Cookie，服务端身份缓存未失效 | 缓存抽到无框架依赖的 `server-me-cache.ts`；BFF `api/auth/logout` 读当前 Cookie 后调 `invalidateServerMe(token)` 删单条；不要 `clear()` 全量 |
| 纯缓存逻辑耦合 `next/headers`，BFF 想失效被迫引入请求上下文 | 缓存与读 Cookie/调后端写在同一模块 | `server-me-cache.ts` 只放 Map 与 `read/write/invalidate/clear`；`server-auth.ts` 只保留 `next/headers` 读取与 fetch；BFF 只 import 缓存模块 |
| 断线续接后回答文本重复出现 | 游标缺省 `after=0` 且上游某次未发 `id:`，续接从头发起重放；前端 `onDelta` 纯拼接无去重 | 服务端每条事件必须带自增 id；客户端按 id 去重（≤lastSeq 的 delta 丢弃）；续接截止时间从首连开始计时，而不是续接循环开始时；醒目标注"续接正确性依赖上游始终发 id" |
| 同一项目两个 BFF，一个白名单加固、一个被当任意代理 | 加固只做在业务 BFF，Agent BFF 直接 `path.join` 拼目标、段不编码 | 抽 `createUpstreamProxy({origin, allowedPrefixes})` 工厂两处共用；对每个前缀跑同一组路径矩阵测试（`/internal` 前缀、`..`、`%2F`、`%3F`、双重编码） |
| SSE 接口经 BFF 变成 502 | BFF 的“上游 2xx 但非 JSON 即契约异常”判定把 `text/event-stream` 当成坏响应 | 判定里先放行流式 Content-Type（`isStream`）；流式分支原样透传 `resp.body`，不要在中间 `arrayBuffer()`/`text()` |
| 流式输出到一半被掐断 | 流式路由复用了普通请求的 60s `AbortSignal` | 流式路由单独给更长的超时（如 330s，覆盖后端任务上限）；按路径或 Content-Type 特判，别全局放宽 |
| 中间层缓冲导致前端“一次性吐出全部内容” | 反向代理/网关默认缓冲响应 | 透传 `cache-control: no-store` 与 `x-accel-buffering: no`；`fetch` 要 `cache: 'no-store'` |
