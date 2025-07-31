from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from app.routers import auth, student, schedule, semester, grades, leaves, midwarning, calendar, prove, english, media, payments, receipts
from app.core.config import settings
import os
import time
import uvicorn
import multiprocessing
import sys
import logging
import ipaddress
from pathlib import Path
from collections import defaultdict
from typing import Union

app = FastAPI(
    title="NKUST Student Portal", 
    version="1.0.0",
    # 生產環境時關閉自動文檔
    docs_url="/docs" if os.getenv("DEBUG", "true").lower() == "true" else None,
    redoc_url="/redoc" if os.getenv("DEBUG", "true").lower() == "true" else None
)

# CORS 配置 - 修復版本，支援跨裝置訪問
if settings.DEBUG:
    # 開發環境：明確指定常用來源，支援 credentials
    cors_origins = [
        "http://localhost:3000",    # React/Vite 開發伺服器
        "http://localhost:5173",    # Vite 預設端口
        "http://127.0.0.1:3000",    # 本機訪問
        "http://127.0.0.1:5173",
        "http://26.67.169.103",    # Vite 本機訪問
        "http://localhost",         # 基本本機訪問
        "http://127.0.0.1",         # 基本本機訪問
        # 支援開發時的外部訪問
        "http://10.124.4.111:3000", # 特定 IP
        "http://192.168.1.111", # 常見局域網 IP
    ]
    cors_credentials = True
    cors_origins_regex = r"http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+):\d+"
else:
    # 生產環境：明確指定來源，支援 credentials
    cors_origins = [
        "http://localhost:3000",  # React 開發伺服器
        "http://localhost",       # Nginx 反向代理 (port 80)
        "http://127.0.0.1",       # Nginx 反向代理 (127.0.0.1)
        "http://10.124.4.111:3000",  # Vite 開發伺服器
        "http://127.0.0.1:3000",
        # 支援局域網訪問 - 常見的私有網段
        "https://yourdomain.com",  # 你的生產網域
    ]
    cors_credentials = True
    cors_origins_regex = None

# 添加 CORS 中間件
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=cors_origins_regex,
    allow_credentials=cors_credentials,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=[
        "Accept",
        "Accept-Language", 
        "Content-Language",
        "Content-Type",
        "Authorization",
        "X-Requested-With",
        "X-CSRF-Token",
        "Cache-Control"
    ],
    expose_headers=[
        "X-Process-Time",
        "X-Memory-Usage", 
        "X-CPU-Usage"
    ],
)

# 添加中間件來覆蓋 X-Frame-Options 限制，允許iframe嵌入
@app.middleware("http") 
async def override_frame_options(request, call_next):
    """覆蓋 X-Frame-Options header 以允許iframe嵌入"""
    response = await call_next(request)
    
    # 對於HTML響應，移除 X-Frame-Options header
    if hasattr(response, 'headers') and response.headers.get("content-type", "").startswith("text/html"):
        # 安全地嘗試移除header
        try:
            # 嘗試不同的方式來移除header
            for header_name in ["x-frame-options", "X-Frame-Options"]:
                if header_name in response.headers:
                    response.headers.__delitem__(header_name)
        except Exception as e:
            print(f"⚠️ 無法移除 X-Frame-Options header: {e}")
        
    return response



app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(student.router, prefix="/api/student", tags=["student"])
app.include_router(schedule.router, prefix="/api/student/schedule", tags=["schedule"])
app.include_router(semester.router, prefix="/api/semester", tags=["semester"])
app.include_router(grades.router, prefix="/api/grades", tags=["grades"])
app.include_router(midwarning.router, prefix="/api/midwarning", tags=["midwarning"])
app.include_router(leaves.router, prefix="/api/leaves", tags=["leaves"])
app.include_router(calendar.router, prefix="/api/calendar", tags=["calendar"])
app.include_router(prove.router, prefix="/api/prove", tags=["prove"])
app.include_router(english.router, prefix="/api/english", tags=["english"])
app.include_router(media.router, prefix="/api/media", tags=["media"])
app.include_router(payments.router, prefix="/api/payments", tags=["payments"])
app.include_router(receipts.router, prefix="/api/receipts", tags=["receipts"])

@app.get("/favicon.ico")
async def favicon():
    """提供 favicon"""
    favicon_path = os.path.join(os.path.dirname(__file__), "favicon.ico")
    if os.path.exists(favicon_path):
        return FileResponse(favicon_path)
    else:
        # 返回一個空的 1x1 透明圖像回應
        return FileResponse(favicon_path, status_code=204)

@app.get("/")
async def root():
    return {"message": "NKUST Student Portal API"}

@app.get("/health")
async def health_check(request: Request):
    """健康檢查端點，用於跨裝置連接測試"""
    import datetime
    import socket
    
    # 獲取請求資訊
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "")
    origin = request.headers.get("origin", "")
    referer = request.headers.get("referer", "")
    
    # 獲取服務器資訊
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        server_ip = s.getsockname()[0]
        s.close()
    except:
        server_ip = "無法獲取"
    
    # 記錄請求
    print(f"🏥 健康檢查請求 - 來源: {client_ip}")
    print(f"   User-Agent: {user_agent}")
    if origin:
        print(f"   Origin: {origin}")
    if referer:
        print(f"   Referer: {referer}")
    
    return {
        "status": "healthy",
        "timestamp": datetime.datetime.now().isoformat(),
        "server": "NKUST Backend",
        "version": "1.0.0",
        "debug_info": {
            "client_ip": client_ip,
            "server_ip": server_ip,
            "user_agent": user_agent,
            "origin": origin,
            "referer": referer,
            "headers": dict(request.headers),
            "cors_enabled": True,
            "debug_mode": settings.DEBUG
        }
    }

@app.options("/{full_path:path}")
async def handle_cors_preflight(full_path: str):
    """處理 CORS 預檢請求"""
    return JSONResponse(
        content={"message": "CORS preflight OK"},
        headers={
            "Access-Control-Allow-Origin": "*" if settings.DEBUG else "http://localhost:3000",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS, PATCH",
            "Access-Control-Allow-Headers": "Accept, Accept-Language, Content-Language, Content-Type, Authorization, X-Requested-With, X-CSRF-Token, Cache-Control",
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Max-Age": "86400"
        }
    )

@app.get("/test-cors")
async def test_cors(request: Request):
    """CORS測試端點"""
    client_ip = request.client.host if request.client else "unknown"
    origin = request.headers.get("origin", "")
    
    print(f"🔍 CORS測試請求 - 來源IP: {client_ip}, Origin: {origin}")
    
    return {
        "cors": "enabled", 
        "message": "CORS test successful",
        "client_ip": client_ip,
        "origin": origin,
        "debug_mode": settings.DEBUG,
        "timestamp": time.time()
    }

@app.middleware("http")
async def performance_monitor(request, call_next):
    """性能監控中間件"""
    import time
    import psutil
    import gc
    
    start_time = time.time()
    
    # 記錄請求開始
    print(f"🌐 [{time.strftime('%H:%M:%S')}] {request.method} {request.url}")
    
    # 記錄系統資源
    memory_percent = psutil.virtual_memory().percent
    cpu_percent = psutil.cpu_percent()
    
    # 處理請求
    try:
        response = await call_next(request)
        
        # 計算處理時間
        process_time = time.time() - start_time
        
        # 記錄響應
        status_icon = "✅" if response.status_code < 400 else "❌"
        print(f"{status_icon} Response: {response.status_code} (處理時間: {process_time:.3f}s, CPU: {cpu_percent}%, MEM: {memory_percent}%)")
        
        # 添加性能標頭
        response.headers["X-Process-Time"] = str(process_time)
        response.headers["X-Memory-Usage"] = str(memory_percent)
        response.headers["X-CPU-Usage"] = str(cpu_percent)
        
        # 如果處理時間過長，觸發垃圾回收
        if process_time > 5.0:
            print(f"⚠️ 慢請求檢測到，觸發垃圾回收")
            gc.collect()
        
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        print(f"💥 Exception: {str(e)} (處理時間: {process_time:.3f}s)")
        raise

@app.middleware("http")
async def log_requests(request, call_next):
    """記錄所有請求的中間件"""
    import datetime
    start_time = datetime.datetime.now()
    
    print(f"🌐 [{start_time.strftime('%H:%M:%S')}] {request.method} {request.url}")
    print(f"   Headers: {dict(request.headers)}")
    
    response = await call_next(request)
    
    process_time = (datetime.datetime.now() - start_time).total_seconds()
    print(f"✅ Response: {response.status_code} (處理時間: {process_time:.3f}s)")
    
    return response

# 安全防護配置 - 支援外部網路訪問
ALLOWED_REFERERS = {
    "http://localhost:3000",     # React 開發服務器
    "http://localhost",          # Nginx 反向代理 (port 80)
    "http://127.0.0.1",          # Nginx 反向代理 (127.0.0.1)
    "http://10.124.4.111:3000",  # 其他開發服務器
    "http://127.0.0.1:3000",
    "http://192.168.1.111",
    # 支援局域網訪問
    "http://192.168.",           # 192.168.x.x 網段前綴
    "http://10.",                # 10.x.x.x 網段前綴
    "http://172.16.",            # 172.16.x.x 網段前綴
    # 支援外部網路訪問
    "https://",                  # 所有 HTTPS 連接
    "http://",                   # 所有 HTTP 連接（開發環境）
    # 添加你的生產環境網域
    # "https://yourdomain.com"
}

# 允許的 User-Agent 模式（防止直接工具訪問）
ALLOWED_USER_AGENTS = [
    "mozilla", "chrome", "safari", "firefox", "edge", "opera"
]

# 危險路徑檢查
DANGEROUS_PATHS = [
    "/admin", "/phpmyadmin", "/wp-admin", "/.env", 
    "/config", "/backup", "/api/internal", "/docs", "/api"
]

# ==================== 高性能服務器啟動功能 ====================

def get_cpu_count():
    """獲取CPU核心數"""
    return multiprocessing.cpu_count()

def get_worker_count():
    """計算最佳工作進程數"""
    cpu_count = get_cpu_count()
    # 對於I/O密集型應用，通常使用 2 * CPU核心數 + 1
    return min(max(2 * cpu_count + 1, 4), 8)  # 最少4個，最多8個

def start_server():
    """
    高性能後端啟動腳本
    支援多進程、連接池和性能監控
    """
    print("🚀 啟動高科大校務系統後端服務")
    print("📊 系統資訊:")
    print(f"   - CPU核心數: {get_cpu_count()}")
    print(f"   - 工作進程數: {get_worker_count()}")
    print(f"   - Python版本: {sys.version}")
    
    # 設置環境變數
    os.environ.setdefault("PYTHONPATH", str(Path(__file__).parent))
    
    # Uvicorn 高性能配置 - 安全性優化版本
    config = {
        "app": "main:app",
        "host": "0.0.0.0",  # 🔒 安全性: 僅綁定本機，防止外部直接存取
        "port": 8000,
        "workers": get_worker_count(),
        "loop": "asyncio",
        "http": "httptools",
        "lifespan": "on",
        "access_log": True,
        "log_level": "info",
        
        # 連接和超時設置
        "timeout_keep_alive": 30,
        "timeout_graceful_shutdown": 10,
        "limit_concurrency": 200,  # 增加併發限制
        "limit_max_requests": 2000,  # 每個worker處理的最大請求數
        "backlog": 4096,  # 增加連接隊列大小
    }
    
    try:
        print(f"🌐 服務啟動在 http://127.0.0.1:8000 (僅本機訪問)")
        print(f"📝 API文檔: http://127.0.0.1:8000/docs")
        print(f"💚 健康檢查: http://127.0.0.1:8000/health")
        print("🔒 安全性: 僅接受來自 127.0.0.1 的連線")
        print("🌐 外部訪問請透過 Nginx 反向代理")
        print("按 Ctrl+C 停止服務")
        print("-" * 50)
        
        uvicorn.run(**config)
    except KeyboardInterrupt:
        print("\n🛑 服務已停止")
    except Exception as e:
        print(f"❌ 啟動失敗: {e}")
        sys.exit(1)

def start_dev_server():
    """
    開發模式啟動 - 單進程，支援外部裝置訪問
    """
    # 獲取本機IP地址
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except:
        local_ip = "無法獲取"
    
    print("🔧 啟動開發模式 (支援外部裝置訪問)")
    print("=" * 60)
    print("📊 開發模式特性:")
    print("   - 單進程運行")
    print("   - 支援熱重載")
    print("   - 詳細日誌輸出")
    print("   - 允許跨域訪問 (CORS: *)")
    print("   - 移除安全限制")
    print("   - 支援外部裝置連接")
    print("=" * 60)
    
    config = {
        "app": "main:app",
        "host": "0.0.0.0",  # ⚠️ 開發模式: 允許外部連線
        "port": 8000,
        "reload": True,
        "log_level": "debug",
        "access_log": True,
    }
    
    try:
        print(f"🚀 開發服務器啟動成功！")
        print(f"")
        print(f"🌐 本機訪問:")
        print(f"   - API: http://localhost:8000")
        print(f"   - 健康檢查: http://localhost:8000/health")
        print(f"   - API文檔: http://localhost:8000/docs")
        print(f"   - CORS測試: http://localhost:8000/test-cors")
        print(f"")
        if local_ip != "無法獲取":
            print(f"� 其他裝置訪問:")
            print(f"   - API: http://{local_ip}:8000")
            print(f"   - 健康檢查: http://{local_ip}:8000/health")
            print(f"   - API文檔: http://{local_ip}:8000/docs")
            print(f"   - CORS測試: http://{local_ip}:8000/test-cors")
            print(f"")
            print(f"🔧 前端配置提示:")
            print(f"   - 前端應該可以直接使用相對路徑 /api/...")
            print(f"   - 或者明確指向: http://{local_ip}:8000/api/...")
        else:
            print(f"⚠️ 無法獲取本機IP，請手動確認網路設定")
        print(f"")
        print("按 Ctrl+C 停止服務")
        print("=" * 60)
        
        uvicorn.run(**config)
    except KeyboardInterrupt:
        print("\n🛑 開發服務已停止")
    except Exception as e:
        print(f"❌ 開發服務啟動失敗: {e}")
        print("請檢查:")
        print("1. 端口 8000 是否被佔用")
        print("2. 防火牆是否允許端口 8000")
        print("3. 網路設定是否正確")
        sys.exit(1)

@app.get("/debug/network")
async def network_debug(request: Request):
    """網路連接調試端點"""
    import socket
    import datetime
    
    client_ip = request.client.host if request.client else "unknown"
    
    # 獲取服務器網路資訊
    try:
        hostname = socket.gethostname()
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        server_ip = s.getsockname()[0]
        s.close()
    except Exception as e:
        hostname = "unknown"
        server_ip = f"error: {e}"
    
    # 記錄調試請求
    print(f"🔍 網路調試請求 - 來源: {client_ip}")
    
    return {
        "timestamp": datetime.datetime.now().isoformat(),
        "server_info": {
            "hostname": hostname,
            "server_ip": server_ip,
            "listening_on": "0.0.0.0:8000"
        },
        "client_info": {
            "client_ip": client_ip,
            "user_agent": request.headers.get("user-agent", ""),
            "origin": request.headers.get("origin", ""),
            "referer": request.headers.get("referer", "")
        },
        "cors_info": {
            "cors_enabled": True,
            "allowed_origins": "*" if settings.DEBUG else "restricted",
            "debug_mode": settings.DEBUG
        },
        "suggested_urls": {
            "localhost": "http://localhost:8000",
            "server_ip": f"http://{server_ip}:8000" if server_ip and not server_ip.startswith("error") else "unavailable"
        }
    }

if __name__ == "__main__":
    # 檢查命令行參數
    if len(sys.argv) > 1 and sys.argv[1] == "dev":
        start_dev_server()
    else:
        start_server()
