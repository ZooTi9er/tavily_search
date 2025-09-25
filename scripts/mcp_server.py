#!/usr/bin/env python3
"""
MCP 服务器启动脚本
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.mcp_adapter import MCPAdapterServer

def main():
    """主函数"""
    # 创建 MCP 服务器
    mcp_server = MCPAdapterServer()

    # 运行服务器
    mcp_server.mcp.run()

if __name__ == "__main__":
    main()