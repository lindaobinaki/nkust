import requests
import urllib3
import ddddocr
from typing import Optional, Tuple
import base64
import json
from app.core.config import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class NKUSTPortalService:
    """高科大校務系統登入服務"""
    
    def __init__(self):
        self.base_url = "https://webap.nkust.edu.tw/nkust"
        self.login_page_url = f"{self.base_url}/index_main.html?1111"
        self.verify_code_url = f"{self.base_url}/validateCode.jsp"
        self.login_api_url = f"{self.base_url}/perchk.jsp"
        self.redirected_url = f"{self.base_url}/f_index.html"
        
        self.headers = {
            "Referer": self.login_page_url,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.93 Safari/537.36"
        }
    
    def fetch_captcha(self, session: requests.Session) -> Tuple[str, bytes]:
        """取得驗證碼並進行OCR辨識"""
        try:
            captcha_response = session.get(
                self.verify_code_url, 
                headers={**self.headers, "Referer": self.login_page_url}, 
                verify=False,
                timeout=4
            )
            captcha_response.raise_for_status()
            
            if not captcha_response.headers.get("Content-Type", "").startswith("image/"):
                raise Exception("取得的不是圖片格式")
            
            # 使用ddddocr進行驗證碼識別
            ocr = ddddocr.DdddOcr()
            code = ocr.classification(captcha_response.content)
            
            return code, captcha_response.content
            
        except Exception as e:
            raise Exception(f"取得驗證碼失敗: {str(e)}")
    
    def login(self, student_id: str, password: str) -> Optional[dict]:
        """
        登入高科大校務系統
        
        Args:
            student_id: 學號
            password: 密碼
            
        Returns:
            成功返回包含session和狀態的字典，失敗返回None
            返回格式: {
                "success": bool,
                "session_data": str,  # JSON字串
                "message": str,
                "password_expired": bool,
                "requires_password_change": bool
            }
        """
        session = requests.Session()
        
        try:
            # 步驟1: 訪問登入頁面
            print(f"🔄 正在訪問登入頁面...")
            session.get(self.login_page_url, verify=False, timeout=4)
            
            # 步驟2: 取得並辨識驗證碼
            print(f"🔄 正在取得驗證碼...")
            code, captcha_bytes = self.fetch_captcha(session)
            print(f"🔍 OCR辨識結果: {code}")
            
            # 步驟3: 準備登入表單資料
            form_data = {
                "uid": student_id,
                "pwd": password,
                "etxt_code": code
            }
            
            login_headers = {
                **self.headers,
                "Referer": self.login_page_url
            }
            
            # 步驟4: 執行登入
            print(f"🔄 正在執行登入...")
            login_response = session.post(
                self.login_api_url, 
                data=form_data, 
                headers=login_headers, 
                verify=False,
                timeout=6
            )
            login_response.raise_for_status()
            
            # 步驟5: 檢查登入結果
            response_text = login_response.text
            
            # 檢查密碼過期 - 檢測包含 HTML 標籤的密碼過期訊息
            import re
            password_expired_patterns = [
                r"配合本校資安政策，使用者每90天應更換一次通行碼",
                r"你的密碼已逾期，請更換密碼",
                r"<font[^>]*>.*?配合本校資安政策.*?</font>",
                r"<font[^>]*>.*?你的密碼已逾期.*?</font>"
            ]
            
            password_expired = any(re.search(pattern, response_text, re.IGNORECASE | re.DOTALL) 
                                 for pattern in password_expired_patterns)
            
            if password_expired:
                print(f"⚠️ 學號 {student_id} 密碼已過期，需要更換密碼")
                # 安全地擷取過期訊息片段
                try:
                    if '配合本校資安政策' in response_text:
                        start_pos = response_text.find('配合本校資安政策')
                        snippet = response_text[start_pos:start_pos+100]
                        print(f"🔍 檢測到的過期訊息片段: {snippet}")
                    else:
                        print(f"🔍 檢測到密碼過期相關訊息")
                except Exception as snippet_error:
                    print(f"🔍 檢測到密碼過期，但無法擷取訊息片段: {str(snippet_error)}")
                
                return {
                    "success": False,
                    "session_data": None,
                    "message": "密碼已過期，請至校務系統更換密碼",
                    "password_expired": True,
                    "requires_password_change": True
                }
            
            # 檢查正常登入成功
            if "top.location.href='f_index.html'" in response_text:
                print(f"✅ 學號 {student_id} 登入成功！")
                
                # 步驟6: 驗證 Portal 頁面存取權限
                portal_validation = self._validate_portal_access(session)
                
                if not portal_validation["success"]:
                    print(f"❌ 學號 {student_id} Portal 存取權限檢查失敗")
                    print(f"   Portal 頁面: {portal_validation['message']}")
                    
                    return {
                        "success": False,
                        "session_data": None,
                        "message": "Portal 存取權限檢查失敗，請聯絡系統管理員",
                        "password_expired": False,
                        "requires_password_change": False,
                        "validation_errors": {
                            "portal": portal_validation
                        }
                    }
                
                print(f"✅ 學號 {student_id} Portal 存取權限檢查通過")
                
                # 返回session cookies
                session_data = {
                    'cookies': dict(session.cookies),
                    'headers': self.headers
                }
                return {
                    "success": True,
                    "session_data": json.dumps(session_data, ensure_ascii=False),
                    "message": "登入成功",
                    "password_expired": False,
                    "requires_password_change": False
                }
            else:
                print(f"❌ 登入失敗，可能是帳號密碼錯誤或驗證碼識別錯誤")
                # 輸出回應內容以便調試
                print(f"回應內容: {response_text[:500]}...")
                return {
                    "success": False,
                    "session_data": None,
                    "message": "登入失敗，請檢查帳號密碼或稍後重試",
                    "password_expired": False,
                    "requires_password_change": False
                }
                
        except requests.exceptions.RequestException as e:
            print(f"❌ 網路請求錯誤: {str(e)}")
            return {
                "success": False,
                "session_data": None,
                "message": f"網路連線錯誤: {str(e)}",
                "password_expired": False,
                "requires_password_change": False
            }
        except Exception as e:
            print(f"❌ 登入過程發生錯誤: {str(e)}")
            return {
                "success": False,
                "session_data": None,
                "message": f"登入過程發生錯誤: {str(e)}",
                "password_expired": False,
                "requires_password_change": False
            }
        finally:
            session.close()
    
    def _validate_portal_access(self, session: requests.Session) -> dict:
        """驗證 portal 頁面是否可正常訪問"""
        try:
            portal_url = f"{self.base_url}/index_main.html?1111"
            print(f"🔍 驗證 Portal 頁面訪問: {portal_url}")
            
            response = session.get(
                portal_url,
                headers=self.headers,
                verify=False,
                timeout=4
            )
            
            # 檢查是否成功載入且沒有被重定向到登入頁面
            is_valid = (response.status_code == 200 and 
                       "index_main.html" in response.url and
                       "登入" not in response.text and
                       "login" not in response.text.lower())
            
            if is_valid:
                print(f"✅ Portal 頁面驗證正常")
                return {"success": True, "message": "Portal頁面正常", "status_code": response.status_code}
            else:
                print(f"❌ Portal 頁面驗證異常")
                return {"success": False, "message": "Portal頁面訪問異常，可能需要重新登入", "status_code": response.status_code}
            
        except Exception as e:
            print(f"❌ Portal 頁面驗證錯誤: {str(e)}")
            return {"success": False, "message": f"Portal頁面驗證錯誤: {str(e)}", "error": str(e)}
    
    def validate_session(self, session_token: str) -> bool:
        """驗證session是否仍然有效"""
        try:
            session_data = json.loads(session_token)
            cookies = session_data.get('cookies', {})
            
            if not cookies:
                print("❌ Session 驗證失敗: 沒有 cookies")
                return False
            
            session = requests.Session()
            session.cookies.update(cookies)
            
            print(f"🔍 驗證 session 有效性，使用 {len(cookies)} 個 cookies")
            
            # 嘗試訪問需要登入的頁面
            test_response = session.get(
                self.redirected_url,
                headers=self.headers,
                verify=False,
                timeout=4
            )
            
            print(f"🔍 驗證請求狀態碼: {test_response.status_code}")
            print(f"🔍 最終 URL: {test_response.url}")
            
            # 如果能正常訪問且沒有被重定向到登入頁面，則session有效
            is_valid = test_response.status_code == 200 and "index_main.html" not in test_response.url
            
            if is_valid:
                print("✅ Session 驗證成功")
            else:
                print("❌ Session 驗證失敗 - 可能已過期或被重定向")
                
            return is_valid
            
        except Exception as e:
            print(f"❌ 驗證session錯誤: {str(e)}")
            return False

nkust_portal_service = NKUSTPortalService()
