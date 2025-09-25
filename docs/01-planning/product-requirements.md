好的，我来帮你写一份 FastAPI 实现 travily API 多账号轮询代理服务的 PRD。我会按照你给的要求（Round Robin + 动态剔除/冷却机制）来规划。

⸻

PRD 文档：基于 FastAPI 的 Travily API 多账号轮询代理服务

1. 背景与目标

Travily API 在单个账号或单个 API Key 下存在速率限制或并发限制。为确保高可用性与连续性，需要一个中间层代理服务：
	•	管理多个 Travily API Key。
	•	自动执行轮询调用，分散请求压力。
	•	在遇到速率限制错误时，自动冷却对应 Key，并切换到下一个可用 Key。
	•	对上层应用暴露与原 Travily API 保持兼容的接口。

最终目标：上层应用透明地使用该服务，不必关心底层 Key 的选择与容错机制。

⸻

2. 用户场景
	1.	研发场景
	•	内部服务或 Agent 需要频繁调用 Travily API。
	•	单 Key 不足以满足速率需求。
	2.	生产场景
	•	后端统一通过代理服务访问 Travily。
	•	减少单点故障和速率限制带来的风险。

⸻

3. 功能需求

3.1 API Key 管理
	•	支持配置多个 Travily API Key（例如通过配置文件或环境变量）。
	•	每个 Key 维护以下状态：
	•	可用（active）
	•	冷却中（cooldown，记录冷却结束时间）
	•	错误次数统计（consecutive_failures）

3.2 轮询策略（Round Robin）
	•	每次请求从可用 Key 列表中选择下一个 Key。
	•	采用 循环递增指针 方式实现。

3.3 动态剔除 / 冷却机制
	•	当某个 Key 调用返回速率限制错误（HTTP 429）：
	•	记录一次错误。
	•	如果达到阈值（如连续 3 次 429），将该 Key 标记为 冷却状态，不可选用。
	•	进入冷却期（例如 60 秒）。冷却结束后自动恢复可用。
	•	如果所有 Key 均不可用，返回错误信息并记录日志。

3.4 代理请求
	•	FastAPI 提供统一的 /search 端点，参数与 Travily API 保持一致。
	•	服务接收请求后：
	1.	选择合适的 Key。
	2.	调用 Travily API。
	3.	返回结果给上层调用方。

3.5 日志与监控
	•	记录每次请求的 Key 使用情况。
	•	记录错误与冷却事件。
	•	提供一个 /status 端点，返回各 Key 当前状态（可用/冷却，剩余冷却时间等）。

⸻

4. 非功能需求
	•	高可用性：即便部分 Key 失效，服务仍能继续工作。
	•	可扩展性：未来可增加更多调度策略（如加权、随机）。
	•	安全性：API Key 不在接口中暴露，使用环境变量或安全配置文件管理。
	•	性能：服务本身引入的额外延迟 < 50ms。

⸻

5. 系统设计

5.1 架构图（简化）

[ Client ] → [ FastAPI Proxy Service ] → [ Travily API Servers ]
                         |
                         +-- Key Manager (轮询 & 冷却)
                         |
                         +-- 状态监控 (/status)

5.2 模块划分
	1.	Key Manager
	•	管理 Key 列表与状态。
	•	选择下一个可用 Key（Round Robin）。
	•	处理错误并更新冷却状态。
	2.	Request Handler
	•	接收上层请求。
	•	调用 Key Manager 获取可用 Key。
	•	发起 Travily API 请求并返回结果。
	3.	Status Monitor
	•	提供 /status API。
	•	输出各 Key 状态和统计数据。

⸻

6. 接口设计

6.1 搜索接口

POST /search

	•	请求参数：与 Travily 官方 API 保持一致（如 query, max_results 等）。
	•	响应：Travily API 的原始响应。
	•	错误情况：当所有 Key 冷却时，返回

{
  "error": "All API keys are unavailable, please try later."
}

6.2 状态接口

GET /status

返回示例：

{
  "keys": [
    {
      "key_id": "key1",
      "status": "active"
    },
    {
      "key_id": "key2",
      "status": "cooldown",
      "cooldown_remaining": 42
    }
  ],
  "current_index": 1
}



⸻

7. 错误处理与恢复
	•	HTTP 429：标记失败，进入冷却机制。
	•	网络错误 / Timeout：允许快速重试 1 次，仍失败则跳过当前 Key。
	•	所有 Key 失效：返回错误并在日志中报警。

⸻

8. 开发计划
	1.	MVP 阶段
	•	实现 Round Robin 选择。
	•	支持多个 Key 配置。
	•	实现 /search 转发。
	2.	增强阶段
	•	增加冷却机制。
	•	增加 /status 监控接口。
	•	增加日志与报警机制。
	3.	扩展阶段
	•	支持加权策略。
	•	支持 Key 的动态添加/删除。

⸻

9. 成功指标 (KPI)
	•	单 Key 限制下不可用的场景，代理服务能自动切换 Key 保持 > 95% 成功率。
	•	出现速率限制错误时，服务能在 1s 内完成 Key 切换。
	•	冷却恢复后，Key 能自动恢复使用。

⸻
