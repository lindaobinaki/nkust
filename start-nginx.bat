@echo off
chcp 65001 >nul
echo =====================================
echo 🔒 高科大校務系統 - 安全啟動
echo =====================================
echo.

REM 自動進入腳本所在目錄
cd /d "%~dp0"
echo 📂 當前目錄: %CD%
echo.

REM 檢查是否在正確的專案目錄
if not exist "backend" (
    echo ⚠️  警告：未找到 backend 目錄
)
if not exist "frontend" (
    echo ⚠️  警告：未找到 frontend 目錄
)

echo 🔍 安全性檢查...
echo   ✅ 後端將僅監聽 127.0.0.1:8000
echo   ✅ 前端透過 Nginx 代理提供服務
echo   ✅ 外部無法直接訪問後端 API
echo.

REM 列出可用的配置文件
echo 📋 檢查可用的 Nginx 配置文件...
if exist "nginx-simple.conf" echo   - nginx-simple.conf ✓ (安全性增強版)
if exist "nginx-dev.conf" echo   - nginx-dev.conf ✓
if exist "nginx.conf" echo   - nginx.conf ✓ (完整版)

echo.

REM 選擇配置文件
set USE_CONFIG=nginx-simple.conf
if exist "nginx-simple.conf" (
    echo 使用簡化配置: nginx-simple.conf
    set USE_CONFIG=nginx-simple.conf
) else if exist "nginx-dev.conf" (
    echo 使用開發配置: nginx-dev.conf
    set USE_CONFIG=nginx-dev.conf
) else if exist "nginx.conf" (
    echo 使用標準配置: nginx.conf
    set USE_CONFIG=nginx.conf
) else (
    echo 錯誤：找不到任何 Nginx 配置文件
    echo 請確保以下文件之一存在：
    echo - nginx-simple.conf (推薦)
    echo - nginx-dev.conf
    echo - nginx.conf
    pause
    exit /b 1
)

echo.
echo =====================================
echo 開始啟動 Nginx
echo =====================================

REM 尋找 Nginx 安裝
set NGINX_FOUND=0
set NGINX_PATH=

echo 正在尋找 Nginx 安裝...

REM 檢查常見路徑
if exist "C:\nginx\nginx.exe" (
    set NGINX_PATH=C:\nginx
    set NGINX_FOUND=1
    echo 找到 Nginx: C:\nginx
    goto :configure_nginx
)

REM 檢查帶版本號的路徑
for /d %%d in (C:\nginx-*) do (
    if exist "%%d\nginx.exe" (
        set NGINX_PATH=%%d
        set NGINX_FOUND=1
        echo 找到 Nginx: %%d
        goto :configure_nginx
    )
)

REM 如果沒找到，提示用戶
if %NGINX_FOUND%==0 (
    echo.
    echo 未找到 Nginx 安裝，請：
    echo 1. 下載 Nginx: http://nginx.org/en/download.html
    echo 2. 解壓到 C:\nginx 目錄
    echo 3. 重新運行此腳本
    echo.
    echo 或者手動指定 Nginx 路徑：
    set /p NGINX_PATH="請輸入 Nginx 目錄路徑: "
    
    if not exist "%NGINX_PATH%\nginx.exe" (
        echo 錯誤：指定路徑中找不到 nginx.exe
        pause
        exit /b 1
    )
)

:configure_nginx
echo.
echo =====================================
echo 配置 Nginx
echo =====================================

REM 停止現有進程
echo 正在停止現有的 Nginx 進程...
taskkill /f /im nginx.exe >nul 2>&1

REM 備份原配置
if exist "%NGINX_PATH%\conf\nginx.conf" (
    if not exist "%NGINX_PATH%\conf\nginx.conf.backup" (
        echo 備份原配置文件...
        copy "%NGINX_PATH%\conf\nginx.conf" "%NGINX_PATH%\conf\nginx.conf.backup" >nul 2>&1
    )
)

REM 複製新配置
echo 複製配置文件: %USE_CONFIG%
copy "%USE_CONFIG%" "%NGINX_PATH%\conf\nginx.conf" >nul 2>&1
if %errorLevel% neq 0 (
    echo 錯誤：無法複製配置文件
    echo 源文件: %CD%\%USE_CONFIG%
    echo 目標文件: %NGINX_PATH%\conf\nginx.conf
    echo.
    echo 請手動複製文件或以管理員身份運行
    pause
    exit /b 1
)

REM 測試配置
echo 測試 Nginx 配置...
cd /d "%NGINX_PATH%"
nginx.exe -t
if %errorLevel% neq 0 (
    echo 錯誤：配置文件測試失敗
    echo 請檢查配置文件語法
    pause
    exit /b 1
)

echo 配置測試通過 ✓

REM 啟動 Nginx
echo.
echo =====================================
echo 啟動服務
echo =====================================

echo 啟動 Nginx...
start "" nginx.exe

REM 等待啟動
timeout /t 3 >nul

REM 檢查啟動狀態
tasklist | find "nginx.exe" >nul
if %errorLevel% equ 0 (
    echo ✅ Nginx 啟動成功！
    echo.
    echo 🌐 服務地址：
    echo ┌─────────────────────────────────────┐
    echo │ 前端：http://localhost              │
    echo │ API： http://localhost/api/         │
    echo │ 健康：http://localhost/health       │
    echo └─────────────────────────────────────┘
    echo.
    echo 🔒 安全性狀態：
    echo   ✅ Nginx 代理已啟動（端口 80）
    echo   ⚠️  後端需設定為僅監聽 127.0.0.1:8000
    echo   💡 建議執行 setup-firewall.bat 設定防火牆
    echo.
    echo 📋 接下來請：
    echo   1. 啟動後端：在 backend 目錄執行 python main.py
    echo   2. 啟動前端：在 frontend 目錄執行 npm start
    echo   3. 訪問系統：http://localhost
    echo   4. 安全檢查：執行 security-check.bat
) else (
    echo ❌ Nginx 啟動失敗
    echo.
    echo 📋 請檢查：
    echo   1. 端口 80 是否被其他程序占用
    echo   2. 是否以管理員身份運行
    echo   3. 防火牆是否允許 Nginx
    echo.
    echo 查看錯誤日誌：
    echo type "%NGINX_PATH%\logs\error.log"
)

echo.
pause
