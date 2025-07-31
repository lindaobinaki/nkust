@echo off
echo 🔒 設定 Windows 防火牆規則 - 保護後端服務
echo ================================================

echo.
echo 正在設定防火牆規則...

:: 刪除現有規則（如果存在）
netsh advfirewall firewall delete rule name="NKUST-Backend-Block-8000" >nul 2>&1
netsh advfirewall firewall delete rule name="NKUST-Backend-Allow-Local-8000" >nul 2>&1

:: 阻止外部訪問後端端口 8000
echo 📛 阻止外部訪問後端端口 8000...
netsh advfirewall firewall add rule name="NKUST-Backend-Block-8000" dir=in action=block protocol=TCP localport=8000 remoteip=any

:: 允許本機訪問後端端口 8000
echo ✅ 允許本機訪問後端端口 8000...
netsh advfirewall firewall add rule name="NKUST-Backend-Allow-Local-8000" dir=in action=allow protocol=TCP localport=8000 remoteip=127.0.0.1

echo.
echo ================================================
echo 🔒 防火牆規則設定完成！
echo.
echo 📋 已設定的規則：
echo   ✅ 允許: 127.0.0.1 → 8000 (本機訪問)
echo   📛 阻止: 其他IP → 8000 (外部訪問)
echo.
echo 💡 檢查防火牆規則：
echo   netsh advfirewall firewall show rule name="NKUST-Backend-Block-8000"
echo   netsh advfirewall firewall show rule name="NKUST-Backend-Allow-Local-8000"
echo.
echo 🔧 移除規則（如需要）：
echo   netsh advfirewall firewall delete rule name="NKUST-Backend-Block-8000"
echo   netsh advfirewall firewall delete rule name="NKUST-Backend-Allow-Local-8000"
echo ================================================

pause
