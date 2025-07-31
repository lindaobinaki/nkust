# -*- coding: utf-8 -*-
"""
優化的Redis連接池和快取管理器
"""
import redis.asyncio as redis
import json
import asyncio
import hashlib
from typing import Optional, Dict, Any, Union
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class OptimizedRedisManager:
    """優化的Redis連接管理器"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self._pool: Optional[redis.ConnectionPool] = None
        self._client: Optional[redis.Redis] = None
        self.default_ttl = 300  # 5分鐘預設TTL
        
        # 統計信息
        self.stats = {
            'get_operations': 0,
            'set_operations': 0,
            'hit_count': 0,
            'miss_count': 0,
            'errors': 0
        }
    
    async def initialize(self):
        """初始化Redis連接池"""
        try:
            self._pool = redis.ConnectionPool.from_url(
                self.redis_url,
                max_connections=20,
                retry_on_timeout=True,
                socket_keepalive=True,
                socket_keepalive_options={},
                health_check_interval=30
            )
            
            self._client = redis.Redis(
                connection_pool=self._pool,
                encoding='utf-8',
                decode_responses=True
            )
            
            # 測試連接
            await self._client.ping()
            logger.info("✅ Redis 連接池初始化成功")
            
        except Exception as e:
            logger.error(f"❌ Redis 連接池初始化失敗: {e}")
            self._client = None
            raise
    
    async def close(self):
        """關閉Redis連接"""
        if self._client:
            await self._client.close()
        if self._pool:
            await self._pool.disconnect()
        logger.info("🧹 Redis 連接池已關閉")
    
    def _generate_key(self, prefix: str, *args) -> str:
        """生成標準化的Redis鍵"""
        key_parts = [prefix] + [str(arg) for arg in args]
        key = ":".join(key_parts)
        return hashlib.md5(key.encode()).hexdigest()[:12] + ":" + key.replace(":", "_")
    
    async def get_cached_data(self, key: str) -> Optional[Any]:
        """獲取快取數據"""
        if not self._client:
            return None
        
        try:
            self.stats['get_operations'] += 1
            
            cached_value = await self._client.get(key)
            if cached_value:
                self.stats['hit_count'] += 1
                return json.loads(cached_value)
            else:
                self.stats['miss_count'] += 1
                return None
                
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Redis GET 錯誤 {key}: {e}")
            return None
    
    async def set_cached_data(self, key: str, data: Any, ttl: int = None) -> bool:
        """設置快取數據"""
        if not self._client:
            return False
        
        try:
            self.stats['set_operations'] += 1
            ttl = ttl or self.default_ttl
            
            serialized_data = json.dumps(data, ensure_ascii=False)
            await self._client.setex(key, ttl, serialized_data)
            return True
            
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Redis SET 錯誤 {key}: {e}")
            return False
    
    async def delete_cached_data(self, key: str) -> bool:
        """刪除快取數據"""
        if not self._client:
            return False
        
        try:
            result = await self._client.delete(key)
            return result > 0
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Redis DELETE 錯誤 {key}: {e}")
            return False
    
    async def get_or_set(self, key: str, fetch_function, ttl: int = None) -> Optional[Any]:
        """獲取快取或執行函數並快取結果"""
        # 先嘗試從快取獲取
        cached_data = await self.get_cached_data(key)
        if cached_data is not None:
            return cached_data
        
        # 快取未命中，執行函數
        try:
            if asyncio.iscoroutinefunction(fetch_function):
                fresh_data = await fetch_function()
            else:
                fresh_data = fetch_function()
            
            # 快取新數據
            if fresh_data is not None:
                await self.set_cached_data(key, fresh_data, ttl)
            
            return fresh_data
            
        except Exception as e:
            logger.error(f"fetch_function 執行錯誤: {e}")
            return None
    
    async def batch_get(self, keys: list) -> Dict[str, Any]:
        """批量獲取快取數據"""
        if not self._client or not keys:
            return {}
        
        try:
            self.stats['get_operations'] += len(keys)
            
            values = await self._client.mget(keys)
            result = {}
            
            for key, value in zip(keys, values):
                if value:
                    try:
                        result[key] = json.loads(value)
                        self.stats['hit_count'] += 1
                    except json.JSONDecodeError:
                        self.stats['miss_count'] += 1
                else:
                    self.stats['miss_count'] += 1
            
            return result
            
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Redis MGET 錯誤: {e}")
            return {}
    
    async def batch_set(self, data_dict: Dict[str, Any], ttl: int = None) -> bool:
        """批量設置快取數據"""
        if not self._client or not data_dict:
            return False
        
        try:
            ttl = ttl or self.default_ttl
            
            # 使用管道進行批量操作
            pipe = self._client.pipeline()
            for key, value in data_dict.items():
                serialized_value = json.dumps(value, ensure_ascii=False)
                pipe.setex(key, ttl, serialized_value)
            
            await pipe.execute()
            self.stats['set_operations'] += len(data_dict)
            return True
            
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Redis 批量SET錯誤: {e}")
            return False
    
    async def clear_pattern(self, pattern: str) -> int:
        """清除符合模式的快取"""
        if not self._client:
            return 0
        
        try:
            keys = await self._client.keys(pattern)
            if keys:
                deleted_count = await self._client.delete(*keys)
                logger.info(f"🧹 清除快取: {deleted_count} 個鍵 (模式: {pattern})")
                return deleted_count
            return 0
            
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"清除快取模式錯誤 {pattern}: {e}")
            return 0
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """獲取快取統計信息"""
        total_operations = self.stats['get_operations']
        hit_rate = (self.stats['hit_count'] / max(total_operations, 1)) * 100
        
        return {
            **self.stats,
            'hit_rate': round(hit_rate, 2),
            'total_operations': total_operations
        }

# 全局Redis管理器實例
_redis_manager: Optional[OptimizedRedisManager] = None

async def get_redis_manager() -> OptimizedRedisManager:
    """獲取Redis管理器實例"""
    global _redis_manager
    if _redis_manager is None:
        _redis_manager = OptimizedRedisManager()
        try:
            await _redis_manager.initialize()
        except Exception as e:
            logger.warning(f"Redis 不可用，將使用內存快取: {e}")
            _redis_manager = None
    return _redis_manager

class CacheDecorator:
    """快取裝飾器"""
    
    def __init__(self, ttl: int = 300, prefix: str = "cache"):
        self.ttl = ttl
        self.prefix = prefix
    
    def __call__(self, func):
        async def wrapper(*args, **kwargs):
            # 生成快取鍵
            key_data = f"{func.__name__}:{args}:{kwargs}"
            cache_key = hashlib.md5(key_data.encode()).hexdigest()
            full_key = f"{self.prefix}:{cache_key}"
            
            # 獲取Redis管理器
            redis_manager = await get_redis_manager()
            if not redis_manager:
                # Redis不可用，直接執行函數
                return await func(*args, **kwargs)
            
            # 嘗試從快取獲取
            cached_result = await redis_manager.get_cached_data(full_key)
            if cached_result is not None:
                return cached_result
            
            # 執行函數並快取結果
            result = await func(*args, **kwargs)
            if result is not None:
                await redis_manager.set_cached_data(full_key, result, self.ttl)
            
            return result
            
        return wrapper

# 使用範例的裝飾器
def cache_result(ttl: int = 300, prefix: str = "func_cache"):
    """函數結果快取裝飾器"""
    return CacheDecorator(ttl=ttl, prefix=prefix)
