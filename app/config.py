"""
配置管理模块
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """应用配置"""
    
    # 基础配置
    app_name: str = "MCP SSE Server"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # 服务器配置
    host: str = "::"  # 支持 IPv4 和 IPv6 双栈
    port: int = 4002
    
    # API 密钥配置
    mcp_api_key: Optional[str] = None
    backend_api_key: Optional[str] = None
    tavily_api_key: Optional[str] = None
    
    # 后端服务配置
    backend_search_url: str = "https://api.tavily.com/search"
    backend_timeout: int = 30
    
    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # SSE 配置
    sse_keepalive_timeout: int = 15
    
    # 测试配置
    test_mode: bool = False
    sse_max_connections: int = 100
    
    # 测试脚本配置
    server_url: Optional[str] = None
    domain_url: Optional[str] = None
    test_query: Optional[str] = None
    max_results: Optional[int] = None
    
    class Config:
        env_file = ".env"
        env_prefix = ""
        case_sensitive = False

# 全局配置实例
settings = Settings()

# 验证必要的配置
def validate_config():
    """验证必要的配置项"""
    missing_configs = []
    
    if not settings.mcp_api_key:
        missing_configs.append("MCP_API_KEY")
    
    if missing_configs:
        raise ValueError(f"缺少必要的环境变量: {', '.join(missing_configs)}")
    
    return True