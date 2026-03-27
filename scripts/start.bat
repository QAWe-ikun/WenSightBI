@echo off
REM WenSightBI 启动脚本 (Windows)

echo 🚀 启动 WenSightBI...

REM 检查Docker是否安装
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker 未安装，请先安装 Docker Desktop
    exit /b 1
)

docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker Compose 未安装
    exit /b 1
)

REM 启动服务
echo 📦 启动 Docker 服务...
docker-compose up -d

REM 等待服务启动
echo ⏳ 等待服务启动...
timeout /t 10 /nobreak >nul

REM 检查服务状态
echo 🔍 检查服务状态...
docker-compose ps

echo.
echo ✅ WenSightBI 启动成功！
echo.
echo 📍 服务地址:
echo    - 前端: http://localhost:3000
echo    - 后端API: http://localhost:8000
echo    - API文档: http://localhost:8000/docs
echo    - PostgreSQL: localhost:5432
echo    - Redis: localhost:6379
echo    - ClickHouse: http://localhost:8123
echo.
echo 📝 测试账号:
echo    - admin / admin123 (IT人员)
echo    - manager / manager123 (中层管理)
echo    - analyst / analyst123 (数据分析师)
echo.
echo 🛑 停止服务: docker-compose down
echo 📋 查看日志: docker-compose logs -f

pause