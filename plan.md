下面是一份**完整的问题记录 + 根因分析 + 客户端验证方法 + 给服务端开发的改进建议**。重点放在把你现有的“可用的 HTTP/SSE 搜索服务”变为“Claude Code 可连接的 **MCP 服务器**”，并解释为什么当前会“Failed to connect”。

---

# 一、问题记录（复现与现象）

**现状与测试：**

* 你的远程服务（假设名为 *tavily-mcp*）在以下端点工作正常：

  * `GET /health`、`POST /search/json`、`POST /search` (SSE)，`GET /metrics`
  * 你用 `curl` 验证了 `POST /search`（SSE）可持续输出事件（`event: search`、`event: done`），且认证头 `Authorization: Bearer sk-12345` 生效。
* 客户端（Claude Code CLI）操作：

  * `claude mcp add tavily-mcp-sse --transport sse http://.../search` 添加成功，但 `claude mcp list` 显示 **✗ Failed to connect**。
  * 切换 HTTP 端点 `claude mcp add tavily-mcp-http --transport http http://.../search/json` 也仍是 **✗ Failed to connect**。
* 对比：你接入的其它 MCP 服务器（如 `crawl4ai-server`）是 **✓ Connected**。

**关键差异：**

* 你的服务当前输出的是“**领域自定义 SSE 事件**”（`event: search`），以及面向业务的 REST/JSON。
* **MCP 客户端（Claude Code）期望的是“**MCP 规范的 JSON-RPC 会话**”**，不认业务自定义事件流和业务 REST 端点。于是握手失败 => “Failed to connect”。

> MCP 的 HTTP/Streamable HTTP/SSE 传输层都要求在传输上承载 **JSON-RPC 2.0** 的 MCP 消息（如 `initialize`、`tools/list`、`tools/call` 等），而不是任意业务 JSON 或自定义 SSE 事件名。参见官方传输规范与初始化流程。([modelcontextprotocol.io][1], [MCPcat][2])

---

# 二、根因分析

1. **协议不匹配（根因）：**

   * 你的 `POST /search`（SSE）返回 `event: search / event: done`，并未发送 **MCP JSON-RPC** 消息；
   * 你的 `POST /search/json` 仅接受业务 JSON 体（如 `"query"`, `"max_results"`），并非 **MCP JSON-RPC** 的 `initialize`、`tools/list`、`tools/call` 等方法调用。
   * Claude Code 在 `mcp add` 后会用 MCP 规范发起**握手与健康检查**（例如 `initialize`），而你的端点没有实现这些方法，自然“Failed to connect”。
   * 另外，MCP **新推荐的传输是 *Streamable HTTP***，兼容但**取代**了早期的 **HTTP+SSE**；若坚持 SSE，也必须按旧规范在 **同一个 MCP 端点**上以 **JSON-RPC over SSE** 的方式输出（而不是业务事件）。([modelcontextprotocol.io][3])

2. **端点形态不符合 MCP 客户端预期：**

   * 常见的远程 MCP 服务器会暴露一个**单一 MCP 端点**（例如 `/mcp` 用于 HTTP/Streamable HTTP；或 `/sse` 用于老式 SSE），由客户端完成 **工具发现** 与 **工具调用**。比如 Upstash 的 Context7 示例就给出了对 Claude Code 的正确添加命令：

     * `claude mcp add --transport http context7 https://.../mcp`
     * （或）`--transport sse ... https://.../sse`
       这说明 \*\*一个“统一的 MCP 端点”\*\*是 Claude 侧的通行做法。([GitHub][4])

3. **健康检查/超时等兼容性注意点：**

   * 一些客户端对 SSE/Streamable HTTP 有连接保持、超时等设定与 bug，若服务端未按规范回应或缺乏心跳，易被判离线（社区有相关反馈）。([GitHub][5], [code.visualstudio.com][6])

> 结论：**不是网络问题**。是\*\*服务“会 SSE/HTTP”，但“不会 MCP”\*\*的问题。需要在你的服务前面或内部实现 **MCP 适配层**。

---

# 三、面向客户端的验证方法（修复后如何自测）

修复目标：让你的服务暴露一个**真正的 MCP 端点**（建议 `https://<domain>/mcp`），支持 **Streamable HTTP**（推荐）或 **SSE（旧）**。

## A. 使用 Streamable HTTP（推荐）

1. **Claude Code 添加：**

```bash
claude mcp remove tavily-mcp-http 2>/dev/null || true
claude mcp remove tavily-mcp-sse  2>/dev/null || true

# 用统一的 MCP 端点（示例：/mcp），传递鉴权头
claude mcp add tavily-mcp \
  --transport http \
  --header "Authorization: Bearer sk-12345" \
  https://mini.ewuzhe.dpdns.org:8443/mcp
```

> 用法参考同类产品示例（Context7）。Claude Code 支持远程 HTTP/Streamable HTTP MCP 服务器的这种写法。([GitHub][4])

2. **连通性检查：**

```bash
claude mcp list   # 应显示 tavily-mcp 为 ✓ Connected
```

3. **工具枚举与调用（举例）：**

```bash
# 列出该 MCP 端点暴露的工具（服务端需在 tools/list 返回 e.g. "search" 工具）
claude mcp tools tavily-mcp

# 调用 search 工具（工具 schema 由服务端定义；此处仅为示例）
claude mcp call tavily-mcp search --json '{
  "query": "实时新闻",
  "max_results": 3,
  "include_answer": true
}'
```

4. **如果客户端仍报超时/断连：**

   * 检查服务端是否实现 **MCP 心跳/保持活跃**与**分块/流式响应**；
   * 根据社区反馈，必要时在 Claude 设置或环境里调高 MCP 超时（如 `MCP_TIMEOUT`），以规避长流断连问题。([GitHub][5])

## B. 使用旧式 SSE（如你坚持）

1. 服务端在**同一 MCP 端点**实现：

   * `GET /sse-or-mcp`：返回 **`Content-Type: text/event-stream`**，推送 **事件中的 JSON 为 JSON-RPC 消息**；
   * `POST /sse-or-mcp`：接收 **JSON-RPC** 请求（不是业务 JSON）。
   * 客户端可：

     ```bash
     claude mcp add tavily-mcp-sse \
       --transport sse \
       --header "Authorization: Bearer sk-12345" \
       https://mini.ewuzhe.dpdns.org:8443/sse-or-mcp
     ```
   * 注意：旧式 SSE 模式是 **向后兼容**路径；实现细节需符合规范（包括 GET 握手/405 行为、事件负载为 JSON-RPC 等）。([modelcontextprotocol.io][1])

---

# 四、给服务端开发的改进建议（落地清单）

> 目标：保留你现有搜索能力，但通过一个**MCP 适配层**把它包装为“规范的 MCP 服务器”。

## 1. 选择传输：优先 **Streamable HTTP**

* **为何**：官方推荐、对远程更稳定，并对 SSE 保持后向兼容。([modelcontextprotocol.io][3])
* **落地**：在服务器新建统一端点 `/mcp`：

  * **POST /mcp**：处理 **JSON-RPC**（`initialize`、`tools/list`、`tools/call`、`resources/*` 等）；
  * **GET /mcp**（可选）：若要支持服务器推送，按规范返回 SSE，并在事件中承载 **JSON-RPC** 消息（非业务事件名）。([modelcontextprotocol.io][1])

## 2. 实现最小可用的 MCP 方法集

* **必须**：

  * `initialize`：返回服务器信息与协商参数；
  * `tools/list`：至少暴露一个 `search` 工具（下述 schema）；
  * `tools/call`：把 `search` 的调用映射到你现有的 `POST /search/json` 或内部函数，然后把结果包装成 MCP 的 `toolResult`。
* **可选**：如有文档/资源，补 `prompts/list`、`resources/list` 等。
* 这些行为与接口在官方规范/快速上手中都有清楚定义。([modelcontextprotocol.io][7], [MCPcat][2])

## 3. `search` 工具建议的 schema（与现有参数对齐）

* 输入（示例）：

  ```json
  {
    "type": "object",
    "properties": {
      "query": { "type": "string" },
      "max_results": { "type": "integer", "minimum": 1, "maximum": 50 },
      "include_answer": { "type": "boolean" },
      "search_depth": { "type": "string", "enum": ["basic","advanced"] },
      "include_raw_content": { "type": "boolean" },
      "include_images": { "type": "boolean" }
    },
    "required": ["query"]
  }
  ```
* 输出：把你现有 `/search/json` 的响应结构映射为 `toolResult.content[0].type="json" ...` 的 JSON 块。

## 4. 身份认证与头处理

* 沿用 `Authorization: Bearer <token>`；MCP 客户端支持在 `claude mcp add` 里配置 Header。
* 对 **GET（SSE/Streamable）** 和 **POST** 都要统一校验。
* 参考社区与文档做法（例如 Context7 的头部示例），确保头名/值在反代层（如 Nginx）不会被剥离。([GitHub][4])

## 5. 参考实现与脚手架（节省研发时间）

* **TypeScript**：`@modelcontextprotocol/sdk` 提供 `StreamableHTTPServerTransport`，快速把工具暴露为 MCP；很多示例工程可复用。([LobeHub][8])
* **Python**：FastMCP 等库也支持快速起服，默认走 stdio，改成 Streamable HTTP 也有示例与教程。([gofastmcp.com][9], [YouTube][10])
* **实战教程**：Koyeb/Medium 等对“Streamable HTTP MCP 服务器”有端到端示例，可照抄起步，再把你的 `/search/json` 封装进去。([Koyeb][11], [Medium][12])

## 6. 反向代理与长连接细节

* 若通过 Nginx/Cloudflare 暴露：

  * 允许 **HTTP/1.1**、**`Connection: keep-alive`**、**`Upgrade`** 以及 **`text/event-stream`** 的**不缓存、不断开**；
  * 禁用代理超时/缓冲对 SSE/流式的破坏；
  * 如遇客户端被动断开，参考社区关于 **SSE/Streamable HTTP 超时**问题的讨论与配置（以及客户端超时参数）。([GitHub][5])

## 7. 兼容性策略

* 若需要兼容老式 SSE 客户端：同时暴露 `/sse`（旧式）与 `/mcp`（Streamable）。
* **注意**：旧式 SSE 端点也必须承载 **JSON-RPC** 消息，而不是 `event: search` 这类业务事件名。([modelcontextprotocol.io][1])

---

# 五、开发完成后的“黑盒”验证脚本（curl 级别）

> 目的：不用 Claude 也能确认“服务已说 MCP”。

1. **初始化（HTTP/Streamable HTTP）**

```bash
curl -sS -X POST "https://mini.ewuzhe.dpdns.org:8443/mcp" \
  -H "Authorization: Bearer sk-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc":"2.0",
    "id":"1",
    "method":"initialize",
    "params":{"clientInfo":{"name":"curl-probe","version":"0.1"}}
  }' | jq .
```

* 预期：返回 `jsonrpc: "2.0"`、`id: "1"`、`result: { serverInfo: {...} }`。

2. **列工具**

```bash
curl -sS -X POST "https://mini.ewuzhe.dpdns.org:8443/mcp" \
  -H "Authorization: Bearer sk-12345" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":"2","method":"tools/list","params":{}}' | jq .
```

* 预期：`result.tools` 中包含 `search`。

3. **调用工具**

```bash
curl -sS -X POST "https://mini.ewuzhe.dpdns.org:8443/mcp" \
  -H "Authorization: Bearer sk-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc":"2.0",
    "id":"3",
    "method":"tools/call",
    "params":{
      "name":"search",
      "arguments":{"query":"实时新闻","max_results":3,"include_answer":true}
    }
  }' | jq .
```

* 预期：返回 `result.content[0].type == "json"`，内部是你的搜索结果。

> 若选择旧式 SSE，也请按规范在 **GET /sse-or-mcp** 返回 **JSON-RPC** 事件（不是业务事件名），同时 **POST /sse-or-mcp** 接收 JSON-RPC。([modelcontextprotocol.io][1])

---

# 六、给开发人员的实施路线图（从现在到可连通）

1. **新增一个 `mcp` 服务模块**（TS 或 Python，任选上面的脚手架） → 暴露 `/mcp`。
2. **在 `tools/list` 注册 `search` 工具**，把工具 schema 与现有 `/search/json` 参数对齐。
3. **在 `tools/call` 中调用你现有的业务逻辑**（直连内部函数或转发到 `/search/json`），再把响应包成 MCP `toolResult`。
4. **实现 `initialize`** 并返回 `serverInfo`、版本等。
5. **鉴权统一**：对 `/mcp` 的 GET/POST 全面校验 `Authorization: Bearer`。
6. **（可选）SSE 推送**：若需要服务端向客户端主动通知，按 **Streamable HTTP** 规范在 GET 上提供 SSE，并在事件体中发送 **JSON-RPC**。([modelcontextprotocol.io][3])
7. **端到端验证**：先用上面的 curl（JSON-RPC）测通过，再 `claude mcp add ...`，最后 `claude mcp call ...`。

---

## TL;DR

* **失败原因**：你的端点是业务 REST/SSE，而 **不是 MCP JSON-RPC 服务器**。Claude Code 需要与 **MCP 端点**握手（`initialize`/`tools/*`），故判定“Failed to connect”。
* **正确做法**：**加一层 MCP 适配层**，暴露统一 MCP 端点（推荐 **Streamable HTTP 的 `/mcp`**）。把现有 `/search/json` 封装为 MCP 的 `search` 工具。
* **参考与规范**：MCP 传输与示例、Claude Code 对远程 MCP 的用法、社区最佳实践与已知超时问题。([modelcontextprotocol.io][3], [GitHub][4])

如你需要，我也可以把“最小可用”的 **MCP 适配层代码骨架**（TS/Python 二选一）直接给你，嵌入你现有服务里。

[1]: https://modelcontextprotocol.io/specification/2025-03-26/basic/transports?utm_source=chatgpt.com "Transports - Model Context Protocol"
[2]: https://mcpcat.io/guides/understanding-json-rpc-protocol-mcp/?utm_source=chatgpt.com "JSON-RPC Protocol in MCP - Complete Guide - MCPcat"
[3]: https://modelcontextprotocol.io/docs/concepts/transports "Transports - Model Context Protocol"
[4]: https://github.com/upstash/context7?utm_source=chatgpt.com "Context7 MCP Server -- Up-to-date code documentation for ... - GitHub"
[5]: https://github.com/anthropics/claude-code/issues/3033?utm_source=chatgpt.com "MCP Server Timeout Configuration Ignored in SSE Connections"
[6]: https://code.visualstudio.com/docs/copilot/customization/mcp-servers?utm_source=chatgpt.com "Use MCP servers in VS Code"
[7]: https://modelcontextprotocol.io/quickstart/server?utm_source=chatgpt.com "Build an MCP Server - Model Context Protocol"
[8]: https://lobehub.com/mcp/riccardo-larosa-docebo-mcp-server?utm_source=chatgpt.com "MCP Streamable HTTP Server Example - LobeHub"
[9]: https://gofastmcp.com/deployment/running-server?utm_source=chatgpt.com "Running Your Server - FastMCP"
[10]: https://www.youtube.com/watch?v=j63xRV52IMk&utm_source=chatgpt.com "Build your first Streamable HTTP FastMCP server, run with Claude ..."
[11]: https://www.koyeb.com/tutorials/deploy-remote-mcp-servers-to-koyeb-using-streamable-http-transport?utm_source=chatgpt.com "Deploy Remote MCP Servers to Koyeb using Streamable HTTP ..."
[12]: https://medium.com/the-ai-language/streamable-http-mcp-server-full-code-implementation-54e9dbaec0c9?utm_source=chatgpt.com "Streamable HTTP MCP Server — Full Code Implementation - Medium"
