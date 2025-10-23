#!/bin/bash
# 依赖检查和修复脚本

echo "======================================"
echo "EPUB 翻译项目 - 依赖修复工具"
echo "======================================"
echo ""

# 检查是否在项目根目录
if [ ! -f "config.json.example" ]; then
    echo "❌ 错误：请在项目根目录运行此脚本"
    exit 1
fi

echo "🧹 清理所有 Python 缓存文件..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
find . -type f -name "*.pyc" -delete 2>/dev/null
echo "✅ 缓存清理完成"
echo ""

echo "🔍 运行依赖检查..."
python scripts/check_imports.py

exit_code=$?

if [ $exit_code -eq 0 ]; then
    echo ""
    echo "======================================"
    echo "✅ 所有依赖检查通过！"
    echo "======================================"
else
    echo ""
    echo "======================================"
    echo "❌ 发现依赖问题，请查看详细信息"
    echo "======================================"
fi

exit $exit_code
