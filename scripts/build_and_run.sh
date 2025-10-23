#!/bin/bash

# =============================================================================
# Build and Run Production Server
# =============================================================================
# This script builds the frontend and runs the backend with static file hosting
# Usage: ./scripts/build_and_run.sh
# =============================================================================

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}=====================================${NC}"
echo -e "${BLUE}  WiseTrans Production Build${NC}"
echo -e "${BLUE}=====================================${NC}"
echo ""

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# Step 1: Build Frontend
echo -e "${YELLOW}[1/3] Building frontend...${NC}"
cd frontend
npm run build
echo -e "${GREEN}✅ Frontend built successfully${NC}"
echo ""

# Step 2: Check Python environment
cd "$PROJECT_ROOT"
echo -e "${YELLOW}[2/3] Checking Python environment...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python3 not found${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Python environment ready${NC}"
echo ""

# Step 3: Run backend server
echo -e "${YELLOW}[3/3] Starting production server...${NC}"
echo ""
echo -e "${GREEN}=====================================${NC}"
echo -e "${GREEN}  Server starting on:${NC}"
echo -e "${GREEN}  http://localhost:8000${NC}"
echo -e "${GREEN}=====================================${NC}"
echo ""
echo -e "Press ${YELLOW}Ctrl+C${NC} to stop the server"
echo ""

# Run with uvicorn (production server)
# Add --workers 4 for multi-process in real production
python3 -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000
