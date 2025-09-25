"""
业务逻辑服务模块
"""
import asyncio
import time
import logging
from typing import AsyncGenerator, Dict, Any, Optional
import httpx

from .config import settings
from .models import SearchRequest, SearchResult, SearchResponse
from .utils import fetch_with_retry, calculate_response_time, sanitize_error_message, create_sse_stream

logger = logging.getLogger(__name__)

class TavilySearchService:
    """Tavily 搜索服务"""
    
    def __init__(self):
        self.api_url = settings.backend_search_url
        self.api_key = settings.backend_api_key
        self.timeout = settings.backend_timeout
        
    async def search(self, request: SearchRequest) -> SearchResponse:
        """
        执行搜索请求
        
        Args:
            request: 搜索请求
            
        Returns:
            搜索响应
        """
        start_time = time.time()
        
        try:
            # 如果是测试模式，返回模拟数据
            if settings.test_mode:
                return await self._generate_mock_response(request)
            
            # 准备请求数据
            payload = {
                "query": request.query,
                "max_results": request.max_results,
                "search_depth": request.search_depth,
                "include_answer": request.include_answer,
                "include_raw_content": request.include_raw_content,
                "include_images": request.include_images
            }
            
            # 准备请求头
            headers = {
                "Content-Type": "application/json",
                "User-Agent": "MCP-SSE-Server/1.0.0"
            }
            
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            # 创建 HTTP 客户端
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await fetch_with_retry(
                    client=client,
                    url=self.api_url,
                    method="POST",
                    headers=headers,
                    data=payload
                )
                
                # 解析响应
                result_data = response.json()
                
                # 转换结果
                results = []
                for item in result_data.get("results", []):
                    result = SearchResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        content=item.get("content", ""),
                        raw_content=item.get("raw_content"),
                        score=item.get("score", 0.0),
                        published_date=item.get("published_date")
                    )
                    results.append(result)
                
                # 构建响应
                search_response = SearchResponse(
                    query=request.query,
                    results=results,
                    answer=result_data.get("answer"),
                    images=result_data.get("images", []),
                    response_time=calculate_response_time(start_time)
                )
                
                logger.info(f"搜索完成: {request.query} - 返回 {len(results)} 个结果")
                return search_response
                
        except Exception as e:
            logger.error(f"搜索失败: {request.query} - {sanitize_error_message(e)}")
            raise

    async def _generate_mock_response(self, request: SearchRequest) -> SearchResponse:
        """
        生成模拟搜索响应（用于测试模式）
        
        Args:
            request: 搜索请求
            
        Returns:
            模拟搜索响应
        """
        import random
        
        # 模拟搜索结果
        mock_results = []
        num_results = min(request.max_results, 5)  # 最多返回5个结果
        
        for i in range(num_results):
            mock_results.append(SearchResult(
                title=f"模拟搜索结果 {i+1}: {request.query}",
                url=f"https://example.com/result{i+1}",
                content=f"这是关于 '{request.query}' 的模拟搜索结果内容。包含相关的信息和详细信息。",
                raw_content=f"详细内容：这是关于 '{request.query}' 的完整原始内容，包含所有相关信息。",
                score=random.uniform(0.7, 0.95),
                published_date="2025-08-28"
            ))
        
        # 模拟答案
        mock_answer = f"基于搜索结果，'{request.query}' 的相关信息总结..."
        
        return SearchResponse(
            query=request.query,
            results=mock_results,
            answer=mock_answer if request.include_answer else None,
            response_time=random.uniform(0.5, 2.0),
            timestamp=time.time()
        )

class SSEService:
    """SSE 服务"""
    
    def __init__(self):
        self.search_service = TavilySearchService()
        
    async def stream_search_results(self, request: SearchRequest) -> AsyncGenerator[Dict[str, Any], None]:
        """
        流式传输搜索结果
        
        Args:
            request: 搜索请求
            
        Yields:
            流式事件数据
        """
        try:
            # 发送开始事件
            yield {
                "type": "start",
                "message": f"开始搜索: {request.query}",
                "timestamp": time.time()
            }
            
            # 执行搜索
            response = await self.search_service.search(request)
            
            # 发送结果事件
            for i, result in enumerate(response.results):
                yield {
                    "type": "result",
                    "result": result.dict(),
                    "index": i,
                    "total": len(response.results),
                    "timestamp": time.time()
                }
                
                # 添加小延迟以模拟流式效果
                await asyncio.sleep(0.1)
            
            # 如果有答案，发送答案事件
            if response.answer:
                yield {
                    "type": "answer",
                    "answer": response.answer,
                    "timestamp": time.time()
                }
            
            # 发送完成事件
            yield {
                "type": "complete",
                "message": "搜索完成",
                "total_results": len(response.results),
                "response_time": response.response_time,
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"流式搜索失败: {sanitize_error_message(e)}")
            
            # 发送错误事件
            yield {
                "type": "error",
                "error": "search_failed",
                "message": sanitize_error_message(e),
                "timestamp": time.time()
            }
    
    async def create_search_stream(self, request: SearchRequest) -> AsyncGenerator[str, None]:
        """
        创建搜索 SSE 流
        
        Args:
            request: 搜索请求
            
        Yields:
            格式化的 SSE 事件
        """
        data_generator = self.stream_search_results(request)
        
        # 使用 SSE 流包装器
        async for event in create_sse_stream(data_generator, event_type="search"):
            yield event

class HealthService:
    """健康检查服务"""
    
    def __init__(self):
        self.start_time = time.time()
        
    async def check_health(self) -> Dict[str, Any]:
        """
        执行健康检查
        
        Returns:
            健康检查结果
        """
        try:
            # 检查搜索服务
            search_service = TavilySearchService()
            test_request = SearchRequest(query="test", max_results=1)
            
            # 异步健康检查
            await search_service.search(test_request)
            
            return {
                "status": "healthy",
                "message": "All services are running normally",
                "uptime": time.time() - self.start_time,
                "timestamp": str(time.time())
            }
            
        except Exception as e:
            logger.error(f"健康检查失败: {sanitize_error_message(e)}")
            return {
                "status": "unhealthy",
                "message": f"Service check failed: {sanitize_error_message(e)}",
                "uptime": time.time() - self.start_time,
                "timestamp": str(time.time())
            }

class MetricsService:
    """指标服务"""
    
    def __init__(self):
        self.metrics = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "response_times": [],
            "active_connections": 0
        }
        self.start_time = time.time()
        
    def record_request(self, success: bool, response_time: float):
        """
        记录请求指标
        
        Args:
            success: 请求是否成功
            response_time: 响应时间
        """
        self.metrics["total_requests"] += 1
        
        if success:
            self.metrics["successful_requests"] += 1
        else:
            self.metrics["failed_requests"] += 1
        
        self.metrics["response_times"].append(response_time)
        
        # 保持最近 1000 次请求的响应时间
        if len(self.metrics["response_times"]) > 1000:
            self.metrics["response_times"] = self.metrics["response_times"][-1000:]
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        获取当前指标
        
        Returns:
            指标数据
        """
        response_times = self.metrics["response_times"]
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0
        
        return {
            "total_requests": self.metrics["total_requests"],
            "successful_requests": self.metrics["successful_requests"],
            "failed_requests": self.metrics["failed_requests"],
            "average_response_time": round(avg_response_time, 3),
            "active_connections": self.metrics["active_connections"],
            "uptime": time.time() - self.start_time,
            "timestamp": time.time()
        }
    
    def increment_active_connections(self):
        """增加活跃连接数"""
        self.metrics["active_connections"] += 1
    
    def decrement_active_connections(self):
        """减少活跃连接数"""
        self.metrics["active_connections"] = max(0, self.metrics["active_connections"] - 1)

# 全局服务实例
tavily_service = TavilySearchService()
sse_service = SSEService()
health_service = HealthService()
metrics_service = MetricsService()