# MCP SSE Server for Tavily Search API

一个基于 FastAPI 的 MCP (Model Context Protocol) SSE 服务端，集成 Tavily 搜索 API。

## 特性

- **FastAPI SSE 服务端**: 高性能的异步 Web 服务
- **Tavily API 集成**: 集成强大的搜索 API
- **Server-Sent Events**: 支持流式响应
- **API 认证**: Bearer Token 认证
- **容器化部署**: 支持 Docker 部署
- **监控支持**: 健康检查和指标收集
- **测试完整**: 包含完整的测试脚本

## 快速开始

### 1. 环境要求

```bash
- Python 3.11+
- Docker 20.10+
- Docker Compose
```

### 2. 环境配置

复制配置文件：
```bash
cp .env.example .env
```

编辑 `.env` 文件，设置 API 密钥：
```bash
MCP_API_KEY=your-mcp-api-key-here
BACKEND_API_KEY=your-tavily-api-key-here
BACKEND_SEARCH_URL=https://api.tavily.com/search
```

### 3. 启动服务

使用 Docker Compose 启动：
```bash
docker-compose up --build -d
```

或者使用 Python 启动：
```bash
pip install -r requirements.txt
python main.py
```

### 4. 验证服务

健康检查：
```bash
curl http://localhost:4002/health
```

API 文档：
```
http://localhost:4002/docs
```

## API 使用

### SSE 搜索

```bash
curl -N \
  -H "Accept: text/event-stream" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_MCP_API_KEY" \
  -d '{"query":"最新AI技术","max_results":3}' \
  http://localhost:4002/search
```

### JSON 搜索

```bash
curl -s \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_MCP_API_KEY" \
  -d '{"query":"最新AI技术","max_results":3}' \
  http://localhost:4002/search/json
```

## 项目结构

```
tavily_search/
├── app/                    # 应用核心代码
│   ├── __init__.py
│   ├── main.py             # FastAPI 应用入口
│   ├── config.py           # 配置管理
│   ├── models.py           # 数据模型
│   ├── services.py         # 业务逻辑
│   └── utils.py            # 工具函数
├── scripts/                # 部署和测试脚本
│   ├── deploy.sh           # 部署脚本
│   ├── test_sse.sh         # SSE 测试脚本
│   └── test_integration.sh # 集成测试脚本
├── docs/                   # 文档
│   ├── 01-planning/       # 项目规划
│   │   ├── product-requirements.md
│   │   ├── implementation-plan.md
│   │   └── task-breakdown.md
│   ├── 02-research/       # 技术研究
│   │   └── mcp-protocol-analysis.md
│   ├── 03-testing/        # 测试文档
│   │   ├── curl-test-plan.md
│   │   └── test-report.md
│   ├── 04-tracking/       # 项目跟踪
│   │   └── project-tasks.md
│   └── 05-archives/       # 归档文档
│       └── work-summary.md
├── discuss/                # 讨论文档
├── logs/                   # 日志目录
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
├── .env.example
└── README.md
```

## 端点说明

### 健康检查
- **URL**: `GET /health`
- **描述**: 服务健康状态检查
- **返回**: 健康状态信息

### 搜索 (SSE)
- **URL**: `POST /search`
- **描述**: 执行搜索并返回 SSE 流式响应
- **认证**: 需要 Bearer Token

### 搜索 (JSON)
- **URL**: `POST /search/json`
- **描述**: 执行搜索并返回 JSON 响应
- **认证**: 需要 Bearer Token

### 指标
- **URL**: `GET /metrics`
- **描述**: 服务性能指标
- **认证**: 需要 Bearer Token

## 测试

### 基本测试
```bash
# 设置 API 密钥
export MCP_API_KEY=your-api-key

# 运行 SSE 测试
./scripts/test_sse.sh -k $MCP_API_KEY

# 运行集成测试
./scripts/test_integration.sh
```

### 测试覆盖
- 健康检查测试
- API 认证测试
- SSE 流测试
- JSON 端点测试
- 错误处理测试
- 并发请求测试
- 大数据量测试
- 超时处理测试

## 部署

### 自动部署
```bash
# 使用部署脚本
./scripts/deploy.sh
```

### 手动部署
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

### Docker Compose
```bash
# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## Claude CLI 配置

### 添加 MCP 服务
```bash
claude mcp add tavily-search \
  --transport http \
  http://localhost:4002/ \
  --header "Authorization: Bearer YOUR_MCP_API_KEY"
```

### 查看配置
```bash
claude mcp list
```

### 使用 MCP 服务
在 Claude Code CLI 中使用：
```
/mcp tavily-search.search
```

## 性能指标

- **响应时间**: < 1s (首字节)
- **并发支持**: 100+ 并发连接
- **内存使用**: < 100MB (正常运行)
- **错误率**: < 0.1%

## 配置参数

| 参数 | 描述 | 默认值 |
|------|------|--------|
| `DEBUG` | 调试模式 | `false` |
| `HOST` | 监听地址 | `0.0.0.0` |
| `PORT` | 监听端口 | `4002` |
| `MCP_API_KEY` | MCP API 密钥 | 必填 |
| `BACKEND_API_KEY` | Tavily API 密钥 | 必填 |
| `BACKEND_SEARCH_URL` | 搜索 API URL | `https://api.tavily.com/search` |
| `BACKEND_TIMEOUT` | 后端超时时间 | `30` |
| `LOG_LEVEL` | 日志级别 | `INFO` |
| `SSE_KEEPALIVE_TIMEOUT` | SSE 保活超时 | `15` |
| `SSE_MAX_CONNECTIONS` | SSE 最大连接数 | `100` |

## 开发指南

### 本地开发
```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动开发服务器
uvicorn app.main:app --reload
```

### 代码检查
```bash
# 格式化代码
black app/

# 检查代码
flake8 app/

# 类型检查
mypy app/
```

### 运行测试
```bash
# 安装测试依赖
pip install pytest pytest-asyncio pytest-cov

# 运行测试
pytest tests/

# 生成覆盖率报告
pytest --cov=app --cov-report=html
```

## 贡献指南

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 许可证

本项目采用 MIT 许可证，详见 [LICENSE](LICENSE) 文件。

## 联系方式

- 项目维护者: [your-email@example.com](mailto:your-email@example.com)
- 问题反馈: [GitHub Issues](https://github.com/yourusername/tavily-search/issues)
- 项目文档: [项目文档](docs/01-planning/)

## 更新日志

### v1.0.0 (2025-08-28)
- 初始版本发布
- 实现完整的 MCP SSE 服务端
- 添加 Docker 容器化支持
- 完整的测试脚本
- Claude CLI 集成支持

---

**项目状态**: ✅ 开发完成
**最后更新**: 2025-09-25
**文档重组**: 文档结构已优化，移除重复内容，按类型分类存储