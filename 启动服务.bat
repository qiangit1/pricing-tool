@echo off
chcp 65001 >nul
echo ============================================
echo   📋 每日报价存档 - 服务器模式
echo ============================================
echo.
echo  [1] 启动服务（电脑+局域网使用）
echo  [2] 启动服务 + Ngrok 隧道（手机在外也能用）
echo.
choice /c 12 /n /m "请选择 [1/2]: "
if errorlevel 2 goto ngrok
if errorlevel 1 goto normal

:normal
echo.
echo 启动 Flask 服务器...
start http://localhost:8000
python server.py
pause
exit /b

:ngrok
echo.
echo 启动 Flask 服务器，同时打开 Ngrok...
start http://localhost:8000
start ngrok http 8000
python server.py
pause
exit /b
