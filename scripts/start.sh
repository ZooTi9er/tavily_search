#!/bin/bash
# 启动服务器脚本

# 加载环境变量
if [ -f ".env" ]; then
    echo "加载 .env 文件..."
    export $(cat .env | grep -v '^#' | xargs)
fi

# 启动服务器
echo "启动服务器..."
uvicorn app.main:app --host :: --port 4002 --reload