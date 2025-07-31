# -*- coding: utf-8 -*-
"""
優化的異步成績查詢服務
使用連接池 + 快取機制 + 重試邏輯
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
from cachetools import TTLCache
from app.services.session_manager import session_manager

logger = logging.getLogger(__name__)

class OptimizedGradesService:
    """優化的異步成績查詢服務"""
    
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.grades_url = f"{self.base_url}/Student/Grades"
        
        # 快取配置
        self._cache = TTLCache(maxsize=500, ttl=300)  # 5分鐘快取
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
                limit=50,  # 總連接數限制
                limit_per_host=20,  # 每個主機連接數限制
                ttl_dns_cache=300,
                use_dns_cache=True,
                ssl=False  # 校務系統SSL問題
            )
            
            timeout = aiohttp.ClientTimeout(total=30, connect=10)
            
            self._session_pool = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            )
            logger.info("✅ 成績查詢服務連接池初始化完成")
    
    async def _cleanup_session_pool(self):
        """清理連接池"""
        if self._session_pool:
            await self._session_pool.close()
            self._session_pool = None
            logger.info("🧹 成績查詢服務連接池已清理")
    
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
                
                async with self._session_pool.request(method, url, **kwargs) as response:
                    # 更新統計
                    self.stats['total_requests'] += 1
                    response_time = time.time() - start_time
                    self.stats['avg_response_time'] = (
                        (self.stats['avg_response_time'] * (self.stats['total_requests'] - 1) + response_time) /
                        self.stats['total_requests']
                    )
                    
                    return response
                    
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                self.stats['errors'] += 1
                
                if attempt < max_retries:
                    wait_time = (2 ** attempt) * 0.5  # 指數退避
                    logger.warning(f"成績查詢請求失敗，{wait_time}秒後重試 ({attempt + 1}/{max_retries}): {e}")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"成績查詢請求最終失敗: {e}")
                    return None
        
        return None
    
    async def get_grades_async(self, student_id: str, academic_year: str = "113", 
                              semester: str = "2", use_cache: bool = True) -> Optional[Dict[str, Any]]:
        """
        異步獲取成績數據
        
        Args:
            student_id: 學號
            academic_year: 學年度
            semester: 學期
            use_cache: 是否使用快取
            
        Returns:
            成績數據字典或None
        """
        # 檢查快取
        cache_key = self._generate_cache_key(student_id, academic_year, semester)
        if use_cache and cache_key in self._cache:
            logger.info(f"📦 成績快取命中: {student_id}")
            self.stats['cache_hits'] += 1
            return self._cache[cache_key]
        
        try:
            logger.info(f"📊 開始異步查詢成績: {student_id} ({academic_year}-{semester})")
            
            # 確保連接池已初始化
            if not self._session_pool:
                await self._init_session_pool()
            
            # 獲取session數據
            session_info = session_manager.get_session(student_id)
            if not session_info or not session_info.get('is_active'):
                logger.error(f"❌ 學生 {student_id} session 無效")
                return None
            
            # 獲取session數據
            session_data = session_manager.get_session_data(student_id)
            mobile_portal_data = session_data.get('mobile_portal')
            
            if isinstance(mobile_portal_data, str):
                mobile_portal_data = json.loads(mobile_portal_data)
            
            mobile_cookies = mobile_portal_data.get('cookies', {})
            if not mobile_cookies:
                logger.error(f"❌ 未找到 {student_id} 的 mobile cookies")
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
            
            # 發送異步請求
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
                
                # 解析成績數據
                grades_data = self._parse_grades_html(html_content, student_id, academic_year, semester)
                
                # 快取結果
                if use_cache and grades_data:
                    self._cache[cache_key] = grades_data
                    logger.info(f"💾 成績數據已快取: {student_id}")
                
                return grades_data
                
            else:
                logger.warning(f"⚠️ 成績查詢響應異常: HTTP {response.status}")
                return None
                
        except Exception as e:
            logger.error(f"❌ 異步成績查詢失敗 {student_id}: {e}")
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
                if len(cols) >= 6:  # 確保有足夠的列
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
        """
        批量異步獲取成績
        
        Args:
            requests: 請求列表，每個包含 student_id, academic_year, semester
            max_concurrent: 最大並發數
            
        Returns:
            成績結果列表
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def fetch_single_grades(request_data: Dict[str, str]):
            async with semaphore:
                return await self.get_grades_async(**request_data)
        
        logger.info(f"🚀 開始批量查詢成績 ({len(requests)} 個請求，並發數: {max_concurrent})")
        
        tasks = [fetch_single_grades(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 處理異常
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"批量成績查詢異常 (請求 {i}): {result}")
                processed_results.append(None)
            else:
                processed_results.append(result)
        
        logger.info(f"✅ 批量成績查詢完成，成功: {sum(1 for r in processed_results if r is not None)}/{len(requests)}")
        return processed_results
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取服務統計信息"""
        return {
            **self.stats,
            'cache_size': len(self._cache),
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
            keys_to_remove = [k for k in self._cache.keys() if student_id in str(k)]
            for key in keys_to_remove:
                del self._cache[key]
            logger.info(f"🧹 已清除 {student_id} 的成績快取")
        else:
            # 清除所有快取
            self._cache.clear()
            logger.info("🧹 已清除所有成績快取")

# 全局優化成績服務實例
_optimized_grades_service: Optional[OptimizedGradesService] = None

async def get_optimized_grades_service() -> OptimizedGradesService:
    """獲取優化成績服務實例"""
    global _optimized_grades_service
    if _optimized_grades_service is None:
        _optimized_grades_service = OptimizedGradesService()
        await _optimized_grades_service._init_session_pool()
    return _optimized_grades_service
