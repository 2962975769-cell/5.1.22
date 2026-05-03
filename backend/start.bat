@echo off
echo ========================================
echo  智能汽车共享与健康管理平台 - 后端启动
echo ========================================
echo.

echo [1/4] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.10+
    pause
    exit /b 1
)
echo [成功] Python已安装

echo.
echo [2/4] 创建虚拟环境...
if not exist venv (
    python -m venv venv
    echo [成功] 虚拟环境已创建
) else (
    echo [信息] 虚拟环境已存在
)

echo.
echo [3/4] 激活虚拟环境并安装依赖...
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
echo [成功] 依赖已安装

echo.
echo [4/4] 启动Django服务器...
echo.
echo ========================================
echo  服务器运行中...
echo  本地地址: http://localhost:8000
echo  API文档: http://localhost:8000/api/
echo  管理后台: http://localhost:8000/admin/
echo ========================================
echo.
echo 按 Ctrl+C 停止服务器
echo.

python manage.py runserver 0.0.0.0:8000

pause
