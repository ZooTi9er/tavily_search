"""
工具函数模块
"""
import json
import time
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional, AsyncGenerator
import httpx

logger = logging.getLogger(__name__)

def format_sse_event(data: Dict[str, Any], event: str = None, event_id: str = None) -> str:
    """
    格式化 SSE 事件
    
    Args:
        data: 事件数据
        event: 事件类型
        event_id: 事件ID
        
    Returns:
        格式化的 SSE 事件字符串
    """
    lines = []
    
    if event_id:
        lines.append(f"id: {event_id}")
    
    if event:
        lines.append(f"event: {event}")
    
    # 确保数据是 JSON 格式
    if isinstance(data, str):
        data_str = data
    else:
        data_str = json.dumps(data, ensure_ascii=False)
    
    lines.append(f"data: {data_str}")
    lines.append("")  # 空行结束事件
    
    return "\n".join(lines)

async def fetch_with_retry(
    client: httpx.AsyncClient,
    url: str,
    method: str = "GET",
    headers: Dict[str, str] = None,
    data: Dict[str, Any] = None,
    max_retries: int = 3,
    timeout: int = 30
) -> httpx.Response:
    """
    带重试的 HTTP 请求
    
    Args:
        client: HTTP 客户端
        url: 请求URL
        method: 请求方法
        headers: 请求头
        data: 请求数据
        max_retries: 最大重试次数
        timeout: 超时时间
        
    Returns:
        HTTP 响应
        
    Raises:
        httpx.HTTPError: 请求失败
    """
    last_error = None
    
    for attempt in range(max_retries + 1):
        try:
            if method.upper() == "GET":
                response = await client.get(url, headers=headers, timeout=timeout)
            elif method.upper() == "POST":
                response = await client.post(url, headers=headers, json=data, timeout=timeout)
            else:
                raise ValueError(f"不支持的 HTTP 方法: {method}")
            
            response.raise_for_status()
            return response
            
        except httpx.HTTPError as e:
            last_error = e
            if attempt < max_retries:
                wait_time = 2 ** attempt  # 指数退避
                logger.warning(f"请求失败，{wait_time}秒后重试 (尝试 {attempt + 1}/{max_retries + 1}): {e}")
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"请求失败，已达最大重试次数: {e}")
                raise
    
    raise last_error

def sanitize_error_message(error: Exception) -> str:
    """
    清理错误消息，避免敏感信息泄露
    
    Args:
        error: 异常对象
        
    Returns:
        清理后的错误消息
    """
    error_str = str(error)
    
    # 移除可能的敏感信息（如 API 密钥）
    sensitive_patterns = [
        r'api[_-]?key[=:\s]*\w+',
        r'token[=:\s]*\w+',
        r'secret[=:\s]*\w+',
        r'password[=:\s]*\w+',
    ]
    
    import re
    for pattern in sensitive_patterns:
        error_str = re.sub(pattern, '[REDACTED]', error_str, flags=re.IGNORECASE)
    
    return error_str

def get_timestamp() -> str:
    """
    获取当前时间戳字符串
    
    Returns:
        ISO 格式的时间戳
    """
    return datetime.now().isoformat()

def validate_url(url: str) -> bool:
    """
    验证 URL 格式
    
    Args:
        url: 要验证的 URL
        
    Returns:
        是否为有效的 URL
    """
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return all([parsed.scheme, parsed.netloc])
    except:
        return False

def truncate_text(text: str, max_length: int = 500) -> str:
    """
    截断文本到指定长度
    
    Args:
        text: 要截断的文本
        max_length: 最大长度
        
    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."

async def create_sse_stream(
    data_generator: AsyncGenerator[Dict[str, Any], None],
    event_type: str = "data",
    keepalive_interval: int = 15
) -> AsyncGenerator[str, None]:
    """
    创建 SSE 流生成器
    
    Args:
        data_generator: 数据生成器
        event_type: 事件类型
        keepalive_interval: 保活间隔（秒）
        
    Yields:
        格式化的 SSE 事件
    """
    last_data_time = time.time()
    
    async for data in data_generator:
        last_data_time = time.time()
        yield format_sse_event(data, event=event_type)
        await asyncio.sleep(0)  # 让出事件循环
    
    # 发送结束事件
    yield format_sse_event({"message": "Stream completed"}, event="done")

def calculate_response_time(start_time: float) -> float:
    """
    计算响应时间
    
    Args:
        start_time: 开始时间
        
    Returns:
        响应时间（秒）
    """
    return round(time.time() - start_time, 3)

def log_request_info(
    method: str,
    path: str,
    status_code: int,
    response_time: float,
    client_ip: str = None
):
    """
    记录请求信息
    
    Args:
        method: HTTP 方法
        path: 请求路径
        status_code: 状态码
        response_time: 响应时间
        client_ip: 客户端 IP
    """
    logger.info(
        f"{method} {path} - {status_code} - {response_time:.3f}s"
        + (f" - {client_ip}" if client_ip else "")
    )

class RateLimiter:
    """简单的速率限制器"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = []
    
    def is_allowed(self, client_id: str) -> bool:
        """
        检查是否允许请求
        
        Args:
            client_id: 客户端标识
            
        Returns:
            是否允许请求
        """
        now = time.time()
        
        # 清理过期的请求记录
        self.requests = [
            req for req in self.requests
            if req['timestamp'] > now - self.window_seconds
        ]
        
        # 检查客户端请求次数
        client_requests = [req for req in self.requests if req['client_id'] == client_id]
        
        if len(client_requests) >= self.max_requests:
            return False
        
        # 记录新请求
        self.requests.append({
            'client_id': client_id,
            'timestamp': now
        })
        
        return True

# 全局速率限制器实例
rate_limiter = RateLimiter()