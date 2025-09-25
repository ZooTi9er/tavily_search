# Tavily Search MCP Server - Claude 开发指南

thinking in english, speaking in chinese.

## 项目概述

这是一个基于 FastAPI 的 MCP (Model Context Protocol) SSE 服务器，专门集成 Tavily 搜索 API。该项目设计用于与 Claude CLI 配合，提供强大的搜索能力。

### 核心特性
- **MCP 协议支持**: 完整的 Model Context Protocol 实现
- **SSE 流式响应**: 实时流式搜索结果传输
- **FastAPI + FastMCP**: 高性能异步 Web 服务框架
- **容器化部署**: Docker 和 Docker Compose 支持
- **监控完整**: 健康检查、指标收集、日志记录
- **测试完备**: 包含集成测试和性能测试脚本

## 技术架构

### 架构设计
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Claude CLI    │    │   FastAPI App   │    │   FastMCP App   │
│                 │    │                 │    │                 │
│  - MCP Client   │◄──►│  - HTTP Endpoints│◄──►│  - MCP Tools    │
│  - HTTP Client  │    │  - Middleware   │    │  - Protocol     │
│                 │    │  - CORS         │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │ Tavily Search  │
                       │      API        │
                       │                 │
                       │  - HTTP Client  │
                       │  - Retry Logic  │
                       │  - Error Handling│
                       └─────────────────┘
```

### 关键组件

#### 1. 应用入口 (`app/main.py`)
- FastAPI 应用初始化
- MCP 适配器集成
- 端点路由配置
- 中间件设置（CORS、日志、认证）

#### 2. 配置管理 (`app/config.py`)
- 环境变量配置
- Pydantic Settings 验证
- 支持开发/生产环境切换

#### 3. 服务层 (`app/services.py`)
- `TavilySearchService`: 搜索 API 集成
- `SSEService`: 流式响应处理
- `HealthService`: 健康检查
- `MetricsService`: 性能指标收集

#### 4. MCP 适配层 (`app/mcp_adapter/`)
- FastMCP 集成
- 工具注册和调用
- 协议转换

## 开发环境设置

### 前置要求
- Python 3.11+
- uv (包管理器)
- Docker 20.10+ (可选)

### 快速开始

1. **克隆项目**
```bash
git clone <repository-url>
cd tavily_search
```

2. **环境配置**
```bash
cp .env.example .env
# 编辑 .env 文件，设置必需的 API 密钥
```

3. **安装依赖**
```bash
uv sync
# 或
pip install -r requirements.txt
```

4. **启动开发服务器**
```bash
# 使用脚本启动
./scripts/start.sh

# 或直接启动
uvicorn app.main:app --reload
```

### 环境变量配置

#### 必需配置
```bash
MCP_API_KEY=your-mcp-api-key-here
BACKEND_API_KEY=your-tavily-api-key-here
```

#### 可选配置
```bash
DEBUG=false
HOST=0.0.0.0
PORT=4002
BACKEND_SEARCH_URL=https://api.tavily.com/search
BACKEND_TIMEOUT=30
LOG_LEVEL=INFO
SSE_KEEPALIVE_TIMEOUT=15
SSE_MAX_CONNECTIONS=100
```

## 开发工作流

### 代码规范

项目遵循严格的代码规范：

#### Python 代码规范
- **文件大小**: 每个文件 ≤ 300 行
- **类型注解**: 强类型，尽可能使用完整的类型提示
- **导入顺序**: 标准库、第三方库、本地模块
- **命名规范**:
  - 函数/变量: `snake_case`
  - 类: `PascalCase`
  - 常量: `UPPER_SNAKE_CASE`

#### 代码格式化
```bash
# 格式化代码
black app/

# 导入排序
isort app/

# 代码检查
flake8 app/

# 类型检查
mypy app/
```

### 测试

#### 测试结构
```bash
scripts/
├── test_sse.sh          # SSE 功能测试
├── test_integration.sh  # 集成测试
└── deploy.sh           # 部署脚本

docs/
├── 01-planning/        # 项目规划文档
├── 02-research/        # 技术研究文档
├── 03-testing/         # 测试文档和报告
├── 04-tracking/        # 项目跟踪文档
└── 05-archives/        # 归档文档
```

#### 运行测试
```bash
# 设置 API 密钥
export MCP_API_KEY=your-api-key

# SSE 测试
./scripts/test_sse.sh -k $MCP_API_KEY

# 集成测试
./scripts/test_integration.sh
```

### 日志和调试

#### 日志配置
- 日志级别: DEBUG, INFO, WARNING, ERROR
- 输出位置: 控制台 + 文件 (logs/app.log)
- 结构化日志: 使用 structlog

#### 调试模式
```bash
# 启用调试模式
DEBUG=true
LOG_LEVEL=DEBUG
```

## API 使用指南

### 端点总览

| 端点 | 方法 | 描述 | 认证 |
|------|------|------|------|
| `/health` | GET | 健康检查 | 可选 |
| `/metrics` | GET | 性能指标 | Bearer |
| `/search` | POST | SSE 搜索 | Bearer |
| `/search/json` | POST | JSON 搜索 | Bearer |
| `/` | GET | 服务信息 | 无 |
| `/mcp/*` | varies | MCP 协议 | Bearer |

### 搜索 API

#### SSE 搜索 (推荐)
```bash
curl -N \
  -H "Accept: text/event-stream" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_MCP_API_KEY" \
  -d '{"query":"最新AI技术","max_results":5}' \
  http://localhost:4002/search
```

#### JSON 搜索
```bash
curl -s \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_MCP_API_KEY" \
  -d '{"query":"最新AI技术","max_results":5}' \
  http://localhost:4002/search/json
```

### 请求格式
```json
{
  "query": "搜索关键词",
  "max_results": 5,
  "search_depth": "basic",
  "include_answer": false,
  "include_raw_content": false,
  "include_images": false
}
```

### 响应格式 (JSON)
```json
{
  "query": "搜索关键词",
  "results": [
    {
      "title": "结果标题",
      "url": "https://example.com",
      "content": "内容摘要",
      "raw_content": "完整内容",
      "score": 0.85,
      "published_date": "2025-01-01"
    }
  ],
  "answer": "生成的答案",
  "response_time": 1.23
}
```

## MCP 协议集成

### Claude CLI 配置

#### 添加 MCP 服务
```bash
claude mcp add tavily-search \
  --transport http \
  http://localhost:4002/ \
  --header "Authorization: Bearer YOUR_MCP_API_KEY"
```

#### 使用 MCP 工具
在 Claude Code CLI 中：
```
/mcp tavily-search.search query="最新AI技术" max_results=5
```

### MCP 工具定义

#### search 工具
```python
@mcp.tool()
async def search(
    query: str,
    max_results: int = 5,
    search_depth: str = "basic",
    include_raw_content: bool = False,
    include_domains: Optional[List[str]] = None,
    exclude_domains: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """使用 Tavily API 进行智能搜索"""
    # 实现细节...
```

## 部署指南

### Docker 部署

#### 使用 Docker Compose (推荐)
```bash
# 构建并启动
docker-compose up --build -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

#### 直接使用 Docker
```bash
# 构建镜像
docker build -t mcp-sse-server .

# 运行容器
docker run -d \
  -p 4002:4002 \
  -e MCP_API_KEY=your-api-key \
  -e BACKEND_API_KEY=your-tavily-key \
  mcp-sse-server
```

### 生产环境配置

#### 环境变量
```bash
# 生产环境设置
DEBUG=false
LOG_LEVEL=WARNING
HOST=0.0.0.0
PORT=4002

# 安全设置
MCP_API_KEY=your-secure-api-key
BACKEND_API_KEY=your-tavily-api-key

# 性能优化
SSE_MAX_CONNECTIONS=1000
BACKEND_TIMEOUT=30
```

#### 反向代理 (Nginx)
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:4002;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_buffering off;
    }

    location /sse {
        proxy_pass http://localhost:4002;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_buffering off;
        proxy_cache off;
    }
}
```

## 监控和维护

### 健康检查
```bash
curl http://localhost:4002/health
```

### 性能指标
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
     http://localhost:4002/metrics
```

### 日志管理
- 应用日志: `logs/app.log`
- Docker 日志: `docker-compose logs -f`
- 结构化日志: 使用 JSON 格式便于解析

### 常见问题

#### 1. API 密钥错误
- 检查 `MCP_API_KEY` 和 `BACKEND_API_KEY` 配置
- 验证 Tavily API 密钥有效性

#### 2. 连接超时
- 检查网络连接
- 调整 `BACKEND_TIMEOUT` 参数
- 验证 Tavily API 服务状态

#### 3. SSE 连接断开
- 检查代理配置
- 调整 `SSE_KEEPALIVE_TIMEOUT`
- 验证客户端连接稳定性

## 性能优化

### 并发处理
- 默认支持 100+ 并发连接
- 可通过 `SSE_MAX_CONNECTIONS` 调整
- 使用异步 I/O 提高性能

### 缓存策略
- HTTP 客户端连接池
- 响应时间统计
- 可选 Redis 集成（见 docker-compose.yml）

### 错误处理
- 自动重试机制
- 优雅降级
- 详细的错误日志

## 贡献指南

### 代码贡献流程
1. Fork 项目
2. 创建功能分支
3. 遵循代码规范
4. 添加测试用例
5. 提交 Pull Request

### 开发最佳实践
- 保持文件 ≤ 300 行
- 使用强类型注解
- 编写文档字符串
- 添加错误处理
- 性能考虑

### 测试要求
- 新功能必须包含测试
- 保持测试覆盖率
- 集成测试验证端到端流程

## 故障排除

### 调试技巧
1. **启用调试模式**: `DEBUG=true`
2. **检查日志**: `logs/app.log`
3. **测试端点**: 使用提供的测试脚本
4. **验证配置**: 检查环境变量设置

### 常见错误及解决方案

#### 认证失败 (401)
```bash
# 检查 API 密钥
echo $MCP_API_KEY

# 验证请求格式
curl -H "Authorization: Bearer $MCP_API_KEY" \
     http://localhost:4002/health
```

#### 连接超时
```bash
# 检查网络连接
curl -I https://api.tavily.com

# 调整超时设置
BACKEND_TIMEOUT=60
```

#### 服务启动失败
```bash
# 检查端口占用
lsof -i :4002

# 检查依赖
uv pip list

# 验证配置
python -c "from app.config import settings; print(settings.dict())"
```

## 版本信息

- **当前版本**: 1.0.0
- **Python 版本**: 3.11+
- **FastAPI**: 0.111.0
- **FastMCP**: 0.4.0

## 相关资源

- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [FastMCP 文档](https://github.com/jlowley/fastmcp)
- [Tavily API 文档](https://tavily.com/documentation)
- [MCP 协议规范](https://modelcontextprotocol.io/)
- [Claude CLI 文档](https://docs.anthropic.com/claude/docs/claude-cli)

---

**注意**: 本项目遵循严格的开发规范和架构原则。在修改代码时，请确保：
1. 遵循代码规范和文件大小限制
2. 添加适当的类型注解
3. 包含必要的测试
4. 更新相关文档
5. 保持向后兼容性