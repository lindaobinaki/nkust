# -*- coding: utf-8 -*-
"""
異步優化爬蟲服務
使用 aiohttp 連接池 + Redis 快取 + 重試機制
"""
import asyncio
import aiohttp
import aioredis
import json
import time
import hashlib
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from dataclasses import dataclass
from contextlib import asynccontextmanager
import logging
from cachetools import TTLCache
import ddddocr
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

@dataclass
class CrawlerConfig:
    """爬蟲配置"""
    max_connections: int = 100
    max_connections_per_host: int = 30
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    cache_ttl: int = 300  # 5分鐘快取
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

class AsyncCrawlerService:
    """異步爬蟲服務 - 高性能並發爬取"""
    
    def __init__(self, config: CrawlerConfig = None):
        self.config = config or CrawlerConfig()
        self._session: Optional[aiohttp.ClientSession] = None
        self._redis: Optional[aioredis.Redis] = None
        self._local_cache = TTLCache(maxsize=1000, ttl=self.config.cache_ttl)
        self._ocr = ddddocr.DdddOcr()
        
        # 爬蟲統計
        self.stats = {
            'requests_total': 0,
            'cache_hits': 0,
            'errors': 0,
            'avg_response_time': 0.0
        }
    
    async def __aenter__(self):
        """異步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """異步上下文管理器出口"""
        await self.cleanup()
    
    async def initialize(self):
        """初始化連接池和Redis連接"""
        try:
            # 配置連接器
            connector = aiohttp.TCPConnector(
                limit=self.config.max_connections,
                limit_per_host=self.config.max_connections_per_host,
                ttl_dns_cache=300,
                use_dns_cache=True,
                keepalive_timeout=60,
                enable_cleanup_closed=True,
                ssl=False  # 校務系統使用自簽證書
            )
            
            # 配置超時
            timeout = aiohttp.ClientTimeout(
                total=self.config.timeout,
                connect=10,
                sock_read=10
            )
            
            # 創建會話
            self._session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={'User-Agent': self.config.user_agent}
            )
            
            # 連接Redis（用於分佈式快取）
            try:
                self._redis = aioredis.from_url("redis://localhost", encoding="utf-8", decode_responses=True)
                await self._redis.ping()
                logger.info("✅ Redis 連接成功")
            except Exception as e:
                logger.warning(f"⚠️ Redis 連接失敗，將使用本地快取: {e}")
                self._redis = None
                
            logger.info(f"🚀 異步爬蟲服務初始化完成 (連接池: {self.config.max_connections})")
            
        except Exception as e:
            logger.error(f"❌ 爬蟲服務初始化失敗: {e}")
            raise
    
    async def cleanup(self):
        """清理資源"""
        if self._session:
            await self._session.close()
        if self._redis:
            await self._redis.close()
        logger.info("🧹 爬蟲服務資源清理完成")
    
    def _generate_cache_key(self, url: str, params: Dict = None, data: Dict = None) -> str:
        """生成快取鍵"""
        key_data = f"{url}:{params}:{data}"
        return f"crawler:{hashlib.md5(key_data.encode()).hexdigest()}"
    
    async def _get_cache(self, key: str) -> Optional[Any]:
        """獲取快取數據"""
        # 先檢查本地快取
        if key in self._local_cache:
            self.stats['cache_hits'] += 1
            return self._local_cache[key]
        
        # 檢查Redis快取
        if self._redis:
            try:
                cached_data = await self._redis.get(key)
                if cached_data:
                    data = json.loads(cached_data)
                    self._local_cache[key] = data
                    self.stats['cache_hits'] += 1
                    return data
            except Exception as e:
                logger.warning(f"Redis 快取讀取失敗: {e}")
        
        return None
    
    async def _set_cache(self, key: str, data: Any, ttl: int = None):
        """設置快取數據"""
        ttl = ttl or self.config.cache_ttl
        
        # 本地快取
        self._local_cache[key] = data
        
        # Redis快取
        if self._redis:
            try:
                await self._redis.setex(key, ttl, json.dumps(data, ensure_ascii=False))
            except Exception as e:
                logger.warning(f"Redis 快取寫入失敗: {e}")
    
    async def _request_with_retry(self, method: str, url: str, **kwargs) -> aiohttp.ClientResponse:
        """帶重試機制的HTTP請求"""
        last_exception = None
        
        for attempt in range(self.config.max_retries + 1):
            try:
                start_time = time.time()
                
                async with self._session.request(method, url, **kwargs) as response:
                    # 更新統計
                    self.stats['requests_total'] += 1
                    response_time = time.time() - start_time
                    self.stats['avg_response_time'] = (
                        (self.stats['avg_response_time'] * (self.stats['requests_total'] - 1) + response_time) /
                        self.stats['requests_total']
                    )
                    
                    # 檢查狀態碼
                    if response.status < 500:  # 4xx 錯誤不重試
                        return response
                    
                    if attempt < self.config.max_retries:
                        logger.warning(f"HTTP {response.status} - 重試 {attempt + 1}/{self.config.max_retries}: {url}")
                        await asyncio.sleep(self.config.retry_delay * (2 ** attempt))  # 指數退避
                        continue
                    
                    return response
                    
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                last_exception = e
                self.stats['errors'] += 1
                
                if attempt < self.config.max_retries:
                    logger.warning(f"請求失敗 - 重試 {attempt + 1}/{self.config.max_retries}: {e}")
                    await asyncio.sleep(self.config.retry_delay * (2 ** attempt))
                    continue
                
                logger.error(f"請求最終失敗: {e}")
                raise e
        
        if last_exception:
            raise last_exception
    
    async def fetch_html(self, url: str, method: str = "GET", params: Dict = None, 
                        data: Dict = None, headers: Dict = None, cookies: Dict = None,
                        use_cache: bool = True) -> Optional[str]:
        """異步獲取HTML內容"""
        # 檢查快取
        if use_cache:
            cache_key = self._generate_cache_key(url, params, data)
            cached_result = await self._get_cache(cache_key)
            if cached_result:
                logger.debug(f"📦 快取命中: {url}")
                return cached_result
        
        try:
            # 準備請求參數
            request_kwargs = {}
            if params:
                request_kwargs['params'] = params
            if data:
                request_kwargs['data'] = data
            if headers:
                request_kwargs['headers'] = headers
            if cookies:
                request_kwargs['cookies'] = cookies
            
            # 禁用SSL驗證（校務系統需要）
            request_kwargs['ssl'] = False
            
            # 發送請求
            logger.debug(f"🌐 {method} {url}")
            response = await self._request_with_retry(method, url, **request_kwargs)
            
            # 讀取內容
            if response.status == 200:
                content = await response.text()
                
                # 快取結果
                if use_cache:
                    await self._set_cache(cache_key, content)
                
                return content
            else:
                logger.warning(f"HTTP {response.status}: {url}")
                return None
                
        except Exception as e:
            logger.error(f"獲取HTML失敗 {url}: {e}")
            return None
    
    async def fetch_captcha_and_recognize(self, url: str, cookies: Dict = None) -> Optional[str]:
        """異步獲取驗證碼並識別"""
        try:
            request_kwargs = {
                'ssl': False,
                'headers': {'Referer': url.replace('/validateCode.jsp', '/index_main.html')}
            }
            if cookies:
                request_kwargs['cookies'] = cookies
            
            response = await self._request_with_retry("GET", url, **request_kwargs)
            
            if response.status == 200:
                captcha_bytes = await response.read()
                
                # OCR識別 (同步操作，在線程池中執行)
                loop = asyncio.get_event_loop()
                code = await loop.run_in_executor(None, self._ocr.classification, captcha_bytes)
                
                logger.debug(f"🔍 OCR識別結果: {code}")
                return code
            else:
                logger.warning(f"獲取驗證碼失敗: HTTP {response.status}")
                return None
                
        except Exception as e:
            logger.error(f"驗證碼處理失敗: {e}")
            return None
    
    async def batch_fetch(self, requests: List[Dict], max_concurrent: int = 10) -> List[Optional[str]]:
        """批量異步請求"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def fetch_single(request_data: Dict):
            async with semaphore:
                return await self.fetch_html(**request_data)
        
        tasks = [fetch_single(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 處理異常
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"批量請求異常: {result}")
                processed_results.append(None)
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取爬蟲統計信息"""
        return {
            **self.stats,
            'cache_size': len(self._local_cache),
            'cache_hit_rate': (
                self.stats['cache_hits'] / max(self.stats['requests_total'], 1) * 100
            ),
            'error_rate': (
                self.stats['errors'] / max(self.stats['requests_total'], 1) * 100
            )
        }

# 全局爬蟲實例
_crawler_instance: Optional[AsyncCrawlerService] = None

async def get_crawler() -> AsyncCrawlerService:
    """獲取全局爬蟲實例"""
    global _crawler_instance
    if _crawler_instance is None:
        _crawler_instance = AsyncCrawlerService()
        await _crawler_instance.initialize()
    return _crawler_instance

@asynccontextmanager
async def crawler_context():
    """爬蟲上下文管理器"""
    crawler = None
    try:
        crawler = AsyncCrawlerService()
        await crawler.initialize()
        yield crawler
    finally:
        if crawler:
            await crawler.cleanup()
