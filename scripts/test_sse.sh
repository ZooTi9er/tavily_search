#!/bin/bash

# MCP SSE Server 测试脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 显示帮助信息
show_help() {
    cat << EOF
MCP SSE Server 测试脚本

用法: $0 [选项]

选项:
    -u, --url URL         服务器URL (默认: $SERVER_URL)
    -d, --domain          使用域名测试 (默认: $DOMAIN_URL)
    -k, --key KEY         MCP API Key
    -q, --query QUERY     测试查询 (默认: $TEST_QUERY)
    -r, --results NUM     最大结果数 (默认: $MAX_RESULTS)
    -h, --help            显示此帮助信息

环境变量:
    MCP_API_KEY            MCP API Key

示例:
    $0 -k your-api-key-here
    $0 -u http://localhost:4002 -k your-api-key -q "测试查询"
    $0 -d -k your-api-key -q "域名测试"
EOF
}

# 解析命令行参数
parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            -u|--url)
                SERVER_URL="$2"
                shift 2
                ;;
            -d|--domain)
                USE_DOMAIN=true
                shift
                ;;
            -k|--key)
                MCP_API_KEY="$2"
                shift 2
                ;;
            -q|--query)
                TEST_QUERY="$2"
                shift 2
                ;;
            -r|--results)
                MAX_RESULTS="$2"
                shift 2
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            *)
                log_error "未知选项: $1"
                show_help
                exit 1
                ;;
        esac
    done
}

# 检查必要参数
check_requirements() {
    if [ -z "$MCP_API_KEY" ]; then
        log_error "请提供 MCP API Key"
        log_error "使用 -k 选项或设置 MCP_API_KEY 环境变量"
        exit 1
    fi
    
    if ! command -v curl &> /dev/null; then
        log_error "curl 命令未找到"
        exit 1
    fi
}

# 测试健康检查端点
test_health() {
    log_info "测试健康检查端点..."
    
    local health_url="${SERVER_URL}/health"
    local response=$(curl -s "$health_url" 2>/dev/null || echo "")
    
    if echo "$response" | grep -q "healthy"; then
        log_success "健康检查通过"
        return 0
    else
        log_error "健康检查失败"
        log_error "响应: $response"
        return 1
    fi
}

# 测试 SSE 流
test_sse_stream() {
    log_info "测试 SSE 流..."
    
    local search_url="${SERVER_URL}/search"
    local temp_file=$(mktemp)
    
    # 构建请求数据
    local request_data="{\"query\":\"$TEST_QUERY\",\"max_results\":$MAX_RESULTS}"
    
    log_info "发送 SSE 请求..."
    log_info "URL: $search_url"
    log_info "查询: $TEST_QUERY"
    log_info "最大结果: $MAX_RESULTS"
    
    # 发送 SSE 请求并保存响应
    if curl -N \
        -H "Accept: text/event-stream" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $MCP_API_KEY" \
        -d "$request_data" \
        "$search_url" > "$temp_file" 2>/dev/null; then
        
        log_success "SSE 请求发送成功"
        
        # 分析响应
        analyze_sse_response "$temp_file"
        
    else
        log_error "SSE 请求失败"
        return 1
    fi
    
    # 清理临时文件
    rm -f "$temp_file"
}

# 分析 SSE 响应
analyze_sse_response() {
    local response_file="$1"
    
    log_info "分析 SSE 响应..."
    
    # 统计事件数量
    local total_events=$(awk '/^data:/ {count++} END {print count+0}' "$response_file")
    local start_events=$(awk '/start/ {count++} END {print count+0}' "$response_file")
    local result_events=$(awk '/result/ {count++} END {print count+0}' "$response_file")
    local complete_events=$(awk '/complete/ {count++} END {print count+0}' "$response_file")
    local error_events=$(awk '/error/ {count++} END {print count+0}' "$response_file")
    
    log_info "事件统计:"
    log_info "  总事件数: $total_events"
    log_info "  开始事件: $start_events"
    log_info "  结果事件: $result_events"
    log_info "  完成事件: $complete_events"
    log_info "  错误事件: $error_events"
    
    # 检查事件完整性
    if [ "$start_events" -gt 0 ] && [ "$complete_events" -gt 0 ] && [ "$error_events" -eq 0 ]; then
        log_success "SSE 流完整性检查通过"
        
        # 显示一些示例结果
        log_info "示例结果:"
        grep -A 5 -B 1 "result" "$response_file" | head -20 | sed 's/^/  /'
        
    else
        log_warning "SSE 流可能不完整"
        
        if [ "$error_events" -gt 0 ]; then
            log_error "发现错误事件"
            grep -A 3 -B 1 "error" "$response_file" | sed 's/^/  /'
        fi
    fi
}

# 测试 JSON 端点
test_json_endpoint() {
    log_info "测试 JSON 端点..."
    
    local json_url="${SERVER_URL}/search/json"
    local request_data="{\"query\":\"$TEST_QUERY\",\"max_results\":2}"
    
    local response=$(curl -s \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $MCP_API_KEY" \
        -d "$request_data" \
        "$json_url" 2>/dev/null || echo "")
    
    if echo "$response" | grep -q "query"; then
        log_success "JSON 端点测试通过"
        
        # 显示响应统计
        local result_count=$(echo "$response" | grep -o '"title"' | wc -l)
        log_info "返回结果数: $result_count"
        
    else
        log_error "JSON 端点测试失败"
        log_error "响应: $response"
        return 1
    fi
}

# 测试指标端点
test_metrics() {
    log_info "测试指标端点..."
    
    local metrics_url="${SERVER_URL}/metrics"
    local response=$(curl -s \
        -H "Authorization: Bearer $MCP_API_KEY" \
        "$metrics_url" 2>/dev/null || echo "")
    
    if echo "$response" | grep -q "total_requests"; then
        log_success "指标端点测试通过"
        
        # 显示一些关键指标
        log_info "服务指标:"
        echo "$response" | grep -E '"(total_requests|successful_requests|average_response_time|active_connections)"' | sed 's/^/  /'
        
    else
        log_error "指标端点测试失败"
        log_error "响应: $response"
        return 1
    fi
}

# 测试错误处理
test_error_handling() {
    log_info "测试错误处理..."
    
    # 测试无效 API Key
    log_info "测试无效 API Key..."
    local response=$(curl -s \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer invalid-key" \
        -d '{"query":"test"}' \
        "${SERVER_URL}/search/json" 2>/dev/null || echo "")
    
    if echo "$response" | grep -q "Invalid API key"; then
        log_success "无效 API Key 处理正确"
    else
        log_warning "无效 API Key 处理可能有问题"
    fi
    
    # 测试缺失 API Key
    log_info "测试缺失 API Key..."
    local response=$(curl -s \
        -H "Content-Type: application/json" \
        -d '{"query":"test"}' \
        "${SERVER_URL}/search/json" 2>/dev/null || echo "")
    
    if echo "$response" | grep -q "Missing Authorization header"; then
        log_success "缺失 API Key 处理正确"
    else
        log_warning "缺失 API Key 处理可能有问题"
    fi
}

# 性能测试
test_performance() {
    log_info "执行性能测试..."
    
    local start_time=$(date +%s)
    local request_count=5
    local success_count=0
    
    log_info "发送 $request_count 个并发请求..."
    
    for i in $(seq 1 $request_count); do
        local response=$(curl -s \
            -H "Content-Type: application/json" \
            -H "Authorization: Bearer $MCP_API_KEY" \
            -d '{"query":"性能测试","max_results":1}' \
            "${SERVER_URL}/search/json" 2>/dev/null || echo "")
        
        if echo "$response" | grep -q "query"; then
            ((success_count++))
        fi
        
        log_info "  请求 $i: $([ $success_count -eq $i ] && echo "成功" || echo "失败")"
    done
    
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    log_info "性能测试结果:"
    log_info "  成功请求数: $success_count/$request_count"
    log_info "  总耗时: $duration 秒"
    log_info "  平均响应时间: $((duration * 1000 / request_count)) 毫秒"
    
    if [ $success_count -eq $request_count ]; then
        log_success "性能测试通过"
    else
        log_warning "性能测试部分失败"
    fi
}

# 主函数
main() {
    log_info "MCP SSE Server 测试开始..."
    
    # 解析参数
    parse_args "$@"
    
    # 检查要求
    check_requirements
    
    # 如果使用域名，更新SERVER_URL
    if [ "$USE_DOMAIN" = true ] && [ -n "$DOMAIN_URL" ]; then
        log_info "使用域名进行测试: $DOMAIN_URL"
        SERVER_URL="$DOMAIN_URL"
    fi
    
    log_info "服务器URL: $SERVER_URL"
    log_info "测试查询: $TEST_QUERY"
    
    # 运行测试
    test_health || exit 1
    test_json_endpoint || exit 1
    test_metrics || exit 1
    test_sse_stream || exit 1
    test_error_handling
    test_performance
    
    log_success "所有测试完成！"
}

# 脚本入口
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    # 加载环境变量
    if [ -f ".env" ]; then
        log_info "加载 .env 文件..."
        export $(cat .env | grep -v '^#' | xargs)
    fi
    
    # 设置默认值
    SERVER_URL="${SERVER_URL:-http://localhost:4002}"
    DOMAIN_URL="${DOMAIN_URL:-}"
    TEST_QUERY="${TEST_QUERY:-最新的AI技术进展}"
    MAX_RESULTS="${MAX_RESULTS:-3}"
    USE_DOMAIN=false
    
    main "$@"
fi