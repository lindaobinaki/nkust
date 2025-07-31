import requests
import urllib3
import ddddocr
from typing import Optional, Tuple
import base64
import json
import time
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class NKUSTMobileService:
    """高科大行動版網站登入服務"""
    
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.login_page_url = f"{self.base_url}/"
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7,zh-CN;q=0.6",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
    
    def get_login_form_data(self, session: requests.Session) -> dict:
        """取得登入表單的必要資料"""
        try:
            response = session.get(self.login_page_url, headers=self.headers, verify=False, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 查找登入表單
            login_form = soup.find('form')
            if not login_form:
                raise Exception("找不到登入表單")
            
            # 取得表單的action URL
            form_action = login_form.get('action', '/')
            if form_action == '/':
                form_action = self.base_url + '/'
            elif form_action.startswith('/'):
                form_action = self.base_url + form_action
            elif not form_action.startswith('http'):
                form_action = self.base_url + '/' + form_action
            
            # 查找隱藏欄位，特別是 RequestVerificationToken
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
            
            return {
                'action_url': form_action,
                'username_field': 'Account',
                'password_field': 'Password', 
                'hidden_fields': hidden_fields,
                'verification_token': verification_token
            }
            
        except Exception as e:
            raise Exception(f"分析登入表單失敗: {str(e)}")
    
    def login(self, student_id: str, password: str) -> Optional[str]:
        """
        登入高科大行動版網站
        
        Args:
            student_id: 學號
            password: 密碼
            
        Returns:
            成功返回session cookies的JSON字串，失敗返回None
        """
        session = requests.Session()
        
        try:
            # 步驟1: 訪問登入頁面並分析表單
            print(f"🔄 正在訪問行動版登入頁面...")
            form_data = self.get_login_form_data(session)
            
            print(f"🔍 找到登入表單: {form_data['action_url']}")
            print(f"🔍 使用者名稱欄位: {form_data['username_field']}")
            print(f"🔍 密碼欄位: {form_data['password_field']}")
            if form_data['verification_token']:
                print(f"🔍 找到驗證Token: {form_data['verification_token'][:20]}...")
            
            # 步驟2: 準備登入表單資料
            login_data = {
                'Account': student_id,
                'Password': password,
                **form_data['hidden_fields']  # 包含所有隱藏欄位
            }
            
            # 更新Headers以匹配真實請求
            login_headers = {
                **self.headers,
                "Referer": self.login_page_url,
                "Origin": self.base_url,
                "Content-Type": "application/x-www-form-urlencoded",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate", 
                "Sec-Fetch-Site": "same-origin",
                "Sec-Fetch-User": "?1",
                "Cache-Control": "max-age=0"
            }
            
            # 步驟3: 執行登入
            print(f"🔄 正在執行登入...")
            login_response = session.post(
                form_data['action_url'],
                data=login_data,
                headers=login_headers,
                verify=False,
                timeout=15,
                allow_redirects=True
            )
            login_response.raise_for_status()
            
            # 步驟4: 檢查登入結果
            current_url = login_response.url
            response_text = login_response.text.lower()
            
            print(f"🔗 登入後URL: {current_url}")
            print(f"📊 HTTP狀態碼: {login_response.status_code}")
            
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
                print(f"🔗 當前URL: {current_url}")
                
                # 返回session cookies和headers
                session_data = {
                    'cookies': dict(session.cookies),
                    'headers': self.headers,
                    'current_url': current_url
                }
                
                # 觸發請假記錄預載快取
                try:
                    from app.services.leaves import leaves_service
                    leaves_service.preload_cache_async(student_id)
                    print(f"🚀 已觸發請假記錄預載快取: {student_id}")
                except Exception as e:
                    print(f"⚠️ 觸發預載快取失敗: {e}")
                
                return json.dumps(session_data, ensure_ascii=False)
            else:
                print(f"❌ 行動版登入失敗")
                print(f"🔗 當前URL: {current_url}")
                print(f"🔍 成功指標: {[i for i, indicator in enumerate(success_indicators) if indicator]}")
                print(f"⚠️ 失敗指標: {[i for i, indicator in enumerate(failure_indicators) if indicator]}")
                print(f"📄 回應內容片段: {response_text[:200]}...")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"❌ 網路請求錯誤: {str(e)}")
            return None
        except Exception as e:
            print(f"❌ 登入過程發生錯誤: {str(e)}")
            return None
        finally:
            session.close()
    
    def validate_session(self, session_token: str) -> bool:
        """驗證session是否仍然有效 - 避免重定向循環"""
        try:
            session_data = json.loads(session_token)
            cookies = session_data.get('cookies', {})
            
            session = requests.Session()
            session.cookies.update(cookies)
            
            # 增加重試機制，處理網路逾時問題
            max_attempts = 2
            for attempt in range(max_attempts):
                try:
                    # 關鍵修改：不允許自動重定向，避免循環
                    test_response = session.get(
                        f"{self.base_url}/Home/Index",
                        headers=self.headers,
                        verify=False,
                        timeout=15,  # 增加逾時時間到15秒
                        allow_redirects=False  # 關鍵：禁用自動重定向
                    )
                    break  # 成功則跳出重試循環
                    
                except requests.exceptions.Timeout:
                    if attempt < max_attempts - 1:
                        print(f"⚠️ 網路逾時，正在重試... (嘗試 {attempt + 1}/{max_attempts})")
                        time.sleep(2)  # 等待2秒後重試
                        continue
                    else:
                        print(f"❌ 網路連線逾時，已重試 {max_attempts} 次")
                        return False  # 重試失敗，認為 session 可能無效
                        
                except requests.exceptions.ConnectionError:
                    print(f"❌ 網路連線錯誤，無法連接到伺服器")
                    return False  # 連線錯誤，認為 session 無效
            
            # 如果直接返回200，表示session有效
            if test_response.status_code == 200:
                return True
            
            # 如果返回302重定向，檢查重定向目標
            elif test_response.status_code == 302:
                redirect_location = test_response.headers.get('location', '')
                
                # 如果重定向到登入頁面，表示session無效
                if (not redirect_location or 
                    redirect_location == '/' or 
                    'login' in redirect_location.lower()):
                    return False
                
                # 其他重定向可能是正常的，認為session有效
                return True
            
            # 401或403表示認證失敗
            elif test_response.status_code in [401, 403]:
                return False
            
            # 其他狀態碼，可能是暫時的問題，認為session可能仍有效
            else:
                return True
            
        except Exception as e:
            print(f"❌ 驗證行動版session錯誤: {str(e)}")
            return False

    def get_user_info(self, session_token: str) -> Optional[dict]:
        """取得使用者基本資訊"""
        try:
            session_data = json.loads(session_token)
            cookies = session_data.get('cookies', {})
            
            session = requests.Session()
            session.cookies.update(cookies)
            
            response = session.get(
                f"{self.base_url}/Home/Index",
                headers=self.headers,
                verify=False,
                timeout=10,
                allow_redirects=False
            )
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 從頁面中提取用戶資訊
                user_info = {
                    'name': '待爬取',
                    'student_id': '待爬取',
                    'department': '待爬取',
                    'class_name': '待爬取'
                }
                
                return user_info
            else:
                print(f"❌ 無法取得用戶資訊，狀態碼: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ 取得行動版用戶資訊錯誤: {str(e)}")
            return None

nkust_mobile_service = NKUSTMobileService()
