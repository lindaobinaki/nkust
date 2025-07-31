# -*- coding: utf-8 -*-
"""
簡化版異步成績查詢服務
僅使用內建模組，避免外部依賴問題
"""
import asyncio
import aiohttp
import json
import time
import hashlib
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import logging
from app.services.session_manager import session_manager
from app.core.config import settings

logger = logging.getLogger(__name__)

class SimpleCache:
    """簡單的內存快取實現"""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 300):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: Dict[str, Dict] = {}
        self._access_times: Dict[str, float] = {}
    
    def _is_expired(self, key: str) -> bool:
        """檢查快取是否過期"""
        if key not in self._cache:
            return True
        
        item = self._cache[key]
        expires_at = item.get('expires_at', 0)
        return time.time() > expires_at
    
    def _evict_expired(self):
        """清除過期項目"""
        current_time = time.time()
        expired_keys = [
            key for key, item in self._cache.items()
            if current_time > item.get('expires_at', 0)
        ]
        
        for key in expired_keys:
            self._cache.pop(key, None)
            self._access_times.pop(key, None)
    
    def _evict_lru(self):
        """使用LRU策略清除項目"""
        if len(self._cache) >= self.max_size:
            # 找到最久未使用的項目
            oldest_key = min(self._access_times, key=self._access_times.get)
            self._cache.pop(oldest_key, None)
            self._access_times.pop(oldest_key, None)
    
    def get(self, key: str) -> Optional[Any]:
        """獲取快取項目"""
        self._evict_expired()
        
        if key in self._cache and not self._is_expired(key):
            self._access_times[key] = time.time()
            return self._cache[key]['data']
        
        return None
    
    def set(self, key: str, data: Any, ttl: int = None) -> bool:
        """設置快取項目"""
        self._evict_expired()
        self._evict_lru()
        
        ttl = ttl or self.default_ttl
        expires_at = time.time() + ttl
        
        self._cache[key] = {
            'data': data,
            'expires_at': expires_at,
            'created_at': time.time()
        }
        self._access_times[key] = time.time()
        
        return True
    
    def delete(self, key: str) -> bool:
        """刪除快取項目"""
        if key in self._cache:
            self._cache.pop(key, None)
            self._access_times.pop(key, None)
            return True
        return False
    
    def clear(self):
        """清空快取"""
        self._cache.clear()
        self._access_times.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取快取統計"""
        self._evict_expired()
        return {
            'size': len(self._cache),
            'max_size': self.max_size,
            'hit_rate': 0.0  # 簡化版不追蹤命中率
        }

class SimpleOptimizedGradesService:
    """簡化版優化成績查詢服務"""
    
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.grades_url = f"{self.base_url}/Student/Grades"
        
        # 內存快取
        self._cache = SimpleCache(max_size=500, default_ttl=300)
        self._session_pool: Optional[aiohttp.ClientSession] = None
        
        # 統計信息
        self.stats = {
            'total_requests': 0,
            'cache_hits': 0,
            'errors': 0,
            'avg_response_time': 0.0
        }
    
    async def __aenter__(self):
        await self._init_session_pool()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._cleanup_session_pool()
    
    async def _init_session_pool(self):
        """初始化連接池"""
        if self._session_pool is None:
            connector = aiohttp.TCPConnector(
                limit=50,
                limit_per_host=20,
                ttl_dns_cache=300,
                use_dns_cache=True,
                ssl=False
            )
            
            timeout = aiohttp.ClientTimeout(total=30, connect=10)
            
            self._session_pool = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            logger.info("✅ 成績查詢連接池初始化完成")
    
    async def _cleanup_session_pool(self):
        """清理連接池"""
        if self._session_pool:
            await self._session_pool.close()
            self._session_pool = None
    
    def _generate_cache_key(self, student_id: str, academic_year: str, semester: str) -> str:
        """生成快取鍵"""
        key_data = f"grades:{student_id}:{academic_year}:{semester}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    async def _request_with_retry(self, url: str, method: str = "GET", 
                                 max_retries: int = 3, **kwargs) -> Optional[aiohttp.ClientResponse]:
        """帶重試的HTTP請求"""
        for attempt in range(max_retries + 1):
            try:
                start_time = time.time()
                
                response = await self._session_pool.request(method, url, **kwargs)
                
                # 更新統計
                self.stats['total_requests'] += 1
                response_time = time.time() - start_time
                
                if self.stats['total_requests'] == 1:
                    self.stats['avg_response_time'] = response_time
                else:
                    self.stats['avg_response_time'] = (
                        (self.stats['avg_response_time'] * (self.stats['total_requests'] - 1) + response_time) /
                        self.stats['total_requests']
                    )
                
                return response
                    
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                self.stats['errors'] += 1
                
                if attempt < max_retries:
                    wait_time = (2 ** attempt) * 0.5
                    logger.warning(f"請求失敗，{wait_time}秒後重試 ({attempt + 1}/{max_retries}): {e}")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"請求最終失敗: {e}")
                    return None
        
        return None
    
    async def get_grades_async(self, student_id: str, academic_year: str = None, 
                              semester: str = None, use_cache: bool = True) -> Optional[Dict[str, Any]]:
        """異步獲取成績數據"""
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        # 檢查快取
        cache_key = self._generate_cache_key(student_id, academic_year, semester)
        if use_cache:
            cached_data = self._cache.get(cache_key)
            if cached_data:
                logger.info(f"📦 快取命中: {student_id}")
                self.stats['cache_hits'] += 1
                return cached_data
        
        try:
            logger.info(f"📊 查詢成績: {student_id} ({academic_year}-{semester})")
            
            # 確保連接池已初始化
            if not self._session_pool:
                await self._init_session_pool()
            
            # 獲取session數據
            session_info = session_manager.get_session(student_id)
            if not session_info or not session_info.get('is_active'):
                logger.error(f"❌ 學生 {student_id} session 無效")
                return None
            
            session_data = session_manager.get_session_data(student_id)
            mobile_portal_data = session_data.get('mobile_portal')
            
            if isinstance(mobile_portal_data, str):
                mobile_portal_data = json.loads(mobile_portal_data)
            
            mobile_cookies = mobile_portal_data.get('cookies', {})
            if not mobile_cookies:
                logger.error(f"❌ 未找到 {student_id} 的 cookies")
                return None
            
            # 準備請求參數
            form_data = {
                'AcademicYear': academic_year,
                'Semester': semester
            }
            
            headers = {
                'Referer': self.grades_url,
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-Requested-With': 'XMLHttpRequest'
            }
            
            # 發送請求
            response = await self._request_with_retry(
                self.grades_url,
                method="POST",
                data=form_data,
                headers=headers,
                cookies=mobile_cookies,
                ssl=False
            )
            
            if not response:
                return None
            
            if response.status == 200:
                html_content = await response.text()
                await response.close()  # 手動關閉響應
                
                # 解析成績數據
                grades_data = self._parse_grades_html(html_content, student_id, academic_year, semester)
                
                # 快取結果
                if use_cache and grades_data:
                    self._cache.set(cache_key, grades_data)
                
                return grades_data
                
            else:
                logger.warning(f"⚠️ HTTP {response.status}: {self.grades_url}")
                await response.close()
                return None
                
        except Exception as e:
            logger.error(f"❌ 成績查詢失敗 {student_id}: {e}")
            self.stats['errors'] += 1
            return None
    
    def _parse_grades_html(self, html_content: str, student_id: str, 
                          academic_year: str, semester: str) -> Optional[Dict[str, Any]]:
        """解析成績HTML"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 查找成績表格
            grades_table = soup.find('table', class_='table')
            if not grades_table:
                logger.warning(f"⚠️ 未找到成績表格: {student_id}")
                return None
            
            # 解析表格數據
            grades = []
            rows = grades_table.find_all('tr')[1:]  # 跳過標題行
            
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 4:
                    grade_info = {
                        'course_code': cols[0].get_text(strip=True),
                        'course_name': cols[1].get_text(strip=True),
                        'credits': cols[2].get_text(strip=True),
                        'grade': cols[3].get_text(strip=True),
                        'rank': cols[4].get_text(strip=True) if len(cols) > 4 else '',
                        'note': cols[5].get_text(strip=True) if len(cols) > 5 else ''
                    }
                    grades.append(grade_info)
            
            result = {
                'student_id': student_id,
                'academic_year': academic_year,
                'semester': semester,
                'grades': grades,
                'total_courses': len(grades),
                'query_time': datetime.now().isoformat(),
                'success': True
            }
            
            logger.info(f"✅ 成績解析完成: {student_id} ({len(grades)} 門課程)")
            return result
            
        except Exception as e:
            logger.error(f"❌ 成績HTML解析失敗: {e}")
            return None
    
    async def batch_get_grades(self, requests: List[Dict[str, str]], 
                              max_concurrent: int = 5) -> List[Optional[Dict[str, Any]]]:
        """批量異步獲取成績"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def fetch_single_grades(request_data: Dict[str, str]):
            async with semaphore:
                return await self.get_grades_async(**request_data)
        
        logger.info(f"🚀 批量查詢成績 ({len(requests)} 個，並發: {max_concurrent})")
        
        tasks = [fetch_single_grades(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 處理異常
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"批量查詢異常 ({i}): {result}")
                processed_results.append(None)
            else:
                processed_results.append(result)
        
        success_count = sum(1 for r in processed_results if r is not None)
        logger.info(f"✅ 批量查詢完成: {success_count}/{len(requests)} 成功")
        
        return processed_results
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取統計信息"""
        cache_stats = self._cache.get_stats()
        return {
            **self.stats,
            'cache_size': cache_stats['size'],
            'cache_hit_rate': (
                self.stats['cache_hits'] / max(self.stats['total_requests'], 1) * 100
            ),
            'error_rate': (
                self.stats['errors'] / max(self.stats['total_requests'], 1) * 100
            )
        }
    
    def clear_cache(self, student_id: str = None):
        """清除快取"""
        if student_id:
            # 清除特定學生的快取
            keys_to_remove = []
            for key in self._cache._cache.keys():
                if student_id in str(key):
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                self._cache.delete(key)
            
            logger.info(f"🧹 已清除 {student_id} 的成績快取")
        else:
            # 清除所有快取  
            self._cache.clear()
            logger.info("🧹 已清除所有成績快取")

# 全局服務實例
_simple_grades_service: Optional[SimpleOptimizedGradesService] = None

async def get_simple_optimized_grades_service() -> SimpleOptimizedGradesService:
    """獲取簡化版優化成績服務"""
    global _simple_grades_service
    if _simple_grades_service is None:
        _simple_grades_service = SimpleOptimizedGradesService()
        await _simple_grades_service._init_session_pool()
    return _simple_grades_service
