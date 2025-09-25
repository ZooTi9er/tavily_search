关于 （1）用 curl 手动测试 MCP 的 SSE 接口 和 （2）在 Claude Code CLI 中添加 MCP（含 API key） 的步骤串成一套可执行、可部署的说明，包含服务器端（FastAPI）示例、容器化、curl 测试命令、以及 Claude CLI 的添加命令与配置示例。文中把最重要的操作点都给出了命令和示例代码 —— 你可以直接复制运行或按需调整。

一、要点（快速扫读）

MCP 服务可以要求客户端通过 HTTP header 传送 API Key（常见做法：Authorization: Bearer <token>）。CLI 的 claude mcp add 支持 --header 来传入这种自定义 header。
Anthropic
GitHub

SSE（Server-Sent Events）测试常用 curl -N + Accept: text/event-stream 来实时查看流。服务器应返回 Content-Type: text/event-stream 并用 data: 格式逐条发送事件。
Ably Realtime

在服务端（FastAPI）可用 StreamingResponse 或 EventSourceResponse 逐条产出 SSE 消息，并在流末发送 done 事件。示例代码在下文。
FastAPI
Medium

二、前提与环境

域名/主机：mini.ewuzhe.dpdns.org，端口 4002（开发环境）。

有效的后端搜索 API（例如 Tavily）的 API Key（如果 MCP 本身会调用后端）。

你可以选择让 MCP 本身也要求客户端（Claude CLI / curl）传入一个 MCP_API_KEY（推荐 header 为 Authorization: Bearer <mcp-token>）。

三、服务端实现（最小可运行示例：FastAPI + SSE + API key 验证）

app/main.py（示例，异步、基于环境变量配置）

# app/main.py
import os
import json
import asyncio
from typing import AsyncGenerator

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse
import httpx

APP = FastAPI()

# 从环境变量读取密钥与后端地址
MCP_API_KEY = os.getenv("MCP_API_KEY")  # 客户端（Claude/curl）连接时需提供的 token
BACKEND_API_KEY = os.getenv("BACKEND_API_KEY")  # 若需要调用后端搜索服务
BACKEND_SEARCH_URL = os.getenv("BACKEND_SEARCH_URL", "https://api.tavily.com/search")

def sse_format(obj: dict, event: str = None) -> str:
    payload = json.dumps(obj, ensure_ascii=False)
    lines = []
    if event:
        lines.append(f"event: {event}")
    lines.append(f"data: {payload}")
    lines.append("")  # 空行结束事件
    return "\n".join(lines)

async def fetch_results_from_backend(query: str, max_results: int = 5) -> AsyncGenerator[dict, None]:
    """
    示例：调用后端 API（同步收集或流式接收），这里用 httpx 发起异步请求并解析结果。
    实际后端可能支持流式响应；此处简化为一次性请求然后逐条 yield。
    """
    headers = {}
    if BACKEND_API_KEY:
        headers["Authorization"] = f"Bearer {BACKEND_API_KEY}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(BACKEND_SEARCH_URL, json={"query": query, "max_results": max_results}, headers=headers)
        resp.raise_for_status()
        items = resp.json().get("results", [])
        for item in items:
            yield {"source": item.get("url", ""), "content": item.get("snippet", "")}
            await asyncio.sleep(0)  # 让出事件循环

@APP.post("/search")
async def search(request: Request):
    # --- 简单的 API key 验证（可选）
    if MCP_API_KEY:
        auth = request.headers.get("authorization", "")
        if not auth or not auth.strip().lower().startswith("bearer ") or auth.split(" ",1)[1] != MCP_API_KEY:
            # 对于非 SSE 客户端可以直接返回 401；对于 SSE，亦可返回 JSON/短消息
            raise HTTPException(status_code=401, detail="Unauthorized: missing or invalid Authorization header")
    payload = await request.json()
    query = payload.get("query", "")
    max_results = int(payload.get("max_results", 5))

    async def event_stream():
        # 可立即发送一个心跳或首条事件（减少感知延迟）
        yield sse_format({"source":"system","content":f"received query: {query}"})
        try:
            async for result in fetch_results_from_backend(query, max_results):
                yield sse_format(result)
        except Exception as e:
            # 通过 SSE 发送 error 事件
            yield sse_format({"message": str(e)}, event="error")
        # 流结束信令
        yield sse_format({"message":"Stream finished"}, event="done")

    return StreamingResponse(event_stream(), media_type="text/event-stream")


说明：

MCP_API_KEY：如果设置了，服务会要求客户端在 Authorization: Bearer <token> header 中提供相同 token。

SSE 格式：每条 event 以 data: <json>\n\n（可带 event: name）结尾；客户端可据此解析。
FastAPI
Medium

四、容器化与环境变量（Dockerfile / docker-compose）

Dockerfile

FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ./app /app
CMD ["uvicorn", "app.main:APP", "--host", "0.0.0.0", "--port", "4002", "--loop", "asyncio"]


docker-compose.yml

version: "3.8"
services:
  mcp:
    build: .
    ports:
      - "4002:4002"
    environment:
      - MCP_API_KEY=${MCP_API_KEY}         # 客户端访问此 MCP 时需携带的 token
      - BACKEND_API_KEY=${BACKEND_API_KEY}
      - BACKEND_SEARCH_URL=${BACKEND_SEARCH_URL}


运行（例）：

export MCP_API_KEY="my-mcp-token-123"
export BACKEND_API_KEY="tavily-xxxxx"
export BACKEND_SEARCH_URL="https://api.tavily.com/search"

docker-compose up --build -d

五、用 curl 手动测试（SSE 流，带/不带 API key）

建议：在测试 SSE 时使用 -N（禁用输出缓冲）并设置 Accept: text/event-stream。 
Ably Realtime

不带 Authorization（预期：401 或 SSE error）

curl -v -N \
  -H "Accept: text/event-stream" \
  -H "Content-Type: application/json" \
  -d '{"query":"测试内容","max_results":2}' \
  http://mini.ewuzhe.dpdns.org:4002/search


如果服务启用了 MCP_API_KEY 验证，应返回 HTTP 401（或服务通过 SSE 发出 event: error）。

带 Authorization（正常流式输出）

export MCP_API_KEY="my-mcp-token-123"   # 与服务端一致
curl -N \
  -H "Accept: text/event-stream" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MCP_API_KEY}" \
  -d '{"query":"最新的AI技术进展","max_results":3}' \
  http://mini.ewuzhe.dpdns.org:4002/search


期望输出示例（SSE 格式）：

data: {"source":"system","content":"received query: 最新的AI技术进展"}

data: {"source":"https://example.com/article1","content":"第一条结果片段..."}

data: {"source":"https://example.com/article2","content":"第二条结果片段..."}

event: done
data: {"message":"Stream finished"}


如果你在 curl 中看不到实时输出，请确保使用 -N 并且服务在短时间内产出事件（服务端要尽量先发送首条事件以降低感知延迟）。
Ably Realtime

六、在 Claude Code CLI 中添加并使用此 MCP（含 API key）

1) 直接通过 claude mcp add 添加（推荐）

# 示例：向 Claude Code CLI 注册名为 custom-search 的 MCP（并把 Authorization header 绑定到该 MCP）
claude mcp add custom-search --transport http http://mini.ewuzhe.dpdns.org:4002/ --header "Authorization: Bearer my-mcp-token-123"


说明与要点：

--header "Authorization: Bearer ..."：将使 Claude Code 在调用该 MCP 时携带此 header（因此后端能做基于 header 的鉴权）。Anthropic 的 MCP 文档示例支持通过 --header 添加 header。
Anthropic

社区/GitHub issue 已指出并确认 --header "Authorization: Bearer <token>" 是正确用法（文档中曾出现混淆，issue 给出修正示例）。
GitHub

2) 如果你更喜欢编辑配置文件（可选）

许多用户会把 MCP 放在配置文件里（路径因版本/平台不同，常见有 ~/.claude.json 或 ~/.config/claude-code/mcp_servers.json，请以本地安装的 Claude Code 文档/路径为准）。配置示例（可能需要根据你版本的字段名微调）：

{
  "mcpServers": {
    "custom-search": {
      "transport": "http",
      "url": "http://mini.ewuzhe.dpdns.org:4002/",
      "headers": {
        "Authorization": "Bearer my-mcp-token-123"
      }
    }
  }
}


（保存/重启 Claude Code 后生效；若不确定路径，可先用 claude mcp add 命令再查看生成的配置文件位置）。
Scott Spence
Reddit

3) 列出 / 验证已注册的 MCP

claude mcp list


（会显示你已注册的 MCP，确认 custom-search 在列表示例中，可开始交互调用。）
Anthropic

4) 在交互式会话中调用该 MCP（示例）

在 Claude Code 的交互式 REPL 或某些插件界面中，可以调用你的 MCP（语法依版本而异），示例动作：

/mcp custom-search.search


或在你的 prompt 中允许使用该工具，让 Claude 向 MCP 发送请求并消费 SSE 流。具体交互方式参见 Claude Code 的常用工作流说明。
Anthropic

七、验证与故障排查清单（快速问题定位）

看不到 SSE 输出：确认 curl 使用 -N、请求包含 Accept: text/event-stream。
Ably Realtime

返回 401/403：确认你在 claude mcp add 或 curl 中传的 Authorization token 与服务端 MCP_API_KEY 一致；注意 Bearer 前缀与大小写。
GitHub

域名/端口不可达：检查服务器防火墙、端口映射（Docker 情况下 -p 4002:4002）以及 mini.ewuzhe.dpdns.org 是否解析到正确主机。

Claude 不发送 header：检查你使用的 claude 版本，确认 --header 支持；若 CLI 版本问题，可用配置文件方式写入 header（并重启/reload）。
Anthropic
GitHub

后端搜索服务失败：查看容器 / 服务日志（docker-compose logs -f mcp），以定位 BACKEND_SEARCH_URL 调用失败或密钥问题。

八、示例一条完整的快速上手命令序列（从部署到验证）
# 1) 在本机设置环境变量并运行容器（示例）
export MCP_API_KEY="sk-wuzhe12345"
export BACKEND_API_KEY="tavily-xxxxx"
export BACKEND_SEARCH_URL="https://api.tavily.com/search"
docker-compose up --build -d

# 2) curl 本地验证（带 token）
curl -N \
  -H "Accept: text/event-stream" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${MCP_API_KEY}" \
  -d '{"query":"最新的AI技术进展","max_results":2}' \
  http://mini.ewuzhe.dpdns.org:4002/search

# 3) 将 MCP 添加到 Claude CLI（让 Claude 在调用时自动携带 header）
claude mcp add custom-search --transport http http://mini.ewuzhe.dpdns.org:4002/ --header "Authorization: Bearer ${MCP_API_KEY}"

# 4) 列表确认
claude mcp list

九、附注与推荐（后续迭代建议）

开发阶段：用明文 HTTP + domain:port 做功能验证可行，但进入生产前务必启用 HTTPS、访问控制、速率限制与审计日志。

SSE 稳定性：在后续版本考虑实现 heartbeat、事件序号（id/seq）和可重连逻辑，防止丢失或重复事件。
Ably Realtime

性能：若将来接入多客户并发，建议添加连接配额、反向代理（nginx）和水平扩展方案。

文档与自动化：把上述 curl 测试写入 README，并把 claude mcp add 命令写成脚本，降低门槛。

十、参考（关键来源）

Anthropic — Model Context Protocol (MCP) 文档（包含 claude mcp add --header 示例）。
Anthropic

GitHub issue（Anthropic/claude-code）指出并确认 --header "Authorization: Bearer <token>" 的正确用法（修正文档示例）。
GitHub

SSE（Server-Sent Events）最佳实践与 Accept: text/event-stream / 实时显示 curl -N 使用说明。
Ably Realtime

FastAPI 官方：自定义响应 / StreamingResponse（用于实现 SSE）。
FastAPI

FastAPI SSE 示例与讲解（实践型文章，演示如何按 SSE 格式逐条 yield）。
Medium

如果你愿意，我可以立刻：

把上面的 main.py、requirements.txt、Dockerfile、docker-compose.yml 打包成一个可直接运行的仓库结构（给你一份 ZIP 或直接粘贴完整文件），

或者 直接生成一套 claude mcp add 的脚本（带读取 .env 的示例），并把 curl 测试用例写成可执行的 test_stream.sh 脚本。