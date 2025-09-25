#!/usr/bin/env python3
"""
MCP 服务器测试脚本
"""

import asyncio
import json
import logging
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config import Settings
from app.mcp_adapter import MCPAdapterServer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

async def test_mcp_server():
    """测试 MCP 服务器"""
    try:
        # 创建 MCP 服务器
        mcp_server = MCPAdapterServer()
        logger.info("✅ MCP 服务器创建成功")
        
        # 测试搜索工具
        logger.info("🔍 测试搜索工具...")
        from app.models import SearchRequest
        search_request = SearchRequest(
            query="Python programming",
            max_results=3
        )
        search_results = await mcp_server.search_service.search(search_request)
        logger.info(f"✅ 搜索测试成功，返回 {len(search_results.results)} 个结果")
        
        logger.info("🎉 所有 MCP 服务器测试通过！")
        return True
        
    except Exception as e:
        logger.error(f"❌ MCP 服务器测试失败: {e}")
        return False

async def test_mcp_protocol():
    """测试 MCP 协议消息"""
    try:
        # 创建 MCP 适配器服务器
        mcp_server = MCPAdapterServer()
        
        # 测试工具列表功能
        logger.info("📋 测试工具列表功能...")
        tools = mcp_server.get_tool_definitions()
        logger.info(f"✅ 工具列表测试成功，发现 {len(tools)} 个工具")
        
        # 测试搜索工具调用
        logger.info("🔧 测试搜索工具调用...")
        from app.models import SearchRequest
        search_request = SearchRequest(
            query="test query",
            max_results=2
        )
        
        # 通过工具注册表调用工具
        result = await mcp_server.tool_registry.call_tool("search", {
            "query": "test query",
            "max_results": 2
        })
        logger.info("✅ 搜索工具调用测试成功")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ MCP 协议测试失败: {e}")
        return False

async def main():
    """主函数"""
    logger.info("🚀 开始 MCP 服务器测试...")
    
    # 测试基本功能
    if not await test_mcp_server():
        logger.error("❌ 基本功能测试失败")
        return False
    
    # 测试协议功能
    if not await test_mcp_protocol():
        logger.error("❌ 协议功能测试失败")
        return False
    
    logger.info("🎉 所有测试通过！MCP 服务器配置成功！")
    return True

if __name__ == "__main__":
    # 加载环境变量
    if os.path.exists(".env"):
        logger.info("加载 .env 文件...")
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    key, value = line.split("=", 1)
                    os.environ[key] = value
    
    # 运行测试
    success = asyncio.run(main())
    sys.exit(0 if success else 1)