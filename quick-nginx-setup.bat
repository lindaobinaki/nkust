@echo off
echo =====================================
echo 快速配置 Nginx (C:\nginx)
echo =====================================
echo.

REM 進入專案目錄
cd /d "f:\nkust"
echo 專案目錄: %CD%

REM 檢查 Nginx 安裝
if not exist "C:\nginx\nginx.exe" (
    echo 錯誤：C:\nginx\nginx.exe 不存在
    echo 請確認 Nginx 已正確安裝到 C:\nginx
    pause
    exit /b 1
)

echo 找到 Nginx: C:\nginx\nginx.exe

REM 停止現有 Nginx 進程
echo 停止現有 Nginx 進程...
taskkill /f /im nginx.exe >nul 2>&1

REM 選擇配置文件
set CONFIG_FILE=nginx-windows.conf
if exist "nginx-windows.conf" (
    set CONFIG_FILE=nginx-windows.conf
    echo 使用 Windows 優化配置: nginx-windows.conf
) else if exist "nginx-simple.conf" (
    set CONFIG_FILE=nginx-simple.conf
    echo 使用配置文件: nginx-simple.conf
) else if exist "nginx-dev.conf" (
    set CONFIG_FILE=nginx-dev.conf
    echo 使用配置文件: nginx-dev.conf
) else (
    echo 錯誤：找不到配置文件
    echo 請確保以下文件之一存在：nginx-windows.conf, nginx-simple.conf, nginx-dev.conf
    pause
    exit /b 1
)

REM 備份原配置
if exist "C:\nginx\conf\nginx.conf" (
    if not exist "C:\nginx\conf\nginx.conf.backup" (
        echo 備份原配置...
        copy "C:\nginx\conf\nginx.conf" "C:\nginx\conf\nginx.conf.backup" >nul 2>&1
    )
)

REM 複製新配置
echo 複製配置文件...
copy "%CONFIG_FILE%" "C:\nginx\conf\nginx.conf" >nul 2>&1
if %errorLevel% neq 0 (
    echo 錯誤：無法複製配置文件，請以管理員身份運行
    pause
    exit /b 1
)

echo 配置文件已複製 ✓

REM 測試配置
echo 測試配置...
cd /d "C:\nginx"
nginx.exe -t
if %errorLevel% neq 0 (
    echo 錯誤：配置測試失敗
    pause
    exit /b 1
)

echo 配置測試通過 ✓

REM 啟動 Nginx
echo 啟動 Nginx...
start "" nginx.exe

REM 等待啟動
echo 等待 Nginx 啟動...
timeout /t 3 >nul

REM 詳細檢查進程
echo 檢查 Nginx 進程...
tasklist | find "nginx.exe"
set NGINX_RUNNING=%errorLevel%

if %NGINX_RUNNING% equ 0 (
    echo.
    echo ✓ Nginx 啟動成功！
    echo.
    echo 進程列表：
    tasklist | find "nginx.exe"
    echo.
    echo 現在可以訪問：
    echo - http://localhost (前端)
    echo - http://localhost/api/ (API)
    echo - http://localhost/health (健康檢查)
    echo.
    echo 請繼續啟動後端和前端服務
    echo.
    echo 測試連接：
    echo 正在測試 80 端口連接...
    netstat -an | find ":80 " | find "LISTENING"
    if %errorLevel% equ 0 (
        echo ✓ 端口 80 正在監聽
    ) else (
        echo ⚠ 端口 80 可能未正確綁定
    )
) else (
    echo.
    echo ✗ Nginx 啟動失敗
    echo.
    echo 診斷信息：
    echo 1. 檢查端口占用：
    netstat -an | find ":80"
    echo.
    echo 2. 檢查錯誤日誌：
    if exist "C:\nginx\logs\error.log" (
        echo --- 錯誤日誌內容 ---
        type "C:\nginx\logs\error.log"
        echo --- 日誌結束 ---
    ) else (
        echo 錯誤日誌文件不存在
    )
    echo.
    echo 3. 嘗試手動啟動：
    echo    cd C:\nginx
    echo    nginx.exe
)

echo.
pause
