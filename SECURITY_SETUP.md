# 🔒 NKUST 系統安全性設定指南

## 概述

此文件說明如何安全地部署 NKUST 校務系統，防止外部直接存取後端服務。

## 🛡️ 安全架構

```
外部用戶 → Nginx (80) → 後端 (127.0.0.1:8000)
```

- **Nginx**: 反向代理，對外提供服務 (端口 80)
- **後端**: 僅監聽本機 (127.0.0.1:8000)，外部無法直接存取

## 🔧 安全性設定步驟

### 1. 後端安全配置

後端已設定僅監聽 `127.0.0.1:8000`：
- ✅ 防止外部直接存取
- ✅ 僅允許本機和 Nginx 存取
- ✅ 內建 IP 白名單和頻率限制

### 2. 防火牆設定

執行以下腳本設定 Windows 防火牆：

```cmd
# 以管理員身份執行
setup-firewall.bat
```

此腳本會：
- 阻止外部直接存取端口 8000
- 允許本機存取端口 8000

### 3. Nginx 反向代理

使用增強的 Nginx 配置：
- `nginx-simple.conf`: 簡化版，包含基本安全設定
- `nginx.conf`: 完整版，包含完整安全功能

安全功能：
- ✅ 請求頻率限制
- ✅ 安全標頭
- ✅ 阻止敏感檔案存取
- ✅ 阻止常見攻擊路徑

## 🔍 安全性檢查

執行安全性檢查腳本：

```cmd
security-check.bat
```

此腳本會檢查：
- 後端監聽地址
- 防火牆規則狀態
- 端口存取測試
- Nginx 運行狀態

## 🚀 啟動流程

1. **設定防火牆**（僅需執行一次）：
   ```cmd
   # 以管理員身份執行
   setup-firewall.bat
   ```

2. **啟動 Nginx**：
   ```cmd
   start-nginx.bat
   ```

3. **啟動後端**：
   ```cmd
   cd backend
   python main.py
   ```

4. **啟動前端**：
   ```cmd
   cd frontend
   npm start
   ```

5. **安全性檢查**：
   ```cmd
   security-check.bat
   ```

## ⚠️ 安全性警告

### 絕對不要做的事情：
- ❌ 不要將後端直接綁定到 `0.0.0.0:8000`
- ❌ 不要在沒有反向代理的情況下對外暴露後端
- ❌ 不要停用防火牆規則

### 開發模式注意事項：
- 開發模式 (`python main.py dev`) 會允許外部連線
- 僅在內網開發環境使用
- 生產環境必須使用標準模式

## 🔧 故障排除

### 後端無法啟動
檢查端口 8000 是否被占用：
```cmd
netstat -an | findstr ":8000"
```

### Nginx 代理失敗
1. 確認後端已啟動
2. 檢查 Nginx 配置語法：
   ```cmd
   nginx -t -c nginx-simple.conf
   ```

### 防火牆規則問題
查看當前規則：
```cmd
netsh advfirewall firewall show rule name=all | findstr "NKUST"
```

刪除規則（如需要）：
```cmd
netsh advfirewall firewall delete rule name="NKUST-Backend-Block-8000"
netsh advfirewall firewall delete rule name="NKUST-Backend-Allow-Local-8000"
```

## 📊 監控建議

### 存取日誌
- Nginx 存取日誌：檢查異常請求
- 後端日誌：監控 API 使用情況

### 定期檢查
- 執行 `security-check.bat` 驗證安全狀態
- 檢查防火牆規則是否有效
- 監控異常連線嘗試

## 🔗 相關檔案

- `setup-firewall.bat`: 防火牆設定腳本
- `security-check.bat`: 安全性檢查腳本
- `nginx-simple.conf`: 簡化 Nginx 配置（安全增強）
- `nginx.conf`: 完整 Nginx 配置
- `start-nginx.bat`: Nginx 啟動腳本（含安全提醒）

---

**重要提醒**: 這些安全性設定是保護您系統的重要防線。請定期執行安全性檢查，確保設定有效。
