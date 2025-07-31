@echo off
echo =====================================
echo 停止 Nginx 反向代理服務
echo =====================================
echo.

REM 檢查是否以管理員身份運行
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo 錯誤：請以管理員身份運行此腳本
    pause
    exit /b 1
)

echo 正在停止 Nginx 服務...

REM 優雅地停止 Nginx
nginx -s quit >nul 2>&1

REM 等待進程結束
timeout /t 3 >nul

REM 強制停止任何剩餘的 Nginx 進程
taskkill /f /im nginx.exe >nul 2>&1

REM 檢查是否已停止
tasklist | find "nginx.exe" >nul
if %errorLevel% neq 0 (
    echo ✓ Nginx 已成功停止
) else (
    echo ⚠ 可能仍有 Nginx 進程在運行
    echo 請手動檢查任務管理器
)

echo.
pause
