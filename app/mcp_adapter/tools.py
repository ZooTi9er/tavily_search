"""
MCP 适配层工具模块
"""
import logging
from typing import Dict, Any, List, Optional, Callable
from abc import ABC, abstractmethod
from ..services import TavilySearchService
from ..models import SearchRequest
from ..utils import sanitize_error_message

logger = logging.getLogger(__name__)


class MCPTool(ABC):
    """MCP 工具基类"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.search_service = TavilySearchService()
    
    @abstractmethod
    def get_input_schema(self) -> Dict[str, Any]:
        """获取工具输入参数的 JSON Schema"""
        pass
    
    @abstractmethod
    def get_output_schema(self) -> Dict[str, Any]:
        """获取工具输出结果的 JSON Schema"""
        pass
    
    @abstractmethod
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行工具功能"""
        pass
    
    def get_tool_definition(self) -> Dict[str, Any]:
        """获取工具定义"""
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.get_input_schema(),
            "outputSchema": self.get_output_schema()
        }


class SearchTool(MCPTool):
    """搜索工具"""
    
    def __init__(self, search_service: TavilySearchService):
        super().__init__(
            name="search",
            description="使用 Tavily API 进行智能搜索"
        )
        self.search_service = search_service
    
    def get_input_schema(self) -> Dict[str, Any]:
        """获取搜索工具的输入参数 Schema"""
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索查询字符串"
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "default": 5,
                    "description": "最大返回结果数量"
                },
                "search_depth": {
                    "type": "string",
                    "enum": ["basic", "advanced"],
                    "default": "basic",
                    "description": "搜索深度"
                },
                "include_raw_content": {
                    "type": "boolean",
                    "default": False,
                    "description": "是否包含原始内容"
                },
                "include_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "包含的域名列表"
                },
                "exclude_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "排除的域名列表"
                }
            },
            "required": ["query"]
        }
    
    def get_output_schema(self) -> Dict[str, Any]:
        """获取搜索工具的输出结果 Schema"""
        return {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "结果标题"
                    },
                    "url": {
                        "type": "string",
                        "description": "结果URL"
                    },
                    "content": {
                        "type": "string",
                        "description": "结果内容摘要"
                    },
                    "score": {
                        "type": "number",
                        "description": "相关性评分"
                    },
                    "published_date": {
                        "type": "string",
                        "description": "发布日期"
                    },
                    "source": {
                        "type": "string",
                        "description": "来源类型"
                    }
                }
            }
        }
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行搜索功能"""
        try:
            # 提取参数
            query = params.get("query", "")
            max_results = params.get("max_results", 5)
            search_depth = params.get("search_depth", "basic")
            include_raw_content = params.get("include_raw_content", False)
            include_domains = params.get("include_domains", None)
            exclude_domains = params.get("exclude_domains", None)
            
            logger.info(f"搜索工具执行: {query}, max_results: {max_results}")
            
            # 创建搜索请求
            search_request = SearchRequest(
                query=query,
                max_results=max_results,
                search_depth=search_depth,
                include_raw_content=include_raw_content
            )
            
            # 执行搜索
            response = await self.search_service.search(search_request)
            results = response.results
            
            # 格式化结果
            formatted_results = []
            for result in results:
                formatted_result = {
                    "title": result.title,
                    "url": result.url,
                    "content": result.content,
                    "score": result.score,
                    "published_date": result.published_date,
                    "source": "web"
                }
                formatted_results.append(formatted_result)
            
            logger.info(f"搜索工具完成: {len(formatted_results)} 个结果")
            return formatted_results
            
        except Exception as e:
            logger.error(f"搜索工具执行失败: {sanitize_error_message(e)}")
            raise RuntimeError(f"Search failed: {str(e)}")
    
    def get_tool_func(self) -> Callable:
        """获取 FastMCP 工具函数"""
        async def search_func(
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
            return await self.execute(params)
        
        search_func.__name__ = self.name
        search_func.__doc__ = self.description
        
        return search_func


class MCPToolRegistry:
    """MCP 工具注册表"""
    
    def __init__(self):
        self.tools: Dict[str, MCPTool] = {}
        self.tool_functions: List[Callable] = []
    
    def register_tool(self, tool: MCPTool):
        """注册工具"""
        self.tools[tool.name] = tool
        self.tool_functions.append(tool.get_tool_func())
        logger.info(f"注册 MCP 工具: {tool.name}")
    
    def unregister_tool(self, name: str):
        """注销工具"""
        if name in self.tools:
            tool = self.tools[name]
            self.tools.pop(name)
            # 从函数列表中移除
            self.tool_functions = [f for f in self.tool_functions if f.__name__ != name]
            logger.info(f"注销 MCP 工具: {name}")
    
    def get_tool(self, name: str) -> Optional[MCPTool]:
        """获取工具"""
        return self.tools.get(name)
    
    def get_all_tools(self) -> List[MCPTool]:
        """获取所有工具"""
        return list(self.tools.values())
    
    def get_tool_functions(self) -> List[Callable]:
        """获取所有工具函数"""
        return self.tool_functions.copy()
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """获取所有工具定义"""
        return [tool.get_tool_definition() for tool in self.tools.values()]
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """列出可用工具（MCP 协议格式）"""
        return self.get_tool_definitions()
    
    async def call_tool(self, name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool not found: {name}")
        
        return await tool.execute(params)
    
    def has_tool(self, name: str) -> bool:
        """检查是否存在指定工具"""
        return name in self.tools
    
    def clear(self):
        """清空所有工具"""
        self.tools.clear()
        self.tool_functions.clear()
        logger.info("清空所有 MCP 工具")


# 预定义的工具工厂
class ToolFactory:
    """工具工厂类"""
    
    @staticmethod
    def create_search_tool(search_service: TavilySearchService) -> SearchTool:
        """创建搜索工具"""
        return SearchTool(search_service)
    
    @staticmethod
    def create_default_tools(search_service: TavilySearchService) -> List[MCPTool]:
        """创建默认工具集"""
        return [
            ToolFactory.create_search_tool(search_service)
        ]
    
    @staticmethod
    def register_default_tools(registry: MCPToolRegistry, search_service: TavilySearchService):
        """注册默认工具集"""
        for tool in ToolFactory.create_default_tools(search_service):
            registry.register_tool(tool)