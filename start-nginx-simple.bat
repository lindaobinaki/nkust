@echo off
echo =====================================
echo 簡易 Nginx 啟動腳本
echo =====================================
echo.

REM 檢查當前目錄是否有配置文件
set CONFIG_FOUND=0
set CONFIG_FILE=

if exist "nginx-dev.conf" (
    set CONFIG_FILE=nginx-dev.conf
    set CONFIG_FOUND=1
) else if exist "nginx-simple.conf" (
    set CONFIG_FILE=nginx-simple.conf
    set CONFIG_FOUND=1
) else if exist "nginx.conf" (
    set CONFIG_FILE=nginx.conf
    set CONFIG_FOUND=1
)

if %CONFIG_FOUND%==0 (
    echo 錯誤：找不到 Nginx 配置文件
    echo 請確保以下文件之一存在於當前目錄：
    echo - nginx-dev.conf
    echo - nginx-simple.conf  
    echo - nginx.conf
    echo.
    echo 當前目錄: %CD%
    echo 目錄內容:
    dir /b *.conf 2>nul
    echo.
    echo 請：
    echo 1. 確保在專案根目錄 (f:\nkust) 執行此腳本
    echo 2. 或者複製配置文件到當前目錄
    pause
    exit /b 1
)

echo 找到配置文件: %CONFIG_FILE%

echo 正在尋找 Nginx 安裝...

REM 常見的 Nginx 安裝路徑
set NGINX_FOUND=0

REM 檢查常見安裝路徑
if exist "C:\nginx\nginx.exe" (
    set NGINX_PATH=C:\nginx
    set NGINX_FOUND=1
    goto :start_nginx
)

if exist "C:\nginx-1.24.0\nginx.exe" (
    set NGINX_PATH=C:\nginx-1.24.0
    set NGINX_FOUND=1
    goto :start_nginx
)

if exist "C:\nginx-1.25.0\nginx.exe" (
    set NGINX_PATH=C:\nginx-1.25.0
    set NGINX_FOUND=1
    goto :start_nginx
)

if exist "C:\nginx-1.26.0\nginx.exe" (
    set NGINX_PATH=C:\nginx-1.26.0
    set NGINX_FOUND=1
    goto :start_nginx
)

echo 未找到 Nginx 安裝
echo.
echo 請按照以下步驟安裝 Nginx：
echo 1. 訪問 http://nginx.org/en/download.html
echo 2. 下載 Windows 版本
echo 3. 解壓到 C:\nginx 目錄
echo.
echo 或者手動指定 Nginx 路徑：
set /p NGINX_PATH="請輸入 Nginx 安裝目錄 (例如 C:\nginx): "

if not exist "%NGINX_PATH%\nginx.exe" (
    echo 錯誤：在指定路徑找不到 nginx.exe
    pause
    exit /b 1
)

:start_nginx
echo 找到 Nginx: %NGINX_PATH%

REM 停止現有進程
echo 正在停止現有的 Nginx 進程...
taskkill /f /im nginx.exe >nul 2>&1

REM 複製配置文件
echo 正在複製配置文件 %CONFIG_FILE%...
copy "%CONFIG_FILE%" "%NGINX_PATH%\conf\nginx.conf" >nul 2>&1
if %errorLevel% neq 0 (
    echo 警告：無法自動複製配置文件
    echo 請手動將 %CONFIG_FILE% 複製到 %NGINX_PATH%\conf\nginx.conf
    echo.
    echo 手動複製步驟：
    echo 1. copy "%CD%\%CONFIG_FILE%" "%NGINX_PATH%\conf\nginx.conf"
    echo 2. 然後重新運行此腳本
    pause
    exit /b 1
) else (
    echo 配置文件已複製: %CONFIG_FILE% -> %NGINX_PATH%\conf\nginx.conf
)

REM 測試配置
echo 正在測試配置...
cd /d "%NGINX_PATH%"
nginx.exe -t
if %errorLevel% neq 0 (
    echo 錯誤：配置文件測試失敗
    pause
    exit /b 1
)

REM 啟動 Nginx
echo 正在啟動 Nginx...
start "" nginx.exe

REM 等待啟動
timeout /t 2 >nul

REM 檢查是否啟動成功
tasklist | find "nginx.exe" >nul
if %errorLevel% equ 0 (
    echo.
    echo ✓ Nginx 啟動成功！
    echo.
    echo 服務地址：
    echo - 前端: http://localhost
    echo - API: http://localhost/api/
    echo - 健康檢查: http://localhost/health
    echo.
    echo 現在請啟動後端 (python main.py) 和前端 (npm start) 服務
) else (
    echo.
    echo ✗ Nginx 啟動可能失敗
    echo 請檢查 %NGINX_PATH%\logs\error.log 日誌文件
)

echo.
pause
