"""
数据模型定义
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator

class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str = Field(..., description="搜索查询字符串", min_length=1, max_length=1000)
    max_results: int = Field(5, description="最大结果数量", ge=1, le=20)
    search_depth: str = Field("basic", description="搜索深度")
    include_answer: bool = Field(False, description="是否包含答案")
    include_raw_content: bool = Field(False, description="是否包含原始内容")
    include_images: bool = Field(False, description="是否包含图片")

class SearchResult(BaseModel):
    """搜索结果模型"""
    title: str = Field(..., description="结果标题")
    url: str = Field(..., description="结果URL")
    content: str = Field(..., description="结果内容")
    raw_content: Optional[str] = Field(None, description="原始内容")
    score: float = Field(0.0, description="结果评分")
    published_date: Optional[str] = Field(None, description="发布日期")

class SearchResponse(BaseModel):
    """搜索响应模型"""
    query: str = Field(..., description="原始查询")
    results: List[SearchResult] = Field(..., description="搜索结果")
    answer: Optional[str] = Field(None, description="生成的答案")
    images: List[Dict[str, Any]] = Field(default_factory=list, description="图片列表")
    response_time: float = Field(..., description="响应时间（秒）")

class SSEEvent(BaseModel):
    """SSE 事件模型"""
    event: str = Field(..., description="事件类型")
    data: Dict[str, Any] = Field(..., description="事件数据")
    id: Optional[str] = Field(None, description="事件ID")
    retry: Optional[int] = Field(None, description="重试时间")

class HealthResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="服务状态")
    version: str = Field(..., description="服务版本")
    timestamp: str = Field(..., description="检查时间")
    uptime: float = Field(..., description="运行时间（秒）")

class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    timestamp: float = Field(..., description="错误时间")

class MetricsResponse(BaseModel):
    """指标响应模型"""
    total_requests: int = Field(..., description="总请求数")
    successful_requests: int = Field(..., description="成功请求数")
    failed_requests: int = Field(..., description="失败请求数")
    average_response_time: float = Field(..., description="平均响应时间")
    active_connections: int = Field(..., description="活跃连接数")
    timestamp: str = Field(..., description="指标时间")