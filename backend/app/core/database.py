import redis
from redis.connection import ConnectionPool
from app.core.config import settings
import time
import logging

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self):
        # 創建連接池
        self.pool = ConnectionPool(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            password=settings.redis_password if settings.redis_password else None,
            decode_responses=True,
            max_connections=settings.redis_max_connections,
            retry_on_timeout=settings.redis_retry_on_timeout,
            socket_keepalive=True,
            socket_keepalive_options={},
            health_check_interval=30
        )
        
        self.client = redis.Redis(connection_pool=self.pool)
        self._test_connection()
    
    def _test_connection(self):
        """測試 Redis 連接"""
        try:
            self.client.ping()
            logger.info("✅ Redis 連接成功")
        except Exception as e:
            logger.error(f"❌ Redis 連接失敗: {e}")
            raise
    
    def get(self, key: str):
        """獲取值，包含重試機制"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.get(key)
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis GET 失敗 (key: {key}): {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def set(self, key: str, value: str, ex: int = None):
        """設置值，包含重試機制"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.set(key, value, ex=ex)
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis SET 失敗 (key: {key}): {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def setex(self, key: str, time: int, value):
        """設置鍵值對，並設置過期時間（以秒為單位）"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.setex(key, time, value)
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis SETEX 失敗 (key: {key}): {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def delete(self, *keys):
        """刪除一個或多個鍵"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.delete(*keys)
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis DELETE 失敗: {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def exists(self, key: str):
        """檢查鍵是否存在"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.exists(key)
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis EXISTS 失敗 (key: {key}): {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def keys(self, pattern: str):
        """獲取匹配模式的所有鍵"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.keys(pattern)
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis KEYS 失敗 (pattern: {pattern}): {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def ttl(self, key: str):
        """獲取鍵的剩餘生存時間（秒）"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.ttl(key)
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis TTL 失敗 (key: {key}): {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def ping(self):
        """測試Redis連接"""
        for attempt in range(settings.max_retries):
            try:
                return self.client.ping()
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    logger.error(f"Redis PING 失敗: {e}")
                    raise
                time.sleep(settings.retry_delay)
    
    def get_connection_info(self):
        """獲取連接池資訊"""
        try:
            pool_info = {
                "created_connections": self.pool.created_connections,
                "available_connections": len(self.pool._available_connections),
                "in_use_connections": len(self.pool._in_use_connections),
                "max_connections": self.pool.max_connections
            }
            return pool_info
        except Exception as e:
            logger.error(f"獲取連接池資訊失敗: {e}")
            return {}

redis_client = RedisClient()
