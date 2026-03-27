#!/bin/bash

# WenSightBI 启动脚本

echo "🚀 启动 WenSightBI..."

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装，请先安装 Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose 未安装，请先安装 Docker Compose"
    exit 1
fi

# 启动服务
echo "📦 启动 Docker 服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "🔍 检查服务状态..."
docker-compose ps

echo ""
echo "✅ WenSightBI 启动成功！"
echo ""
echo "📍 服务地址:"
echo "   - 前端: http://localhost:3000"
echo "   - 后端API: http://localhost:8000"
echo "   - API文档: http://localhost:8000/docs"
echo "   - PostgreSQL: localhost:5432"
echo "   - Redis: localhost:6379"
echo "   - ClickHouse: http://localhost:8123"
echo ""
echo "📝 测试账号:"
echo "   - admin / admin123 (IT人员)"
echo "   - manager / manager123 (中层管理)"
echo "   - analyst / analyst123 (数据分析师)"
echo ""
echo "🛑 停止服务: docker-compose down"
echo "📋 查看日志: docker-compose logs -f"