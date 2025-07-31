import os

class Settings:
    # 應用程式設定
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # Redis 連接池設定
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""
    redis_max_connections: int = 100  # 連接池大小
    redis_retry_on_timeout: bool = True
    
    # 校務系統相關設定
    school_portal_url: str = "https://webap.nkust.edu.tw/nkust/f_index.html"
    session_timeout: int = 7200  # 2小時 (延長 session 時間)
    
    # 效能優化配置
    request_timeout: int = 15  # 減少API請求超時時間
    connection_pool_size: int = 50  # 增加連接池大小
    max_retries: int = 3  # 增加重試次數
    retry_delay: float = 0.5  # 重試延遲（秒）
    
    # 併發限制
    max_concurrent_requests: int = 100  # 最大併發請求數
    rate_limit_per_minute: int = 300  # 每分鐘請求限制
    
    # 快取設定
    cache_ttl: int = 300  # 快取存活時間（秒）
    enable_response_cache: bool = True  # 啟用響應快取
    
    # 學期日期設定 (114學年度第1學期)
    semester_start_date: str = "2025-09-08"  # 學期開始日期 (星期一)
    semester_end_date: str = "2026-01-11"    # 學期結束日期 (星期日)
    current_academic_year: str = "114"
    current_semester: str = "1"  # 1=上學期, 2=下學期

settings = Settings()
