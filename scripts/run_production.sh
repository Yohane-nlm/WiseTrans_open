#!/bin/bash

# =============================================================================
# Run Production Server (Backend Only)
# =============================================================================
# This script runs the backend server assuming frontend is already built
# Usage: ./scripts/run_production.sh
# =============================================================================

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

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

# Check if frontend is built
if [ ! -d "frontend/dist" ]; then
    echo -e "${RED}❌ Frontend not built!${NC}"
    echo -e "${YELLOW}Please run: npm run build (in frontend directory)${NC}"
    echo -e "${YELLOW}Or use: ./scripts/build_and_run.sh${NC}"
    exit 1
fi

echo -e "${BLUE}=====================================${NC}"
echo -e "${BLUE}  WiseTrans Production Server${NC}"
echo -e "${BLUE}=====================================${NC}"
echo ""
echo -e "${GREEN}✅ Frontend build found${NC}"
echo ""
echo -e "${GREEN}=====================================${NC}"
echo -e "${GREEN}  Server starting on:${NC}"
echo -e "${GREEN}  http://localhost:8000${NC}"
echo -e "${GREEN}=====================================${NC}"
echo ""
echo -e "Press ${YELLOW}Ctrl+C${NC} to stop the server"
echo ""

# Run with uvicorn
# Options:
#   --host 0.0.0.0: Listen on all network interfaces
#   --port 8000: Port number
#   --workers 4: Use 4 worker processes (uncomment for production)
$PYTHON_CMD -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000

# For production with multiple workers (better performance):
# $PYTHON_CMD -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --workers 4
