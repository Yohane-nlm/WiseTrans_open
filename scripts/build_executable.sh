#!/bin/bash

# =============================================================================
# Build Standalone Executable with PyInstaller
# =============================================================================
# This script builds the frontend and packages everything into a standalone
# executable using PyInstaller
# Usage: ./scripts/build_executable.sh
# =============================================================================

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}=====================================${NC}"
echo -e "${BLUE}  WiseTrans Executable Builder${NC}"
echo -e "${BLUE}=====================================${NC}"
echo ""

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# Step 1: Clean previous builds
echo -e "${YELLOW}[1/5] Cleaning previous builds...${NC}"
rm -rf dist build
rm -rf frontend/dist
echo -e "${GREEN}✅ Clean complete${NC}"
echo ""

# Step 2: Install/check frontend dependencies
echo -e "${YELLOW}[2/5] Installing frontend dependencies...${NC}"
cd frontend
if [ ! -d "node_modules" ]; then
    npm install
else
    echo "Dependencies already installed"
fi
echo -e "${GREEN}✅ Frontend dependencies ready${NC}"
echo ""

# Step 3: Build frontend
echo -e "${YELLOW}[3/5] Building frontend...${NC}"
npm run build
echo -e "${GREEN}✅ Frontend built successfully${NC}"
echo ""

# Step 4: Install PyInstaller
cd "$PROJECT_ROOT"
echo -e "${YELLOW}[4/5] Checking PyInstaller...${NC}"
if ! python3 -m pip show pyinstaller &> /dev/null; then
    echo "Installing PyInstaller..."
    python3 -m pip install pyinstaller
else
    echo "PyInstaller already installed"
fi
echo -e "${GREEN}✅ PyInstaller ready${NC}"
echo ""

# Step 5: Build executable
echo -e "${YELLOW}[5/5] Building executable with PyInstaller...${NC}"
echo "This may take a few minutes..."
echo ""

python3 -m PyInstaller WiseTrans.spec --clean

echo ""
echo -e "${GREEN}=====================================${NC}"
echo -e "${GREEN}  Build Complete! 🎉${NC}"
echo -e "${GREEN}=====================================${NC}"
echo ""
echo -e "Executable location: ${BLUE}$PROJECT_ROOT/dist/WiseTrans${NC}"
echo ""
echo -e "To run the executable:"
echo -e "  ${YELLOW}./dist/WiseTrans${NC}"
echo ""

# Show file size
if [ -f "dist/WiseTrans" ]; then
    FILE_SIZE=$(du -h dist/WiseTrans | cut -f1)
    echo -e "File size: ${BLUE}$FILE_SIZE${NC}"
fi
