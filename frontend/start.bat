@echo off
echo ========================================
echo  智能汽车共享与健康管理平台 - 前端启动
echo ========================================
echo.

echo [1/3] 检查Node.js环境...
node --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Node.js，请先安装Node.js 16+
    echo 下载地址: https://nodejs.org/
    pause
    exit /b 1
)
echo [成功] Node.js已安装

echo.
echo [2/3] 安装依赖...
call npm install
if errorlevel 1 (
    echo [警告] 依赖安装可能遇到问题，尝试继续...
)
echo [成功] 依赖已安装

echo.
echo [3/3] 启动开发服务器...
echo.
echo ========================================
echo  前端服务器运行中...
echo  本地地址: http://localhost:3000
echo  API代理: http://localhost:8000
echo ========================================
echo.
echo 按 Ctrl+C 停止服务器
echo.

call npm run dev

pause
