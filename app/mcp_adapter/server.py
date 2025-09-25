"""
MCP 适配层服务器模块
"""
import logging
import time
from typing import Dict, Any, Optional, List
from fastmcp import FastMCP
from .config import get_mcp_config, validate_mcp_config
from .tools import SearchTool, MCPToolRegistry
from ..services import TavilySearchService
from ..models import SearchRequest
from ..utils import sanitize_error_message

logger = logging.getLogger(__name__)


class MCPAdapterServer:
    """MCP 适配层服务器"""
    
    def __init__(self):
        self.config = get_mcp_config()
        self.search_service = TavilySearchService()
        self.tool_registry = MCPToolRegistry()
        self.start_time = time.time()
        
        # 创建 FastMCP 实例
        self.mcp = FastMCP(
            name=self.config.mcp_server_name,
            version=self.config.mcp_server_version
        )
        
        # 初始化工具
        self._initialize_tools()
        
        # 创建 HTTP 应用
        self.http_app = self.mcp.http_app(path=self.config.mcp_endpoint_path)
        
        logger.info(f"MCP 适配层服务器已初始化: {self.config.mcp_server_name} v{self.config.mcp_server_version}")
    
    def _initialize_tools(self):
        """初始化 MCP 工具"""
        try:
            # 注册搜索工具到工具注册表
            search_tool = SearchTool(self.search_service)
            self.tool_registry.register_tool(search_tool)
            
            # 使用 FastMCP 的装饰器语法注册工具
            @self.mcp.tool()
            async def search(
                query: str,
                max_results: int = 5,
                search_depth: str = "basic",
                include_raw_content: bool = False,
                include_domains: Optional[List[str]] = None,
                exclude_domains: Optional[List[str]] = None
            ) -> List[Dict[str, Any]]:
                """使用 Tavily API 进行智能搜索"""
                params = {
                    "query": query,
                    "max_results": max_results,
                    "search_depth": search_depth,
                    "include_raw_content": include_raw_content,
                    "include_domains": include_domains,
                    "exclude_domains": exclude_domains
                }
                return await search_tool.execute(params)
                
            logger.info("FastMCP 搜索工具已注册")
            
        except Exception as e:
            logger.error(f"工具初始化失败: {sanitize_error_message(e)}")
            raise
    
    def get_server_info(self) -> Dict[str, Any]:
        """获取服务器信息"""
        return {
            "name": self.config.mcp_server_name,
            "version": self.config.mcp_server_version,
            "description": self.config.mcp_server_description,
            "endpoint": self.config.mcp_endpoint_path,
            "uptime": time.time() - self.start_time,
            "tools_count": len(self.tool_registry.get_all_tools()),
            "capabilities": {
                "tools": True,
                "resources": False,
                "prompts": False,
                "logging": True,
                "streaming": self.config.mcp_enable_sse
            }
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        try:
            # 验证配置
            config_errors = validate_mcp_config()
            if config_errors:
                return {
                    "status": "unhealthy",
                    "message": f"配置验证失败: {', '.join(config_errors)}",
                    "uptime": time.time() - self.start_time
                }
            
            # 测试搜索服务
            test_request = SearchRequest(query="health_check", max_results=1)
            self.search_service.search(test_request)
            
            return {
                "status": "healthy",
                "message": "MCP 适配层运行正常",
                "uptime": time.time() - self.start_time,
                "tools": len(self.tool_registry.get_all_tools())
            }
            
        except Exception as e:
            logger.error(f"健康检查失败: {sanitize_error_message(e)}")
            return {
                "status": "unhealthy",
                "message": f"健康检查失败: {sanitize_error_message(e)}",
                "uptime": time.time() - self.start_time
            }
    
    def get_http_app(self):
        """获取 HTTP 应用实例"""
        return self.http_app
    
    def get_tool_definitions(self):
        """获取工具定义列表"""
        return self.tool_registry.get_tool_definitions()
    
    def call_tool(self, tool_name: str, params: Dict[str, Any]):
        """调用工具"""
        return self.tool_registry.call_tool(tool_name, params)


# 全局服务器实例
_mcp_server: Optional[MCPAdapterServer] = None


def get_mcp_server() -> MCPAdapterServer:
    """获取全局 MCP 服务器实例"""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = MCPAdapterServer()
    return _mcp_server


def create_mcp_server() -> MCPAdapterServer:
    """创建新的 MCP 服务器实例"""
    global _mcp_server
    _mcp_server = MCPAdapterServer()
    return _mcp_server


def reset_mcp_server():
    """重置 MCP 服务器实例"""
    global _mcp_server
    _mcp_server = None