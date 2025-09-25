"""
MCP 服务器实现
"""

from fastmcp import FastMCP
from app.config import Settings
from app.services import TavilySearchService
from app.models import SearchRequest
from typing import List, Dict, Any, Optional
import structlog

logger = structlog.get_logger(__name__)


class MCPServer:
    """MCP 服务器实现"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.search_service = TavilySearchService()
        self.mcp = FastMCP(
            name="tavily-search",
            version="1.0.0"
        )
        self._setup_tools()
        
    def _setup_tools(self):
        """设置 MCP 工具"""
        
        @self.mcp.tool()
        async def search(
            query: str,
            max_results: int = 5,
            search_depth: str = "basic",
            include_raw_content: bool = False,
            include_domains: Optional[List[str]] = None,
            exclude_domains: Optional[List[str]] = None
        ) -> List[Dict[str, Any]]:
            """
            使用 Tavily API 进行智能搜索
            
            Args:
                query: 搜索查询字符串
                max_results: 最大返回结果数量 (1-10)
                search_depth: 搜索深度 ("basic" 或 "advanced")
                include_raw_content: 是否包含原始内容
                include_domains: 包含的域名列表
                exclude_domains: 排除的域名列表
                
            Returns:
                搜索结果列表，每个结果包含标题、URL、内容和评分
            """
            try:
                logger.info("MCP search request", query=query, max_results=max_results)
                
                # 创建搜索请求
                search_request = SearchRequest(
                    query=query,
                    max_results=max_results,
                    search_depth=search_depth,
                    include_raw_content=include_raw_content
                )
                
                # 调用搜索服务
                response = await self.search_service.search(search_request)
                results = response.results
                
                # 格式化结果为 MCP 兼容格式
                formatted_results = []
                for result in results:
                    formatted_result = {
                        "title": result.get("title", ""),
                        "url": result.get("url", ""),
                        "content": result.get("content", ""),
                        "score": result.get("score", 0.0),
                        "published_date": result.get("published_date"),
                        "source": result.get("source", "web")
                    }
                    formatted_results.append(formatted_result)
                
                logger.info("MCP search completed", results_count=len(formatted_results))
                return formatted_results
                
            except Exception as e:
                logger.error("MCP search failed", error=str(e))
                raise RuntimeError(f"Search failed: {str(e)}")
        
      
    def get_app(self):
        """获取 FastAPI 应用实例"""
        return self.mcp.http_app()