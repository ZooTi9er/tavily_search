#!/usr/bin/env python3
"""
MCP SSE Server 主入口
"""
import uvicorn
from app.main import app

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=4002,
        reload=False,
        log_level="info"
    )