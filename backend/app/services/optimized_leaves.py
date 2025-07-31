# -*- coding: utf-8 -*-
"""
優化的請假查詢服務

使用異步HTTP請求和連接池來提升請假查詢效能：
- aiohttp 異步HTTP客戶端
- HTTP連接池重用
- 並行請求處理
- 智能快取策略
- 優化的session管理
"""

import aiohttp
import asyncio
import json
import time
import ssl
import certifi
from datetime import datetime
from typing import Optional, Dict, Any, List
from bs4 import BeautifulSoup
import re

from app.services.session_manager import session_manager
from app.core.database import redis_client
from app.core.config import settings

class OptimizedLeavesService:
    """優化的請假查詢服務"""
    
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.leaves_url = f"{self.base_url}/Student/Absenteeism"
        
        # HTTP連接池配置
        self.connector_limit = 8
        self.connector_limit_per_host = 4
        self.timeout = aiohttp.ClientTimeout(total=6, connect=2)  # 更短的超時時間
        
        # 快取過期時間（秒）- 增加到 30 分鐘
        self.cache_expire_time = 1800  # 30分鐘
        
        # 重試配置
        self.max_retries = 2
        self.retry_delay = 0.5
        
        # SSL配置
        self.ssl_context = ssl.create_default_context(cafile=certifi.where())
        self.ssl_context.check_hostname = False
        self.ssl_context.verify_mode = ssl.CERT_NONE
    
    async def _create_session(self) -> aiohttp.ClientSession:
        """創建優化的HTTP session"""
        connector = aiohttp.TCPConnector(
            limit=self.connector_limit,
            limit_per_host=self.connector_limit_per_host,
            ssl=self.ssl_context,
            keepalive_timeout=30,
            enable_cleanup_closed=True
        )
        
        headers = {
            "Host": "mobile.nkust.edu.tw",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-TW,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0"
        }
        
        return aiohttp.ClientSession(
            connector=connector,
            timeout=self.timeout,
            headers=headers
        )
    
    def _get_cache_key(self, student_id: str, academic_year: str, semester: str) -> str:
        """生成快取鍵值"""
        return f"leaves_cache_v2:{student_id}:{academic_year}:{semester}"
    
    async def _get_cached_leaves(self, student_id: str, academic_year: str, semester: str) -> Optional[str]:
        """從快取中獲取請假記錄"""
        try:
            cache_key = self._get_cache_key(student_id, academic_year, semester)
            cached_data = redis_client.get(cache_key)
            if cached_data:
                print(f"✅ 從快取中獲取請假記錄: {student_id}")
                if isinstance(cached_data, bytes):
                    return cached_data.decode('utf-8')
                return cached_data
            return None
        except Exception as e:
            print(f"⚠️ 讀取快取時發生錯誤: {e}")
            return None
    
    async def _cache_leaves(self, student_id: str, academic_year: str, semester: str, data: str):
        """將請假記錄存入快取"""
        try:
            cache_key = self._get_cache_key(student_id, academic_year, semester)
            redis_client.set(cache_key, data, ex=self.cache_expire_time)
            print(f"✅ 請假記錄已存入快取: {student_id} (過期時間: {self.cache_expire_time}秒)")
        except Exception as e:
            print(f"⚠️ 存入快取時發生錯誤: {e}")
    
    async def _fetch_leaves_with_session_async(self, cookies: Dict[str, str], 
                                             academic_year: str, semester: str, 
                                             student_id: str) -> Optional[str]:
        """使用已驗證的session異步獲取請假資料"""
        session = await self._create_session()
        
        try:
            print(f"🔍 使用異步HTTP查詢請假記錄: {student_id}")
            
            # 設定cookies
            cookie_jar = aiohttp.CookieJar()
            for name, value in cookies.items():
                cookie_jar.update_cookies({name: value})
            session._cookie_jar = cookie_jar
            
            # 第一步：發送GET請求獲取請假頁面
            print(f"   正在發送異步GET請求: {self.leaves_url}")
            
            async with session.get(self.leaves_url, allow_redirects=True) as get_response:
                if get_response.status != 200:
                    print(f"❌ GET 請求失敗，狀態碼: {get_response.status}")
                    return None
                
                html_content = await get_response.text()
                
                # 解析GET響應以獲取表單token
                soup = BeautifulSoup(html_content, 'html.parser')
                
                # 查找RequestVerificationToken
                token_input = soup.find('input', {'name': '__RequestVerificationToken'})
                verification_token = token_input.get('value') if token_input else None
                
                if verification_token:
                    print(f"   找到 RequestVerificationToken: {verification_token[:20]}...")
            
            # 第二步：發送POST請求，包含學期選擇
            yms_value = f"{academic_year}-{semester}"
            print(f"   準備發送異步POST請求，Yms參數: {yms_value}")
            
            # 準備POST數據
            post_data = {
                'Yms': yms_value
            }
            
            # 如果有token，添加到POST數據中
            if verification_token:
                post_data['__RequestVerificationToken'] = verification_token
            
            # 更新headers為POST請求
            post_headers = {
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": "https://mobile.nkust.edu.tw",
                "Referer": self.leaves_url
            }
            
            # 發送POST請求
            print(f"   正在發送異步POST請求: {self.leaves_url}")
            
            async with session.post(
                self.leaves_url, 
                data=post_data,
                headers=post_headers,
                allow_redirects=True
            ) as response:
                
                print(f"   POST 響應狀態碼: {response.status}")
                
                if response.status == 200:
                    response_text = await response.text()
                    print(f"   響應內容長度: {len(response_text)} 字符")
                    
                    # 驗證回應內容
                    validation_result = self._validate_leaves_content(response_text, student_id)
                    
                    if validation_result['is_valid']:
                        print("✅ 成功獲取請假記錄內容")
                        print(f"   驗證結果: {validation_result['message']}")
                        
                        # 更新session最後驗證時間
                        session_manager.update_last_validated(student_id)
                        print(f"✅ Session驗證時間已更新: {student_id}")
                        
                        # 快取請假記錄
                        await self._cache_leaves(student_id, academic_year, semester, response_text)
                        
                        return response_text
                    else:
                        print(f"❌ {validation_result['message']}")
                        if validation_result.get('auth_error'):
                            print("   標記 session 為無效")
                            session_manager.invalidate_session(student_id)
                            print(f"⚠️ Session已標記為無效: {student_id}")
                        return None
                else:
                    print(f"❌ 獲取請假記錄失敗，狀態碼: {response.status}")
                    return None
                    
        except Exception as e:
            print(f"❌ 異步獲取請假記錄時發生錯誤: {str(e)}")
            return None
        finally:
            await session.close()
    
    def _validate_leaves_content(self, html_content: str, student_id: str) -> Dict[str, Any]:
        """驗證請假記錄內容是否有效"""
        try:
            if not html_content or len(html_content) < 100:
                return {
                    'is_valid': False,
                    'message': '內容為空或過短',
                    'auth_error': False
                }
            
            # 檢查是否包含登入頁面指標
            login_indicators = [
                "請先登入", "請重新登入", "登入系統", "重新登入",
                "login.aspx", "Login.aspx", "驗證碼", "captcha",
                "帳號密碼", "學號密碼", "輸入帳號", "輸入密碼"
            ]
            
            login_detected = False
            for indicator in login_indicators:
                if indicator in html_content:
                    login_detected = True
                    break
            
            # 額外檢查：如果包含密碼輸入框，很可能是登入頁面
            if not login_detected:
                password_input_patterns = [
                    'type="password"', 'input.*password', 'name="password"',
                    'id="password"', 'placeholder.*密碼', 'placeholder.*Password'
                ]
                for pattern in password_input_patterns:
                    if re.search(pattern, html_content, re.IGNORECASE):
                        login_detected = True
                        break
            
            if login_detected:
                return {
                    'is_valid': False,
                    'message': '認證失敗: 檢測到登入頁面',
                    'auth_error': True
                }
            
            # 檢查請假記錄有效內容
            leaves_indicators = [
                "請假", "缺勤", "出勤", "曠課", "假別", "請假記錄",
                "假單", "假單編號", "請假日期", "請假時間", "請假節次",
                "事假", "病假", "公假", "喪假", "婚假", "產假",
                "總請假", "請假統計", "缺曠查詢",
                "Student/Absenteeism", "datatable", "請假查詢", "table-responsive"
            ]
            
            found_indicators = []
            for indicator in leaves_indicators:
                if indicator in html_content:
                    found_indicators.append(indicator)
            
            # 檢查是否包含表格結構
            if any(pattern in html_content for pattern in ["<table", "table class", "<tr>", "<td>"]):
                found_indicators.append("包含表格結構")
            
            # 只要找到2個或以上有效指標就認為是有效請假頁面
            if len(found_indicators) >= 2:
                return {
                    'is_valid': True,
                    'message': f'有效請假內容，包含: {", ".join(found_indicators)}',
                    'auth_error': False
                }
            else:
                return {
                    'is_valid': False,
                    'message': f'請假內容無效，僅找到: {", ".join(found_indicators) if found_indicators else "無"}',
                    'auth_error': False
                }
                
        except Exception as e:
            print(f"❌ 驗證請假記錄內容時發生錯誤: {str(e)}")
            return {
                'is_valid': False,
                'message': f'驗證過程發生錯誤: {str(e)}',
                'auth_error': False
            }
    
    async def get_leaves_async(self, student_id: str, academic_year: str = None, 
                              semester: str = None) -> Optional[str]:
        """
        異步查詢請假記錄
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            請假記錄 HTML 內容，如果失敗則返回 None
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        start_time = time.time()
        
        try:
            print(f"📝 開始異步查詢請假記錄 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 從快取中獲取請假記錄
            cached_leaves = await self._get_cached_leaves(student_id, academic_year, semester)
            if cached_leaves:
                elapsed = time.time() - start_time
                print(f"✅ 快取命中，直接返回請假記錄 ({elapsed:.2f}秒)")
                return cached_leaves
            
            # 從 session 管理器獲取 session 資料
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 未找到學生 {student_id} 的 session 資料")
                return None
            
            # 檢查 session 是否存在且有效
            if not session_info.get('is_active'):
                print(f"❌ 學生 {student_id} 的 session 不存在或已無效")
                return None
            
            # 獲取session資料
            session_data = session_manager.get_session_data(student_id)
            if not session_data:
                print(f"❌ 未找到學生 {student_id} 的 session 資料")
                return None
            
            # 檢查mobile_portal的cookies
            mobile_portal_data = session_data.get('mobile_portal')
            if not mobile_portal_data:
                print(f"❌ 未找到學生 {student_id} 的 mobile portal 資料")
                return None
            
            # 如果mobile_portal_data是字串，嘗試解析
            if isinstance(mobile_portal_data, str):
                try:
                    mobile_portal_data = json.loads(mobile_portal_data)
                except json.JSONDecodeError:
                    print(f"❌ 無法解析 mobile portal 資料")
                    return None
            
            # 獲取cookies
            mobile_cookies = mobile_portal_data.get('cookies', {})
            if not mobile_cookies:
                print(f"❌ 未找到學生 {student_id} 的 mobile portal cookies")
                return None
            
            print(f"✅ 成功從 mobile_portal 獲取 cookies: {len(mobile_cookies)} 個")
            
            # 使用異步方法獲取請假記錄（帶重試機制）
            result = None
            for attempt in range(self.max_retries + 1):
                try:
                    result = await self._fetch_leaves_with_session_async(
                        mobile_cookies, academic_year, semester, student_id
                    )
                    if result:
                        break
                except Exception as e:
                    print(f"⚠️ 查詢嘗試 {attempt + 1} 失敗: {e}")
                    if attempt < self.max_retries:
                        await asyncio.sleep(self.retry_delay)
                    else:
                        raise
            
            elapsed = time.time() - start_time
            if result:
                print(f"⚡ 異步請假查詢完成: {elapsed:.2f}秒")
            else:
                print(f"❌ 異步請假查詢失敗: {elapsed:.2f}秒")
            
            return result
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"❌ 異步查詢請假記錄時發生錯誤: {str(e)} ({elapsed:.2f}秒)")
            return None
    
    def get_leaves_sync(self, student_id: str, academic_year: str = None, 
                       semester: str = None) -> Optional[str]:
        """
        同步封裝的異步請假查詢方法
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            請假記錄 HTML 內容，如果失敗則返回 None
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        try:
            return loop.run_until_complete(
                self.get_leaves_async(student_id, academic_year, semester)
            )
        except Exception as e:
            print(f"❌ 同步請假查詢失敗: {e}")
            return None
    
    async def batch_get_leaves_async(self, requests: List[Dict[str, str]]) -> Dict[str, Optional[str]]:
        """
        批量異步查詢請假記錄
        
        Args:
            requests: [{"student_id": "xxx", "academic_year": "113", "semester": "2"}, ...]
            
        Returns:
            {f"{student_id}_{academic_year}_{semester}": html_content or None, ...}
        """
        print(f"🔄 開始批量異步查詢請假記錄: {len(requests)} 個請求")
        start_time = time.time()
        
        # 創建所有查詢任務
        tasks = []
        for req in requests:
            student_id = req['student_id']
            academic_year = req.get('academic_year', '113')
            semester = req.get('semester', '2')
            
            task = self.get_leaves_async(student_id, academic_year, semester)
            key = f"{student_id}_{academic_year}_{semester}"
            tasks.append((key, task))
        
        # 並行執行所有查詢
        results = {}
        completed_tasks = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)
        
        for i, (key, _) in enumerate(tasks):
            result = completed_tasks[i]
            if isinstance(result, Exception):
                print(f"❌ {key} 查詢失敗: {result}")
                results[key] = None
            else:
                results[key] = result
        
        elapsed = time.time() - start_time
        success_count = sum(1 for v in results.values() if v is not None)
        print(f"⚡ 批量查詢完成: {success_count}/{len(requests)} 成功, 耗時 {elapsed:.2f}秒")
        
        return results

# 創建全局實例
optimized_leaves_service = OptimizedLeavesService()
