"""
FastAPI 应用主入口
"""
import asyncio
import time
import logging
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Depends, Header
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from fastapi.exceptions import RequestValidationError

from .config import settings, validate_config
from .models import SearchRequest, HealthResponse, MetricsResponse, ErrorResponse
from .services import sse_service, health_service, metrics_service
from .utils import (
    format_sse_event,
    log_request_info,
    sanitize_error_message,
    rate_limiter
)
from .mcp_adapter.server import MCPAdapterServer
from typing import List, Dict, Any, Optional

# API Key 认证
api_key_header = APIKeyHeader(name="Authorization", auto_error=False)

async def get_api_key(api_key: str = Depends(api_key_header)):
    """验证 API Key"""
    if not settings.mcp_api_key:
        # 如果没有配置 API Key，则跳过验证
        return api_key
    
    if not api_key or not api_key.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication. Bearer token required."
        )
    
    token = api_key.split(" ")[1]
    if token != settings.mcp_api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API Key"
        )
    
    return token

# 配置日志
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(settings.log_file) if settings.log_file else logging.NullHandler()
    ]
)

logger = logging.getLogger(__name__)

# 创建 FastAPI 应用实例用于端点集成
fastapi_app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="MCP SSE Server for Tavily Search API"
)

# 创建 MCP 适配器服务器
mcp_server = MCPAdapterServer()

# 获取 FastMCP 应用作为根应用
app = mcp_server.http_app

# 将 FastAPI 端点集成到 FastMCP 应用
def integrate_fastapi_endpoints():
    """将 FastAPI 端点集成到 FastMCP 应用"""
    import time
    
    # FastMCP 应用本身就是 Starlette 应用，可以直接添加中间件和端点
    # 不需要获取 router.app，因为 app 已经是完整的 ASGI 应用
    
    # 添加 CORS 中间件到 FastMCP 应用
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 请求日志中间件
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """记录请求日志"""
        start_time = time.time()
        client_ip = request.client.host
        
        # 增加活跃连接数
        metrics_service.increment_active_connections()
        
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            # 记录请求信息
            log_request_info(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                response_time=process_time,
                client_ip=client_ip
            )
            
            # 记录指标
            success = 200 <= response.status_code < 400
            metrics_service.record_request(success, process_time)
            
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            logger.error(f"请求处理失败: {request.method} {request.url.path} - {sanitize_error_message(e)}")
            
            # 记录指标
            metrics_service.record_request(False, process_time)
            
            raise
        finally:
            # 减少活跃连接数
            metrics_service.decrement_active_connections()
    
    # 集成健康检查端点
    async def health_check(request):
        """健康检查端点"""
        try:
            health_data = await health_service.check_health()
            response_data = HealthResponse(
                status=health_data["status"],
                version=settings.app_version,
                timestamp=str(time.time()),
                uptime=health_data["uptime"]
            )
            return JSONResponse(content=response_data.dict())
        except Exception as e:
            logger.error(f"健康检查失败: {sanitize_error_message(e)}")
            return JSONResponse(
                status_code=500,
                content={"detail": "Health check failed"}
            )
    
    # 集成指标端点
    async def get_metrics(request):
        """获取服务指标"""
        metrics_data = metrics_service.get_metrics()
        response_data = MetricsResponse(
            total_requests=metrics_data["total_requests"],
            successful_requests=metrics_data["successful_requests"],
            failed_requests=metrics_data["failed_requests"],
            average_response_time=metrics_data["average_response_time"],
            active_connections=metrics_data["active_connections"],
            timestamp=str(time.time())
        )
        return JSONResponse(content=response_data.dict())
    
    # 集成搜索端点
    async def search(request):
        """搜索端点 - SSE 流式响应"""
        # 解析请求体
        try:
            body = await request.json()
            request_obj = SearchRequest(**body)
        except Exception as e:
            logger.error(f"搜索请求解析失败: {sanitize_error_message(e)}")
            return JSONResponse(
                status_code=422,
                content={"detail": "Invalid request format"}
            )
        
        # 检查速率限制
        client_ip = request.client.host if hasattr(request, 'client') else "unknown"
        if not rate_limiter.is_allowed(client_ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."}
            )
        
        logger.info(f"收到搜索请求: {request_obj.query} (max_results: {request_obj.max_results})")
        
        try:
            # 创建 SSE 流
            stream_generator = sse_service.create_search_stream(request_obj)
            
            return StreamingResponse(
                stream_generator,
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*",
                }
            )
            
        except Exception as e:
            logger.error(f"搜索请求处理失败: {sanitize_error_message(e)}")
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"}
            )
    
    # 集成 JSON 搜索端点
    async def search_json(request):
        """搜索端点 - JSON 响应（非流式）"""
        # 解析请求体
        try:
            body = await request.json()
            request_obj = SearchRequest(**body)
        except Exception as e:
            logger.error(f"JSON 搜索请求解析失败: {sanitize_error_message(e)}")
            return JSONResponse(
                status_code=422,
                content={"detail": "Invalid request format"}
            )
        
        # 检查速率限制
        client_ip = request.client.host if hasattr(request, 'client') else "unknown"
        if not rate_limiter.is_allowed(client_ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."}
            )
        
        logger.info(f"收到 JSON 搜索请求: {request_obj.query}")
        
        try:
            # 执行搜索
            search_response = await sse_service.search_service.search(request_obj)
            
            return JSONResponse(content=search_response.dict())
            
        except Exception as e:
            logger.error(f"JSON 搜索请求处理失败: {sanitize_error_message(e)}")
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"}
            )
    
    # 集成根路径端点
    async def root(request):
        """根路径"""
        response_data = {
            "service": settings.app_name,
            "version": settings.app_version,
            "description": "MCP SSE Server for Tavily Search API",
            "endpoints": {
                "health": "/health",
                "metrics": "/metrics",
                "search": "/search (SSE)",
                "search_json": "/search/json",
                "mcp": "/mcp (MCP Protocol)"
            }
        }
        return JSONResponse(content=response_data)
    
    # 集成异常处理器
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """HTTP 异常处理器"""
        logger.warning(f"HTTP 异常: {exc.status_code} - {exc.detail}")
        
        error_response = ErrorResponse(
            error="http_error",
            message=exc.detail,
            timestamp=time.time()
        )
        
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response.dict()
        )
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """请求验证异常处理器"""
        logger.warning(f"请求验证失败: {exc.errors()}")
        
        error_response = ErrorResponse(
            error="validation_error",
            message="Invalid request format",
            details={"errors": exc.errors()},
            timestamp=time.time()
        )
        
        return JSONResponse(
            status_code=422,
            content=error_response.dict()
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """通用异常处理器"""
        logger.error(f"未处理的异常: {sanitize_error_message(exc)}")
        
        error_response = ErrorResponse(
            error="internal_error",
            message="Internal server error",
            timestamp=time.time()
        )
        
        return JSONResponse(
            status_code=500,
            content=error_response.dict()
        )
    
    # 注册路由到 Starlette 应用
    from starlette.routing import Route
    
    # 添加 FastAPI 端点路由
    routes = [
        Route("/health", health_check, methods=["GET"]),
        Route("/metrics", get_metrics, methods=["GET"]),
        Route("/search", search, methods=["POST"]),
        Route("/search/json", search_json, methods=["POST"]),
        Route("/", root, methods=["GET"]),
    ]
    
    # 将路由添加到应用
    for route in routes:
        app.router.add_route(
            route.path,
            route.endpoint,
            methods=route.methods,
            name=route.name
        )

# 执行端点集成
integrate_fastapi_endpoints()



if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )