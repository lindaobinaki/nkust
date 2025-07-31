@echo off
chcp 65001 >nul
echo 🔍 NKUST 系統安全性檢查
echo ================================

echo.
echo 📊 檢查項目：
echo   1. 後端服務監聽地址
echo   2. 防火牆規則狀態
echo   3. 端口訪問測試
echo   4. Nginx 配置檢查
echo.

:: 檢查後端是否正在運行
echo 🔍 1. 檢查後端服務狀態...
netstat -an | findstr ":8000" >nul
if %errorlevel%==0 (
    echo ✅ 後端服務已啟動
    
    :: 檢查是否僅監聽 127.0.0.1
    netstat -an | findstr "127.0.0.1:8000" >nul
    if %errorlevel%==0 (
        echo ✅ 後端僅監聽 127.0.0.1（安全）
    ) else (
        echo ⚠️  後端可能監聽所有介面，請檢查
    )
) else (
    echo ❌ 後端服務未啟動
)

echo.
echo 🔍 2. 檢查防火牆規則...
netsh advfirewall firewall show rule name="NKUST-Backend-Block-8000" | findstr "NKUST-Backend-Block-8000" >nul
if %errorlevel%==0 (
    echo ✅ 外部阻止規則已設定
) else (
    echo ⚠️  外部阻止規則未設定
)

netsh advfirewall firewall show rule name="NKUST-Backend-Allow-Local-8000" | findstr "NKUST-Backend-Allow-Local-8000" >nul
if %errorlevel%==0 (
    echo ✅ 本機允許規則已設定
) else (
    echo ⚠️  本機允許規則未設定
)

echo.
echo 🔍 3. 測試端口訪問...
echo 📡 測試本機訪問 127.0.0.1:8000...
powershell -Command "try { $response = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 5 -UseBasicParsing; Write-Host '✅ 本機訪問正常' } catch { Write-Host '❌ 本機訪問失敗' }"

echo.
echo 🔍 4. 檢查 Nginx 狀態...
tasklist | findstr "nginx.exe" >nul
if %errorlevel%==0 (
    echo ✅ Nginx 服務正在運行
    
    :: 測試 Nginx 代理
    powershell -Command "try { $response = Invoke-WebRequest -Uri 'http://localhost/api/health' -TimeoutSec 5 -UseBasicParsing; Write-Host '✅ Nginx 代理正常' } catch { Write-Host '❌ Nginx 代理失敗' }"
) else (
    echo ❌ Nginx 服務未運行
)

echo.
echo 📋 安全性建議：
echo   ✅ 後端應僅監聽 127.0.0.1:8000
echo   ✅ 使用 Nginx 反向代理（監聽 0.0.0.0:80）
echo   ✅ 設定防火牆阻止外部直接訪問 8000 端口
echo   ✅ 定期檢查存取日誌
echo.
echo ⚠️  警告：絕對不要將後端 (8000) 直接暴露到公網
echo ================================

pause
