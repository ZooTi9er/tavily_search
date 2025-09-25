"""
MCP 适配层处理器模块
"""
import logging
import time
from typing import Dict, Any, List, Optional
from ..services import TavilySearchService, HealthService, MetricsService
from ..models import SearchRequest, HealthResponse, MetricsResponse
from .server import MCPAdapterServer
from .tools import MCPToolRegistry
from .config import get_mcp_config

logger = logging.getLogger(__name__)


class MCPRequestHandler:
    """MCP 请求处理器基类"""
    
    def __init__(self, server: MCPAdapterServer):
        self.server = server
        self.config = get_mcp_config()
        self.search_service = TavilySearchService()
        self.health_service = HealthService()
        self.metrics_service = MetricsService()
    
    async def handle_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 MCP 请求
        
        Args:
            method: 请求方法名
            params: 请求参数
            
        Returns:
            处理结果
        """
        try:
            logger.info(f"处理 MCP 请求: {method}")
            
            # 根据方法名路由到对应的处理器
            if method == "initialize":
                return await self.handle_initialize(params)
            elif method == "tools/list":
                return await self.handle_tools_list(params)
            elif method == "tools/call":
                return await self.handle_tools_call(params)
            elif method == "resources/list":
                return await self.handle_resources_list(params)
            elif method == "resources/read":
                return await self.handle_resources_read(params)
            elif method == "prompts/list":
                return await self.handle_prompts_list(params)
            elif method == "prompts/get":
                return await self.handle_prompts_get(params)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
        except Exception as e:
            logger.error(f"MCP 请求处理失败: {method} - {e}")
            return {
                "error": {
                    "code": -32603,
                    "message": "Internal error",
                    "data": str(e)
                }
            }
    
    async def handle_initialize(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 initialize 请求
        
        Args:
            params: 初始化参数
            
        Returns:
            服务器能力信息
        """
        try:
            logger.info("处理 MCP initialize 请求")
            
            # 获取协议版本
            protocol_version = params.get("protocolVersion", "2025-03-26")
            client_info = params.get("clientInfo", {})
            
            # 返回服务器能力
            capabilities = {
                "tools": {
                    "listChanged": True
                },
                "resources": {
                    "subscribe": False,
                    "listChanged": False
                },
                "prompts": {
                    "listChanged": False
                },
                "logging": {},
                "experimental": {}
            }
            
            server_info = {
                "name": self.config.mcp_server_name,
                "version": self.config.mcp_server_version,
                "protocolVersion": protocol_version
            }
            
            logger.info(f"MCP 服务器初始化完成: {server_info}")
            
            return {
                "protocolVersion": protocol_version,
                "capabilities": capabilities,
                "serverInfo": server_info
            }
            
        except Exception as e:
            logger.error(f"Initialize 请求处理失败: {e}")
            raise
    
    async def handle_tools_list(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 tools/list 请求
        
        Args:
            params: 列表参数
            
        Returns:
            可用工具列表
        """
        try:
            logger.info("处理 MCP tools/list 请求")
            
            # 获取所有工具定义
            tools = self.server.get_tool_definitions()
            
            logger.info(f"返回 {len(tools)} 个工具")
            
            return {
                "tools": tools
            }
            
        except Exception as e:
            logger.error(f"Tools list 请求处理失败: {e}")
            raise
    
    async def handle_tools_call(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 tools/call 请求
        
        Args:
            params: 调用参数
            
        Returns:
            工具调用结果
        """
        try:
            tool_name = params.get("name")
            tool_params = params.get("arguments", {})
            
            logger.info(f"处理 MCP tools/call 请求: {tool_name}")
            
            if not tool_name:
                raise ValueError("Tool name is required")
            
            # 调用工具
            result = await self.server.call_tool(tool_name, tool_params)
            
            logger.info(f"工具调用完成: {tool_name}")
            
            return {
                "content": [
                    {
                        "type": "text",
                        "text": str(result)
                    }
                ]
            }
            
        except Exception as e:
            logger.error(f"Tools call 请求处理失败: {e}")
            raise
    
    async def handle_resources_list(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 resources/list 请求
        
        Args:
            params: 列表参数
            
        Returns:
            可用资源列表
        """
        try:
            logger.info("处理 MCP resources/list 请求")
            
            # 当前不提供资源功能
            return {
                "resources": []
            }
            
        except Exception as e:
            logger.error(f"Resources list 请求处理失败: {e}")
            raise
    
    async def handle_resources_read(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 resources/read 请求
        
        Args:
            params: 读取参数
            
        Returns:
            资源内容
        """
        try:
            resource_uri = params.get("uri")
            
            logger.info(f"处理 MCP resources/read 请求: {resource_uri}")
            
            if not resource_uri:
                raise ValueError("Resource URI is required")
            
            # 当前不提供资源功能
            raise ValueError(f"Resource not found: {resource_uri}")
            
        except Exception as e:
            logger.error(f"Resources read 请求处理失败: {e}")
            raise
    
    async def handle_prompts_list(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 prompts/list 请求
        
        Args:
            params: 列表参数
            
        Returns:
            可用提示列表
        """
        try:
            logger.info("处理 MCP prompts/list 请求")
            
            # 当前不提供提示功能
            return {
                "prompts": []
            }
            
        except Exception as e:
            logger.error(f"Prompts list 请求处理失败: {e}")
            raise
    
    async def handle_prompts_get(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理 prompts/get 请求
        
        Args:
            params: 获取参数
            
        Returns:
            提示内容
        """
        try:
            prompt_name = params.get("name")
            
            logger.info(f"处理 MCP prompts/get 请求: {prompt_name}")
            
            if not prompt_name:
                raise ValueError("Prompt name is required")
            
            # 当前不提供提示功能
            raise ValueError(f"Prompt not found: {prompt_name}")
            
        except Exception as e:
            logger.error(f"Prompts get 请求处理失败: {e}")
            raise


class MCPHealthHandler:
    """MCP 健康检查处理器"""
    
    def __init__(self):
        self.health_service = HealthService()
        self.metrics_service = MetricsService()
    
    async def handle_health_check(self) -> Dict[str, Any]:
        """
        处理健康检查请求
        
        Returns:
            健康检查结果
        """
        try:
            logger.info("处理 MCP 健康检查请求")
            
            # 执行健康检查
            health_data = await self.health_service.check_health()
            
            return {
                "status": health_data["status"],
                "message": health_data.get("message", "Health check completed"),
                "uptime": health_data["uptime"],
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"健康检查失败: {e}")
            return {
                "status": "unhealthy",
                "message": f"Health check failed: {str(e)}",
                "timestamp": time.time()
            }
    
    async def handle_metrics(self) -> Dict[str, Any]:
        """
        处理指标请求
        
        Returns:
            服务指标数据
        """
        try:
            logger.info("处理 MCP 指标请求")
            
            # 获取指标数据
            metrics_data = self.metrics_service.get_metrics()
            
            return {
                "total_requests": metrics_data["total_requests"],
                "successful_requests": metrics_data["successful_requests"],
                "failed_requests": metrics_data["failed_requests"],
                "average_response_time": metrics_data["average_response_time"],
                "active_connections": metrics_data["active_connections"],
                "uptime": metrics_data["uptime"],
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"指标获取失败: {e}")
            return {
                "error": f"Failed to get metrics: {str(e)}",
                "timestamp": time.time()
            }


class MCPErrorHandler:
    """MCP 错误处理器"""
    
    @staticmethod
    def create_error_response(code: int, message: str, data: Any = None) -> Dict[str, Any]:
        """
        创建标准 MCP 错误响应
        
        Args:
            code: 错误代码
            message: 错误消息
            data: 错误数据
            
        Returns:
            错误响应
        """
        error_response = {
            "code": code,
            "message": message
        }
        
        if data is not None:
            error_response["data"] = data
        
        return {
            "error": error_response
        }
    
    @staticmethod
    def handle_validation_error(error: Exception) -> Dict[str, Any]:
        """
        处理验证错误
        
        Args:
            error: 验证错误
            
        Returns:
            错误响应
        """
        return MCPErrorHandler.create_error_response(
            code=-32602,
            message="Invalid params",
            data=str(error)
        )
    
    @staticmethod
    def handle_method_not_found(method: str) -> Dict[str, Any]:
        """
        处理方法未找到错误
        
        Args:
            method: 方法名
            
        Returns:
            错误响应
        """
        return MCPErrorHandler.create_error_response(
            code=-32601,
            message="Method not found",
            data=f"Method '{method}' not found"
        )
    
    @staticmethod
    def handle_internal_error(error: Exception) -> Dict[str, Any]:
        """
        处理内部错误
        
        Args:
            error: 内部错误
            
        Returns:
            错误响应
        """
        return MCPErrorHandler.create_error_response(
            code=-32603,
            message="Internal error",
            data=str(error)
        )


class MCPRequestValidator:
    """MCP 请求验证器"""
    
    @staticmethod
    def validate_initialize_request(params: Dict[str, Any]) -> bool:
        """
        验证 initialize 请求
        
        Args:
            params: 请求参数
            
        Returns:
            验证结果
        """
        required_fields = ["protocolVersion"]
        return all(field in params for field in required_fields)
    
    @staticmethod
    def validate_tools_call_request(params: Dict[str, Any]) -> bool:
        """
        验证 tools/call 请求
        
        Args:
            params: 请求参数
            
        Returns:
            验证结果
        """
        required_fields = ["name"]
        return all(field in params for field in required_fields)
    
    @staticmethod
    def validate_resources_read_request(params: Dict[str, Any]) -> bool:
        """
        验证 resources/read 请求
        
        Args:
            params: 请求参数
            
        Returns:
            验证结果
        """
        required_fields = ["uri"]
        return all(field in params for field in required_fields)
    
    @staticmethod
    def validate_prompts_get_request(params: Dict[str, Any]) -> bool:
        """
        验证 prompts/get 请求
        
        Args:
            params: 请求参数
            
        Returns:
            验证结果
        """
        required_fields = ["name"]
        return all(field in params for field in required_fields)