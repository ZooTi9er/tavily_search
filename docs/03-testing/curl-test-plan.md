# MCP SSE Server curl 测试方案

## 概述

本文档提供了使用 curl 命令手动测试 MCP SSE Server 各个端点的详细方案。

## 环境准备

### 1. 设置环境变量

```bash
# 设置服务器 URL
export SERVER_URL="http://mini.ewuzhe.dpdns.org:4002"

# 设置 API 密钥
export MCP_API_KEY="sk-12345"

# 或者一次性设置所有变量
export SERVER_URL="http://mini.ewuzhe.dpdns.org:4002"
export MCP_API_KEY="sk-12345"
```

### 2. 验证服务器状态

```bash
# 检查服务器是否运行
curl -s "http://mini.ewuzhe.dpdns.org:4002/health" | jq .


curl -s "http://mini.ewuzhe.dpdns.org:4002/health" | jq .


```

## 端点测试

### 1. 健康检查端点

**端点**: `GET /health`

```bash
# 基本健康检查
curl -s "http://mini.ewuzhe.dpdns.org:4002/health" | jq .

# 带详细输出的健康检查
curl -v "http://mini.ewuzhe.dpdns.org:4002/health"
```

**预期响应**:
```json
{
  "status": "healthy",
  "timestamp": "2025-08-28T10:30:00Z",
  "version": "1.0.0"
}
```

### 2. JSON 搜索端点

**端点**: `POST /search/json`

#### 基本搜索请求

```bash
# 基本搜索



curl -v -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{
      "query": "最新的AI技术进展",
      "max_results": 3
    }' | jq .


```bash
# 包含答案的搜索
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{
      "query": "什么是机器学习",
      "max_results": 5,
      "include_answer": true,
      "search_depth": "basic"
    }' | jq .
```

#### 高级搜索选项

```bash
# 高级搜索配置
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{
      "query": "深度学习框架比较",
      "max_results": 10,
      "include_answer": true,
      "search_depth": "advanced",
      "include_raw_content": true,
      "include_images": true
    }' | jq .
```

**预期响应结构**:
```json
{
  "query": "搜索查询",
  "results": [
    {
      "title": "结果标题",
      "url": "https://example.com",
      "content": "内容摘要",
      "raw_content": "完整内容",
      "score": 0.95,
      "published_date": "2025-08-28"
    }
  ],
  "answer": "AI生成的答案",
  "images": [],
  "response_time": 1.5,
  "timestamp": 1756379293.123456
}
```

### 3. SSE 流式搜索端点

**端点**: `POST /search`

#### 基本 SSE 流测试

```bash
# 发送 SSE 请求
curl -N -X POST "http://mini.ewuzhe.dpdns.org:4002/search" \
    -H "Accept: text/event-stream" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{
      "query": "实时新闻",
      "max_results": 3
    }'
```

#### 保存 SSE 响应到文件

```bash
# 保存 SSE 响应到文件进行分析
curl -N -X POST "http://mini.ewuzhe.dpdns.org:4002/search" \
    -H "Accept: text/event-stream" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{
      "query": "技术趋势",
      "max_results": 5
    }' > sse_response.txt

# 查看 SSE 响应
cat sse_response.txt
```

#### 预期的 SSE 事件格式

```
event: search
data: {"type": "start", "message": "开始搜索", "query": "搜索查询", "timestamp": 1756379293.123456}

event: search
data: {"type": "result", "result": {"title": "结果1", "url": "https://example.com", "content": "内容摘要"}, "index": 0, "total": 3, "timestamp": 1756379293.234567}

event: search
data: {"type": "result", "result": {"title": "结果2", "url": "https://example.com", "content": "内容摘要"}, "index": 1, "total": 3, "timestamp": 1756379293.345678}

event: search
data: {"type": "complete", "message": "搜索完成", "total_results": 2, "response_time": 0.8, "timestamp": 1756379293.456789}

event: done
data: {"message": "Stream completed"}
```

### 4. 指标端点

**端点**: `GET /metrics`

```bash
# 获取服务指标
curl -s -X GET "http://mini.ewuzhe.dpdns.org:4002/metrics" \
  -H "Authorization: Bearer sk-12345" | jq .
```

**预期响应**:
```json
{
  "total_requests": 150,
  "successful_requests": 120,
  "failed_requests": 30,
  "average_response_time": 0.004,
  "active_connections": 2,
  "timestamp": "1756379293.456789"
}
```

## 错误处理测试

### 1. 认证错误测试

#### 缺少 Authorization 头

```bash
# 缺少认证头
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -d '{"query": "test"}' | jq .
```

**预期错误**:
```json
{
  "error": "http_error",
  "message": "Missing Authorization header",
  "details": null,
  "timestamp": 1756379293.123456
}
```

#### 无效的 API Key

```bash
# 无效的 API Key
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer invalid-key" \
    -d '{"query": "test"}' | jq .
```

**预期错误**:
```json
{
  "error": "authentication_error",
  "message": "Invalid API key",
  "details": null,
  "timestamp": 1756379293.123456
}
```

### 2. 请求格式错误测试

#### 无效的 JSON 格式

```bash
# 无效的 JSON
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{"query": "test", "max_results": "invalid_number"}' | jq .
```

**预期错误**:
```json
{
  "error": "validation_error",
  "message": "Invalid request format",
  "details": {
    "errors": [
      {
        "type": "int_parsing",
        "loc": ["body", "max_results"],
        "msg": "Input should be a valid integer"
      }
    ]
  },
  "timestamp": 1756379293.123456
}
```

#### 缺少必需字段

```bash
# 缺少 query 字段
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{"max_results": 3}' | jq .
```

### 3. 服务器错误测试

#### 测试模式下的错误模拟

```bash
# 测试空查询
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{"query": "", "max_results": 3}' | jq .
```

## 性能测试

### 1. 基准测试

```bash
# 测试响应时间
time curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{"query": "性能测试", "max_results": 5}' > /dev/null
```

### 2. 并发测试

```bash
# 并发请求测试（使用 & 后台运行）
for i in {1..10}; do
  curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
      -H "Content-Type: application/json" \
      -H "Authorization: Bearer sk-12345" \
      -d "{\"query\": \"并发测试 $i\", \"max_results\": 3}" > "response_$i.json" &
done

# 等待所有请求完成
wait

# 检查结果
for i in {1..10}; do
  echo "Response $i:"
  cat response_$i.json | jq '.response_time'
done

# 清理临时文件
rm response_*.json
```

### 3. 大量数据测试

```bash
# 测试大量结果请求
curl -s -X POST "http://mini.ewuzhe.dpdns.org:4002/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer sk-12345" \
    -d '{
      "query": "大数据测试",
      "max_results": 50,
      "include_raw_content": true
    }' | jq '.response_time'
```

## 测试脚本

### 1. 基础测试脚本

创建 `test_endpoints.sh` 文件：

```bash
#!/bin/bash

# 设置环境变量
SERVER_URL="${SERVER_URL:-http://mini.ewuzhe.dpdns.org:4002}"
MCP_API_KEY="${MCP_API_KEY:-sk-12345}"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 测试函数
test_endpoint() {
  local name="$1"
  local command="$2"

  echo -e "${YELLOW}测试: $name${NC}"
  if eval "$command" > /dev/null 2>&1; then
    echo -e "${GREEN}✓ 通过${NC}"
  else
    echo -e "${RED}✗ 失败${NC}"
  fi
}

# 运行测试
echo "开始端点测试..."
echo "服务器URL: $SERVER_URL"
echo ""

# 健康检查
test_endpoint "健康检查" "curl -s '$SERVER_URL/health'"

# JSON 搜索
test_endpoint "JSON 搜索" "curl -s -X POST '$SERVER_URL/search/json' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer $MCP_API_KEY' \
  -d '{\"query\": \"测试\", \"max_results\": 3}'"

# SSE 搜索
test_endpoint "SSE 搜索" "curl -N -X POST '$SERVER_URL/search' \
  -H 'Accept: text/event-stream' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer $MCP_API_KEY' \
  -d '{\"query\": \"测试\", \"max_results\": 2}' > /dev/null"

# 指标端点
test_endpoint "指标端点" "curl -s '$SERVER_URL/metrics' \
  -H 'Authorization: Bearer $MCP_API_KEY'"

echo ""
echo "测试完成！"
```

### 2. 运行测试脚本

```bash
# 赋予执行权限
chmod +x test_endpoints.sh

# 运行测试
./test_endpoints.sh
```

## 故障排除

### 1. 常见问题

#### 服务器未启动

```bash
# 检查服务器状态
curl -v "$SERVER_URL/health"

# 启动服务器
# 根据您的项目启动方式，可能是：
# uv run app/main.py
# 或
# python app/main.py
```

#### 环境变量未设置

```bash
# 检查环境变量
echo "SERVER_URL: $SERVER_URL"
echo "MCP_API_KEY: $MCP_API_KEY"

# 设置环境变量
export SERVER_URL="http://mini.ewuzhe.dpdns.org:4002"
export MCP_API_KEY="sk-12345"
```

#### 端口被占用

```bash
# 检查端口占用
lsof -i :4002

# 更改服务器端口
export SERVER_URL="http://localhost:4003"
```

### 2. 调试技巧

#### 详细输出

```bash
# 使用 -v 参数查看详细请求信息
curl -v -X POST "$SERVER_URL/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $MCP_API_KEY" \
    -d '{"query": "调试测试"}'
```

#### 保存请求和响应

```bash
# 保存完整的请求响应到文件
curl -v -X POST "$SERVER_URL/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $MCP_API_KEY" \
    -d '{"query": "保存测试"}' > debug_output.txt 2>&1

# 查看调试信息
cat debug_output.txt
```

#### 使用 jq 格式化 JSON

```bash
# 确保安装了 jq
# macOS: brew install jq
# Ubuntu: sudo apt-get install jq

# 格式化 JSON 响应
curl -s -X POST "$SERVER_URL/search/json" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $MCP_API_KEY" \
    -d '{"query": "格式化测试"}' | jq .
```

## 测试检查清单

- [ ] 健康检查端点响应正常
- [ ] JSON 搜索端点返回正确格式
- [ ] SSE 流式搜索能够接收完整事件流
- [ ] 指标端点返回正确的统计数据
- [ ] 认证错误处理正确
- [ ] 请求格式验证正确
- [ ] 并发请求处理正常
- [ ] 响应时间在可接受范围内
- [ ] 环境变量配置正确
- [ ] 错误消息格式一致

## 总结

本测试方案提供了使用 curl 命令全面测试 MCP SSE Server 的方法。通过这些测试，您可以验证服务器的各个端点是否正常工作，确保认证机制正确，并评估性能表现。建议在开发和部署过程中定期运行这些测试，以确保服务的稳定性和可靠性。
