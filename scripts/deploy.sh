#!/bin/bash

# MCP SSE Server 部署脚本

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

# 检查必要的环境变量
check_env_vars() {
    log_info "检查环境变量..."
    
    required_vars=("MCP_API_KEY" "BACKEND_API_KEY")
    missing_vars=()
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            missing_vars+=("$var")
        fi
    done
    
    if [ ${#missing_vars[@]} -ne 0 ]; then
        log_error "缺少必要的环境变量: ${missing_vars[*]}"
        log_error "请在 .env 文件中设置这些变量"
        exit 1
    fi
    
    log_success "环境变量检查通过"
}

# 构建和启动服务
deploy_services() {
    log_info "构建和启动服务..."
    
    # 停止现有服务
    log_info "停止现有服务..."
    docker-compose down
    
    # 构建镜像
    log_info "构建 Docker 镜像..."
    docker-compose build --no-cache
    
    # 启动服务
    log_info "启动服务..."
    docker-compose up -d
    
    # 等待服务启动
    log_info "等待服务启动..."
    sleep 10
    
    # 检查服务状态
    check_service_health
}

# 检查服务健康状态
check_service_health() {
    log_info "检查服务健康状态..."
    
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -f http://localhost:4002/health > /dev/null 2>&1; then
            log_success "服务运行正常"
            return 0
        fi
        
        log_warning "等待服务启动... (尝试 $attempt/$max_attempts)"
        sleep 2
        ((attempt++))
    done
    
    log_error "服务启动失败或健康检查失败"
    docker-compose logs mcp-server
    exit 1
}

# 运行测试
run_tests() {
    log_info "运行基本测试..."
    
    # 测试健康检查端点
    if curl -s http://localhost:4002/health | grep -q "healthy"; then
        log_success "健康检查测试通过"
    else
        log_error "健康检查测试失败"
        return 1
    fi
    
    # 测试搜索端点（需要 API key）
    log_info "测试搜索端点..."
    
    local test_response=$(curl -s -X POST http://localhost:4002/search/json \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $MCP_API_KEY" \
        -d '{"query":"test","max_results":1}' 2>/dev/null || echo "")
    
    if echo "$test_response" | grep -q "query"; then
        log_success "搜索端点测试通过"
    else
        log_warning "搜索端点测试失败（可能需要有效的 Tavily API key）"
    fi
}

# 显示服务状态
show_status() {
    log_info "服务状态:"
    docker-compose ps
    
    log_info "日志查看命令:"
    echo "  docker-compose logs -f mcp-server"
    echo "  docker-compose logs -f"
    
    log_info "服务管理命令:"
    echo "  docker-compose down    # 停止服务"
    echo "  docker-compose restart # 重启服务"
    echo "  docker-compose logs    # 查看日志"
}

# 主函数
main() {
    log_info "开始部署 MCP SSE Server..."
    
    # 检查依赖
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装或不在 PATH 中"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose 未安装或不在 PATH 中"
        exit 1
    fi
    
    # 检查环境变量
    check_env_vars
    
    # 部署服务
    deploy_services
    
    # 运行测试
    run_tests
    
    # 显示状态
    show_status
    
    log_success "部署完成！"
    log_info "服务访问地址: http://localhost:4002"
    log_info "API 文档: http://localhost:4002/docs"
}

# 脚本入口
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi