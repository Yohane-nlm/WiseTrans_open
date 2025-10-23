#!/bin/bash
# 启动脚本 - EPUB 翻译工具 Web 版

set -e

echo "==================================="
echo "  EPUB 翻译工具 - 启动脚本"
echo "==================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检测并使用当前 Python 环境（优先使用 conda 环境）
if command -v python &> /dev/null; then
    PYTHON_CMD="python"
    PIP_CMD="pip"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
    PIP_CMD="pip3"
else
    echo -e "${RED}错误: 未找到 Python${NC}"
    echo "请先安装 Python 3.8+"
    exit 1
fi

# 检测是否在 conda 环境中
if [ ! -z "$CONDA_DEFAULT_ENV" ]; then
    echo -e "${GREEN}✓${NC} 检测到 Conda 环境: $CONDA_DEFAULT_ENV"
fi

echo -e "${GREEN}✓${NC} Python 已安装: $($PYTHON_CMD --version)"
echo "   使用的 Python: $(which $PYTHON_CMD)"

# 检查 Node.js
if ! command -v node &> /dev/null; then
    echo -e "${RED}错误: 未找到 Node.js${NC}"
    echo "请先安装 Node.js 16+"
    exit 1
fi

echo -e "${GREEN}✓${NC} Node.js 已安装: $(node --version)"

# 检查并安装 Python 依赖
echo ""
echo "检查 Python 依赖..."
if ! $PYTHON_CMD -c "import fastapi" &> /dev/null; then
    echo -e "${YELLOW}正在安装 Python 依赖...${NC}"
    $PIP_CMD install -r requirements.txt
    $PYTHON_CMD -m spacy download en_core_web_sm
    echo -e "${GREEN}✓${NC} Python 依赖安装完成"
else
    echo -e "${GREEN}✓${NC} Python 依赖已安装"
fi

# 检查并安装前端依赖
echo ""
echo "检查前端依赖..."
if [ ! -d "frontend/node_modules" ]; then
    echo -e "${YELLOW}正在安装前端依赖...${NC}"
    cd frontend
    npm install
    cd ..
    echo -e "${GREEN}✓${NC} 前端依赖安装完成"
else
    echo -e "${GREEN}✓${NC} 前端依赖已安装"
fi

# 创建必要的目录
echo ""
echo "创建必要的目录..."
mkdir -p uploads outputs data
echo -e "${GREEN}✓${NC} 目录创建完成"
echo "  - uploads: 上传文件目录"
echo "  - outputs: 输出文件目录"
echo "  - data: 书籍数据目录（包含各书的 chroma_db、cache 等）"

# 检查配置文件
echo ""
if [ ! -f "config.json" ]; then
    echo -e "${YELLOW}警告: 未找到 config.json${NC}"
    echo "将使用默认配置，请根据需要编辑 config.json"
    if [ -f "config.json.example" ]; then
        cp config.json.example config.json
        echo -e "${GREEN}✓${NC} 已从示例创建 config.json"
    fi
else
    echo -e "${GREEN}✓${NC} 配置文件已存在"
fi

# 启动后端
echo ""
echo "==================================="
echo "启动后端服务..."
echo "==================================="
cd "$PWD"
PYTHONPATH=$PWD $PYTHON_CMD -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo -e "${GREEN}✓${NC} 后端服务已启动 (PID: $BACKEND_PID)"
echo "后端地址: http://localhost:8000"
echo "API 文档: http://localhost:8000/docs"

# 等待后端启动
echo "等待后端服务启动..."
sleep 5

# 启动前端
echo ""
echo "==================================="
echo "启动前端服务..."
echo "==================================="
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..
echo -e "${GREEN}✓${NC} 前端服务已启动 (PID: $FRONTEND_PID)"
echo "前端地址: http://localhost:3000"

# 保存 PID
echo "$BACKEND_PID" > .backend.pid
echo "$FRONTEND_PID" > .frontend.pid

echo ""
echo "==================================="
echo -e "${GREEN}启动完成！${NC}"
echo "==================================="
echo ""
echo "访问地址: http://localhost:3000"
echo ""
echo "停止服务: ./stop.sh 或按 Ctrl+C"
echo ""

# 等待用户中断
trap 'echo ""; echo "正在关闭服务..."; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; rm -f .backend.pid .frontend.pid; echo "服务已关闭"; exit 0' INT TERM

# 保持脚本运行
wait
