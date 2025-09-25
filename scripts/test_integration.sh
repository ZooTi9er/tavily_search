#!/bin/bash

# MCP SSE Server 集成测试脚本

set -e

# 加载环境变量
if [ -f ".env" ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 配置
SERVER_URL="http://localhost:4002"
MCP_API_KEY="${MCP_API_KEY:-}"
BACKEND_API_KEY="${BACKEND_API_KEY:-}"
TEST_RESULTS_DIR="test_results"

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

# 创建测试结果目录
setup_test_results() {
    mkdir -p "$TEST_RESULTS_DIR"
    log_info "测试结果将保存到: $TEST_RESULTS_DIR"
}

# 测试用例定义
declare -a test_cases=(
    "基本健康检查"
    "API 认证测试"
    "SSE 流测试"
    "JSON 端点测试"
    "错误处理测试"
    "并发请求测试"
    "大数据量测试"
    "超时处理测试"
)

# 运行单个测试用例
run_test_case() {
    local test_name="$1"
    local test_file="$TEST_RESULTS_DIR/${test_name// /_}.json"
    
    log_info "运行测试: $test_name"
    
    local start_time=$(date +%s)
    local test_result=1
    local error_message=""
    local response_data=""
    
    case "$test_name" in
        "基本健康检查")
            response_data=$(curl -s "$SERVER_URL/health" 2>/dev/null || echo "")
            if echo "$response_data" | grep -q "healthy"; then
                test_result=0
            else
                error_message="健康检查失败"
            fi
            ;;
            
        "API 认证测试")
            # 测试有效认证
            response_data=$(curl -s \
                -H "Authorization: Bearer $MCP_API_KEY" \
                "$SERVER_URL/metrics" 2>/dev/null || echo "")
            if echo "$response_data" | grep -q "total_requests"; then
                # 测试无效认证
                local invalid_response=$(curl -s \
                    -H "Authorization: Bearer invalid-key" \
                    "$SERVER_URL/metrics" 2>/dev/null || echo "")
                if echo "$invalid_response" | grep -q "Invalid API key"; then
                    test_result=0
                else
                    error_message="无效认证测试失败"
                fi
            else
                error_message="有效认证测试失败"
            fi
            ;;
            
        "SSE 流测试")
            local temp_file=$(mktemp)
            if timeout 30 curl -N \
                -H "Accept: text/event-stream" \
                -H "Authorization: Bearer $MCP_API_KEY" \
                -H "Content-Type: application/json" \
                -d '{"query":"SSE测试","max_results":3}' \
                "$SERVER_URL/search" > "$temp_file" 2>/dev/null; then
                
                if grep -q "complete" "$temp_file"; then
                    test_result=0
                    response_data=$(cat "$temp_file")
                else
                    error_message="SSE流不完整"
                fi
            else
                error_message="SSE请求超时或失败"
            fi
            rm -f "$temp_file"
            ;;
            
        "JSON 端点测试")
            response_data=$(curl -s \
                -H "Authorization: Bearer $MCP_API_KEY" \
                -H "Content-Type: application/json" \
                -d '{"query":"JSON测试","max_results":2}' \
                "$SERVER_URL/search/json" 2>/dev/null || echo "")
            if echo "$response_data" | grep -q "query"; then
                test_result=0
            else
                error_message="JSON端点测试失败"
            fi
            ;;
            
        "错误处理测试")
            # 测试各种错误情况
            local errors_passed=0
            local total_errors=3
            
            # 测试1: 缺少认证
            local response=$(curl -s \
                -d '{"query":"test"}' \
                "$SERVER_URL/search/json" 2>/dev/null || echo "")
            if echo "$response" | grep -q "Missing Authorization header"; then
                ((errors_passed++))
            fi
            
            # 测试2: 无效请求格式
            response=$(curl -s \
                -H "Authorization: Bearer $MCP_API_KEY" \
                -H "Content-Type: application/json" \
                -d 'invalid json' \
                "$SERVER_URL/search/json" 2>/dev/null || echo "")
            if echo "$response" | grep -q "error"; then
                ((errors_passed++))
            fi
            
            # 测试3: 空查询
            response=$(curl -s \
                -H "Authorization: Bearer $MCP_API_KEY" \
                -H "Content-Type: application/json" \
                -d '{"query":""}' \
                "$SERVER_URL/search/json" 2>/dev/null || echo "")
            if echo "$response" | grep -q "error"; then
                ((errors_passed++))
            fi
            
            if [ $errors_passed -eq $total_errors ]; then
                test_result=0
            else
                error_message="错误处理测试失败 ($errors_passed/$total_errors 通过)"
            fi
            ;;
            
        "并发请求测试")
            local concurrent_requests=10
            local success_count=0
            local pids=()
            
            for i in $(seq 1 $concurrent_requests); do
                {
                    local response=$(curl -s \
                        -H "Authorization: Bearer $MCP_API_KEY" \
                        -H "Content-Type: application/json" \
                        -d "{\"query\":\"并发测试$i\",\"max_results\":1}" \
                        "$SERVER_URL/search/json" 2>/dev/null || echo "")
                    if echo "$response" | grep -q "query"; then
                        echo "success" > "$TEST_RESULTS_DIR/concurrent_$i.tmp"
                    else
                        echo "failed" > "$TEST_RESULTS_DIR/concurrent_$i.tmp"
                    fi
                } &
                pids+=($!)
            done
            
            # 等待所有请求完成
            for pid in "${pids[@]}"; do
                wait $pid
            done
            
            # 统计结果
            for i in $(seq 1 $concurrent_requests); do
                if [ -f "$TEST_RESULTS_DIR/concurrent_$i.tmp" ]; then
                    if grep -q "success" "$TEST_RESULTS_DIR/concurrent_$i.tmp"; then
                        ((success_count++))
                    fi
                    rm -f "$TEST_RESULTS_DIR/concurrent_$i.tmp"
                fi
            done
            
            response_data="并发请求: $success_count/$concurrent_requests 成功"
            if [ $success_count -ge $((concurrent_requests * 8 / 10)) ]; then
                test_result=0
            else
                error_message="并发请求成功率过低"
            fi
            ;;
            
        "大数据量测试")
            response_data=$(curl -s \
                -H "Authorization: Bearer $MCP_API_KEY" \
                -H "Content-Type: application/json" \
                -d '{"query":"大数据量测试","max_results":10,"include_raw_content":true}' \
                "$SERVER_URL/search/json" 2>/dev/null || echo "")
            if echo "$response_data" | grep -q "query"; then
                local result_count=$(echo "$response_data" | grep -o '"title"' | wc -l)
                if [ $result_count -ge 5 ]; then
                    test_result=0
                else
                    error_message="返回结果数量不足: $result_count"
                fi
            else
                error_message="大数据量测试失败"
            fi
            ;;
            
        "超时处理测试")
            # 测试超时处理
            if timeout 5 curl -s \
                -H "Authorization: Bearer $MCP_API_KEY" \
                -H "Content-Type: application/json" \
                -d '{"query":"超时测试","max_results":1}' \
                "$SERVER_URL/search/json" > /dev/null 2>&1; then
                test_result=0
            else
                error_message="请求超时或失败"
            fi
            ;;
    esac
    
    local end_time=$(date +%s)
    local duration=$(echo "$end_time - $start_time" | bc -l)
    
    # 保存测试结果
    local escaped_response=$(echo "$response_data" | sed 's/"/\\"/g' | sed -e ':a' -e 'N' -e '$!ba' -e 's/\n/\\n/g')
    local response_json=$(echo "$response_data" | jq -R -s '.' 2>/dev/null || echo "\"$escaped_response\"")
    
    cat > "$test_file" << EOF
{
    "test_name": "$test_name",
    "start_time": $start_time,
    "end_time": $end_time,
    "duration": $duration,
    "result": $test_result,
    "error_message": "$error_message",
    "response_data": $response_json
}
EOF
    
    # 报告结果
    if [ $test_result -eq 0 ]; then
        log_success "✓ $test_name (${duration}s)"
    else
        log_error "✗ $test_name (${duration}s) - $error_message"
    fi
    
    return $test_result
}

# 生成测试报告
generate_test_report() {
    local report_file="$TEST_RESULTS_DIR/test_report.md"
    local total_tests=${#test_cases[@]}
    local passed_tests=0
    local failed_tests=0
    local total_duration=0
    
    log_info "生成测试报告..."
    
    # 统计测试结果
    for test_case in "${test_cases[@]}"; do
        local test_file="$TEST_RESULTS_DIR/${test_case// /_}.json"
        if [ -f "$test_file" ]; then
            # 使用更安全的 JSON 解析方式，处理可能的格式错误
            local result=$(python3 -c "
import json, sys
try:
    with open('$test_file', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(data.get('result', 1))
except:
    print(1)
" 2>/dev/null || echo "1")
            local duration=$(python3 -c "
import json, sys
try:
    with open('$test_file', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(data.get('duration', 0))
except:
    print(0)
" 2>/dev/null || echo "0")
            
            if [ "$result" = "0" ]; then
                ((passed_tests++))
            else
                ((failed_tests++))
            fi
            
            total_duration=$(echo "$total_duration + $duration" | bc -l 2>/dev/null || echo "0")
        fi
    done
    
    # 生成报告
    cat > "$report_file" << EOF
# MCP SSE Server 集成测试报告

**测试时间**: $(date)
**测试环境**: $SERVER_URL
**测试总结**: $passed_tests/$total_tests 通过

## 测试结果概览

- **总测试数**: $total_tests
- **通过测试**: $passed_tests
- **失败测试**: $failed_tests
- **通过率**: $(echo "scale=2; $passed_tests * 100 / $total_tests" | bc -l)%
- **总耗时**: $(echo "$total_duration" | bc -l) 秒

## 详细测试结果

EOF
    
    # 添加详细结果
    for test_case in "${test_cases[@]}"; do
        local test_file="$TEST_RESULTS_DIR/${test_case// /_}.json"
        if [ -f "$test_file" ]; then
            # 使用更安全的 JSON 解析方式，处理可能的格式错误
            local result=$(python3 -c "
import json, sys
try:
    with open('$test_file', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(data.get('result', 1))
except:
    print(1)
" 2>/dev/null || echo "1")
            local duration=$(python3 -c "
import json, sys
try:
    with open('$test_file', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(data.get('duration', 0))
except:
    print(0)
" 2>/dev/null || echo "0")
            local error_message=$(python3 -c "
import json, sys
try:
    with open('$test_file', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(data.get('error_message', ''))
except:
    print('')
" 2>/dev/null || echo "")
            
            local status=""
            if [ "$result" = "0" ]; then
                status="✅ 通过"
            else
                status="❌ 失败"
            fi
            
            cat >> "$report_file" << EOF
### $test_case

- **状态**: $status
- **耗时**: ${duration}s
EOF
            
            if [ "$result" != "0" ] && [ -n "$error_message" ]; then
                cat >> "$report_file" << EOF
- **错误**: $error_message
EOF
            fi
            
            cat >> "$report_file" << EOF

EOF
        fi
    done
    
    # 添加建议
    cat >> "$report_file" << EOF
## 建议和改进

EOF
    
    if [ $failed_tests -gt 0 ]; then
        cat >> "$report_file" << EOF
### 需要关注的问题

1. **失败的测试**: 请检查失败的测试用例并修复相关问题
2. **错误处理**: 确保所有错误情况都有适当的处理
3. **性能优化**: 如果测试耗时过长，考虑优化性能

EOF
    fi
    
    cat >> "$report_file" << EOF
### 后续步骤

1. **修复问题**: 解决所有失败的测试用例
2. **增加测试**: 考虑添加更多边界条件测试
3. **性能监控**: 在生产环境中监控性能指标
4. **日志优化**: 确保日志足够详细但不过于冗长

---
*报告生成时间: $(date)*
EOF
    
    log_success "测试报告已生成: $report_file"
}

# 主函数
main() {
    log_info "MCP SSE Server 集成测试开始..."
    log_info "服务器URL: $SERVER_URL"
    
    # 检查必要条件
    if [ -z "$MCP_API_KEY" ]; then
        log_error "请设置 MCP_API_KEY 环境变量"
        exit 1
    fi
    
    if ! command -v curl &> /dev/null; then
        log_error "curl 命令未找到"
        exit 1
    fi
    
    if ! command -v jq &> /dev/null; then
        log_error "jq 命令未找到，请安装: sudo apt-get install jq"
        exit 1
    fi
    
    # 设置测试环境
    setup_test_results
    
    # 运行所有测试
    local passed=0
    local failed=0
    
    for test_case in "${test_cases[@]}"; do
        if run_test_case "$test_case"; then
            ((passed++))
        else
            ((failed++))
        fi
    done
    
    # 生成报告
    generate_test_report
    
    # 输出总结
    log_info "测试完成!"
    log_info "通过: $passed, 失败: $failed"
    
    if [ $failed -eq 0 ]; then
        log_success "🎉 所有测试通过!"
        exit 0
    else
        log_error "❌ 有 $failed 个测试失败"
        exit 1
    fi
}

# 脚本入口
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi