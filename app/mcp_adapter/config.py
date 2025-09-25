"""
MCP 适配层配置模块
"""
from pydantic_settings import BaseSettings
from typing import Optional, List
import os


class MCPAdapterConfig(BaseSettings):
    """MCP 适配层配置"""
    
    # MCP 服务器配置
    mcp_server_name: str = "tavily-search"
    mcp_server_version: str = "1.0.0"
    mcp_server_description: str = "AI-powered search service with Tavily API"
    
    # MCP 端点配置
    mcp_endpoint_path: str = "/mcp"
    mcp_enable_sse: bool = True
    mcp_enable_json_rpc: bool = True
    
    # 工具配置
    mcp_tool_prefix: str = "search_"
    mcp_max_results_default: int = 5
    mcp_max_results_limit: int = 10
    mcp_search_depth_default: str = "basic"
    mcp_search_depth_options: List[str] = ["basic", "advanced"]
    
    # 认证配置
    mcp_enable_auth: bool = True
    mcp_auth_header: str = "Authorization"
    mcp_auth_scheme: str = "Bearer"
    
    # CORS 配置
    mcp_cors_origins: List[str] = ["*"]
    mcp_cors_allow_credentials: bool = True
    mcp_cors_allow_methods: List[str] = ["*"]
    mcp_cors_allow_headers: List[str] = ["*"]
    
    # 流式配置
    mcp_stream_chunk_size: int = 1024
    mcp_stream_timeout: float = 30.0
    mcp_enable_heartbeat: bool = True
    mcp_heartbeat_interval: float = 15.0
    
    # 错误处理配置
    mcp_detailed_errors: bool = True
    mcp_error_logging: bool = True
    mcp_error_sanitize: bool = True
    
    # 性能配置
    mcp_max_concurrent_requests: int = 100
    mcp_request_timeout: float = 60.0
    mcp_enable_metrics: bool = True
    
    # 调试配置
    mcp_debug_mode: bool = False
    mcp_log_level: str = "INFO"
    mcp_log_requests: bool = True
    mcp_log_responses: bool = False
    
    class Config:
        env_prefix = "MCP_"
        case_sensitive = False
        env_file = ".env"
        extra = "ignore"


# 全局配置实例
mcp_config = MCPAdapterConfig()


def get_mcp_config() -> MCPAdapterConfig:
    """获取 MCP 配置实例"""
    return mcp_config


def validate_mcp_config() -> List[str]:
    """验证 MCP 配置"""
    errors = []
    
    # 验证搜索深度选项
    if mcp_config.mcp_search_depth_default not in mcp_config.mcp_search_depth_options:
        errors.append(f"Invalid search_depth_default: {mcp_config.mcp_search_depth_default}")
    
    # 验证最大结果数
    if not (1 <= mcp_config.mcp_max_results_default <= mcp_config.mcp_max_results_limit):
        errors.append(f"max_results_default must be between 1 and {mcp_config.mcp_max_results_limit}")
    
    # 验证超时配置
    if mcp_config.mcp_stream_timeout <= 0:
        errors.append("stream_timeout must be positive")
    
    if mcp_config.mcp_request_timeout <= 0:
        errors.append("request_timeout must be positive")
    
    # 验证并发数
    if mcp_config.mcp_max_concurrent_requests <= 0:
        errors.append("max_concurrent_requests must be positive")
    
    # 验证心跳间隔
    if mcp_config.mcp_heartbeat_interval <= 0:
        errors.append("heartbeat_interval must be positive")
    
    return errors