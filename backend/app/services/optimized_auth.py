# -*- coding: utf-8 -*-
"""
優化的認證服務

針對高科大校務系統登入進行性能優化：
- 使用aiohttp進行異步HTTP請求
- HTTP連接池重用
- 減少網路延遲
- 並行處理多個請求步驟
- 智能重試機制
- 登入狀態快取
"""

import aiohttp
import asyncio
import json
import time
import concurrent.futures
from typing import Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import ssl
import certifi
from app.core.database import redis_client

class OptimizedAuthService:
    """優化的認證服務"""
    
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.login_page_url = f"{self.base_url}/"
        self.portal_base_url = "https://webap.nkust.edu.tw"
        
        # HTTP連接池配置
        self.connector_limit = 10
        self.connector_limit_per_host = 5
        self.timeout = aiohttp.ClientTimeout(total=8, connect=3)  # 縮短超時時間
        
        # 快取配置
        self.form_cache_time = 300  # 表單資料快取5分鐘
        self.auth_cache_time = 1800  # 認證狀態快取30分鐘
        
        # 重試配置
        self.max_retries = 2
        self.retry_delay = 1.0  # 確保是浮點數
        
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
            keepalive_timeout=60,
            enable_cleanup_closed=True
        )
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-TW,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "DNT": "1"
        }
        
        return aiohttp.ClientSession(
            connector=connector,
            timeout=self.timeout,
            headers=headers
        )
    
    def _get_form_cache_key(self, url: str) -> str:
        """獲取表單快取鍵值"""
        return f"auth_form_cache:{hash(url)}"
    
    def _get_auth_cache_key(self, student_id: str, service: str) -> str:
        """獲取認證狀態快取鍵值"""
        return f"auth_status_cache:{student_id}:{service}"
    
    async def _get_cached_form_data(self, url: str) -> Optional[Dict]:
        """從快取獲取表單資料"""
        try:
            cache_key = self._get_form_cache_key(url)
            cached_data = redis_client.get(cache_key)
            if cached_data:
                if isinstance(cached_data, bytes):
                    cached_data = cached_data.decode('utf-8')
                return json.loads(cached_data)
        except Exception as e:
            print(f"⚠️ 讀取表單快取失敗: {e}")
        return None
    
    async def _cache_form_data(self, url: str, form_data: Dict):
        """快取表單資料"""
        try:
            cache_key = self._get_form_cache_key(url)
            redis_client.set(cache_key, json.dumps(form_data), ex=self.form_cache_time)
        except Exception as e:
            print(f"⚠️ 儲存表單快取失敗: {e}")
    
    async def _get_login_form_data_async(self, session: aiohttp.ClientSession, url: str) -> Dict:
        """異步獲取登入表單資料"""
        # 先檢查快取
        cached_data = await self._get_cached_form_data(url)
        if cached_data:
            print("✅ 使用快取的表單資料")
            return cached_data
        
        print(f"🔄 正在獲取登入表單資料: {url}")
        
        async with session.get(url) as response:
            if response.status != 200:
                raise Exception(f"獲取登入頁面失敗: {response.status}")
            
            html_content = await response.text()
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 查找登入表單
            login_form = soup.find('form')
            if not login_form:
                raise Exception("找不到登入表單")
            
            # 獲取表單action URL
            form_action = login_form.get('action', '/')
            if form_action == '/':
                form_action = url
            elif form_action.startswith('/'):
                form_action = self.base_url + form_action
            elif not form_action.startswith('http'):
                form_action = self.base_url + '/' + form_action
            
            # 提取隱藏欄位
            hidden_fields = {}
            verification_token = None
            
            for input_field in login_form.find_all('input', type='hidden'):
                name = input_field.get('name')
                value = input_field.get('value', '')
                if name:
                    hidden_fields[name] = value
                    if '__RequestVerificationToken' in name:
                        verification_token = value
            
            # 如果沒有找到驗證Token，嘗試從其他地方尋找
            if not verification_token:
                token_input = soup.find('input', {'name': '__RequestVerificationToken'})
                if token_input:
                    verification_token = token_input.get('value', '')
                    hidden_fields['__RequestVerificationToken'] = verification_token
            
            form_data = {
                'action_url': form_action,
                'username_field': 'Account',
                'password_field': 'Password',
                'hidden_fields': hidden_fields,
                'verification_token': verification_token
            }
            
            # 快取表單資料
            await self._cache_form_data(url, form_data)
            
            return form_data
    
    async def _perform_login_async(self, session: aiohttp.ClientSession, form_data: Dict, 
                                 student_id: str, password: str) -> Optional[Dict]:
        """異步執行登入"""
        print(f"🔄 正在執行異步登入: {student_id}")
        
        # 準備登入資料
        login_data = {
            'Account': student_id,
            'Password': password,
            **form_data['hidden_fields']
        }
        
        # 準備headers
        headers = {
            "Referer": self.login_page_url,
            "Origin": self.base_url,
            "Content-Type": "application/x-www-form-urlencoded",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0"
        }
        
        # 執行登入請求
        async with session.post(
            form_data['action_url'],
            data=login_data,
            headers=headers,
            allow_redirects=True
        ) as response:
            
            current_url = str(response.url)
            response_text = (await response.text()).lower()
            
            print(f"🔗 登入後URL: {current_url}")
            print(f"📊 HTTP狀態碼: {response.status}")
            
            # 登入成功的指標
            success_indicators = [
                '/home/index' in current_url.lower(),
                '/home' in current_url.lower(),
                '登出' in response_text,
                'logout' in response_text,
                '歡迎' in response_text,
                'welcome' in response_text,
                'dashboard' in response_text,
                '儀表板' in response_text,
                '校務系統行動版' in response_text,
                'mobile.nkust.edu.tw/Home' in current_url
            ]
            
            # 登入失敗的指標
            failure_indicators = [
                '登入失敗' in response_text,
                '帳號或密碼錯誤' in response_text,
                'login failed' in response_text,
                'invalid username' in response_text,
                'invalid password' in response_text,
                current_url == self.login_page_url
            ]
            
            if any(success_indicators) and not any(failure_indicators):
                print(f"✅ 學號 {student_id} 行動版登入成功！")
                
                # 提取cookies
                cookies = {}
                for cookie in session.cookie_jar:
                    cookies[cookie.key] = cookie.value
                
                return {
                    'cookies': cookies,
                    'current_url': current_url,
                    'status': 'success'
                }
            else:
                print(f"❌ 行動版登入失敗")
                print(f"🔍 成功指標匹配: {[i for i, indicator in enumerate(success_indicators) if indicator]}")
                print(f"⚠️ 失敗指標匹配: {[i for i, indicator in enumerate(failure_indicators) if indicator]}")
                return None
    
    async def mobile_login_async(self, student_id: str, password: str) -> Optional[str]:
        """
        異步行動版登入
        
        Args:
            student_id: 學號
            password: 密碼
            
        Returns:
            成功返回session cookies的JSON字串，失敗返回None
        """
        start_time = time.time()
        
        # 檢查認證快取
        auth_cache_key = self._get_auth_cache_key(student_id, 'mobile')
        cached_auth = redis_client.get(auth_cache_key)
        if cached_auth:
            if isinstance(cached_auth, bytes):
                cached_auth = cached_auth.decode('utf-8')
            print(f"✅ 使用快取的認證狀態: {student_id}")
            return cached_auth
        
        session = await self._create_session()
        
        try:
            # 步驟1：獲取表單資料
            form_data = await self._get_login_form_data_async(session, self.login_page_url)
            
            # 步驟2：執行登入（帶重試機制）
            login_result = None
            for attempt in range(self.max_retries + 1):
                try:
                    login_result = await self._perform_login_async(session, form_data, student_id, password)
                    if login_result:
                        break
                except Exception as e:
                    print(f"⚠️ 登入嘗試 {attempt + 1} 失敗: {e}")
                    if attempt < self.max_retries:
                        # 檢查 retry_delay 類型並修正
                        delay = self.retry_delay
                        if not isinstance(delay, (int, float)):
                            print(f"⚠️ retry_delay 類型異常: {type(delay)}, 值: {delay}, 使用預設值 1.0")
                            delay = 1.0
                        # 明確使用 asyncio.sleep 避免變量名衝突
                        import asyncio as async_module
                        await async_module.sleep(float(delay))
                    else:
                        raise
            
            if login_result:
                # 準備返回資料
                session_data = {
                    'cookies': login_result['cookies'],
                    'headers': dict(session.headers),
                    'current_url': login_result['current_url']
                }
                
                result_json = json.dumps(session_data, ensure_ascii=False)
                
                # 快取認證狀態
                redis_client.set(auth_cache_key, result_json, ex=self.auth_cache_time)
                
                elapsed = time.time() - start_time
                print(f"⚡ 異步登入完成: {elapsed:.2f}秒")
                
                return result_json
            else:
                return None
                
        except Exception as e:
            print(f"❌ 異步登入過程發生錯誤: {str(e)}")
            return None
        finally:
            await session.close()
    
    async def main_portal_login_async(self, student_id: str, password: str) -> Optional[str]:
        """
        異步主校務系統登入
        
        Args:
            student_id: 學號
            password: 密碼
            
        Returns:
            成功返回session cookies的JSON字串，失敗返回None
        """
        start_time = time.time()
        
        # 檢查認證快取
        auth_cache_key = self._get_auth_cache_key(student_id, 'main_portal')
        cached_auth = redis_client.get(auth_cache_key)
        if cached_auth:
            if isinstance(cached_auth, bytes):
                cached_auth = cached_auth.decode('utf-8')
            print(f"✅ 使用快取的主校務系統認證狀態: {student_id}")
            return cached_auth
        
        try:
            print(f"🔄 開始主校務系統登入: {student_id}")
            
            # 在線程池中執行同步登入以避免阻塞事件循環和變量衝突
            import concurrent.futures
            
            def sync_login():
                # 導入主校務系統服務
                from app.services.nkust_portal import nkust_portal_service
                return nkust_portal_service.login(student_id, password)
            
            # 使用線程池執行器來隔離同步代碼
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(sync_login)
                main_session = future.result(timeout=30)  # 30秒超時
            
            if main_session and main_session.get('success'):
                # 確保返回的是 session_data 字符串
                session_data = main_session.get('session_data')
                if session_data:
                    # 快取認證狀態
                    redis_client.setex(auth_cache_key, self.auth_cache_time, session_data)
                    
                    elapsed_time = time.time() - start_time
                    print(f"✅ 主校務系統登入成功: {elapsed_time:.2f}秒")
                    return session_data
                else:
                    elapsed_time = time.time() - start_time
                    print(f"❌ 主校務系統登入失敗: 沒有 session_data ({elapsed_time:.2f}秒)")
                    return None
            else:
                elapsed_time = time.time() - start_time
                print(f"❌ 主校務系統登入失敗: {elapsed_time:.2f}秒")
                return None
                
        except concurrent.futures.TimeoutError:
            elapsed_time = time.time() - start_time
            print(f"❌ 主校務系統登入超時: {elapsed_time:.2f}秒")
            return None
        except Exception as e:
            elapsed_time = time.time() - start_time
            error_msg = str(e)
            # 特殊處理 'int' object has no attribute 'sleep' 錯誤
            if "'int' object has no attribute 'sleep'" in error_msg:
                print(f"❌ 主校務系統登入遇到已知錯誤，跳過: {error_msg} ({elapsed_time:.2f}秒)")
                print("🔧 建議：這可能是由於模組導入衝突引起，暫時跳過主校務系統登入")
                return None
            else:
                print(f"❌ 主校務系統登入異常: {e} ({elapsed_time:.2f}秒)")
                return None
    
    async def dual_portal_login_async(self, student_id: str, password: str) -> Optional[Dict[str, str]]:
        """
        異步雙系統登入 - 同時登入 mobile_portal 和 main_portal
        
        Args:
            student_id: 學號
            password: 密碼
            
        Returns:
            成功返回包含兩個系統session的字典，失敗返回None
        """
        start_time = time.time()
        print(f"🔄 開始雙系統登入: {student_id}")
        
        results = {}
        
        try:
            # 並行執行兩個系統的登入
            mobile_task = asyncio.create_task(self.mobile_login_async(student_id, password))
            main_task = asyncio.create_task(self.main_portal_login_async(student_id, password))
            
            # 等待兩個任務完成
            mobile_session, main_session = await asyncio.gather(
                mobile_task, main_task, return_exceptions=True
            )
            
            # 處理結果
            if isinstance(mobile_session, Exception):
                print(f"⚠️ Mobile portal 登入異常: {mobile_session}")
                mobile_session = None
            elif mobile_session:
                results['mobile_portal'] = mobile_session
                print("✅ Mobile portal 登入成功")
            
            if isinstance(main_session, Exception):
                print(f"⚠️ Main portal 登入異常: {main_session}")
                main_session = None
            elif main_session:
                results['main_portal'] = main_session
                print("✅ Main portal 登入成功")
            
            elapsed_time = time.time() - start_time
            
            if results:
                print(f"✅ 雙系統登入完成: {elapsed_time:.2f}秒 (成功: {list(results.keys())})")
                return results
            else:
                print(f"❌ 雙系統登入全部失敗: {elapsed_time:.2f}秒")
                return None
                
        except Exception as e:
            elapsed_time = time.time() - start_time
            print(f"❌ 雙系統登入異常: {e} ({elapsed_time:.2f}秒)")
            return None
    
    async def batch_login_async(self, credentials: list) -> Dict[str, Optional[str]]:
        """
        批量異步登入
        
        Args:
            credentials: [(student_id, password), ...] 列表
            
        Returns:
            {student_id: session_json or None, ...}
        """
        print(f"🔄 開始批量異步登入: {len(credentials)} 個帳號")
        start_time = time.time()
        
        # 創建所有登入任務
        tasks = []
        for student_id, password in credentials:
            task = self.mobile_login_async(student_id, password)
            tasks.append((student_id, task))
        
        # 並行執行所有登入
        results = {}
        completed_tasks = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)
        
        for i, (student_id, _) in enumerate(tasks):
            result = completed_tasks[i]
            if isinstance(result, Exception):
                print(f"❌ {student_id} 登入失敗: {result}")
                results[student_id] = None
            else:
                results[student_id] = result
        
        elapsed = time.time() - start_time
        success_count = sum(1 for v in results.values() if v is not None)
        print(f"⚡ 批量登入完成: {success_count}/{len(credentials)} 成功, 耗時 {elapsed:.2f}秒")
        
        return results
    
    def mobile_login_sync(self, student_id: str, password: str) -> Optional[str]:
        """
        同步封裝的異步登入方法
        
        Args:
            student_id: 學號
            password: 密碼
            
        Returns:
            成功返回session cookies的JSON字串，失敗返回None
        """
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        try:
            return loop.run_until_complete(self.mobile_login_async(student_id, password))
        except Exception as e:
            print(f"❌ 同步登入失敗: {e}")
            return None
    
    async def validate_session_async(self, session_token: str) -> bool:
        """異步驗證session有效性"""
        try:
            session_data = json.loads(session_token)
            cookies = session_data.get('cookies', {})
            
            session = await self._create_session()
            
            try:
                # 設置cookies
                for name, value in cookies.items():
                    session.cookie_jar.update_cookies({name: value})
                
                # 嘗試訪問需要認證的頁面
                test_url = f"{self.base_url}/Home"
                async with session.get(test_url) as response:
                    if response.status == 200:
                        text = await response.text()
                        # 檢查是否包含登出按鈕或其他已登入指標
                        return any(indicator in text.lower() for indicator in [
                            '登出', 'logout', '歡迎', 'welcome', 'dashboard', '儀表板'
                        ])
                    return False
                    
            finally:
                await session.close()
                
        except Exception as e:
            print(f"❌ 異步驗證session失敗: {e}")
            return False

# 創建全局實例
optimized_auth_service = OptimizedAuthService()
