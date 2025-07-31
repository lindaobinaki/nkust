import requests
from bs4 import BeautifulSoup
from pypasser import reCaptchaV3  # 確保 pypasser 已安裝
from typing import Dict, Any, Optional
import re
import urllib.parse
from datetime import datetime
import base64

class StudentInfoCrawler:
    def __init__(self):
        self.login_url = "https://stdsys.nkust.edu.tw/student/Account/Login"
        self.query_url = "https://stdsys.nkust.edu.tw/student/Register/StudentDataQuery"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        self.anchor_url = None  # 將動態取得

    def _extract_recaptcha_anchor_url(self, html_content: str) -> Optional[str]:
        """
        從 HTML 內容中提取 reCaptcha anchor URL
        由於 iframe 是 JavaScript 動態生成的，改為尋找 data-sitekey 並手動建構 URL
        """
        try:
            print("ℹ️ [Crawler] 開始尋找 reCAPTCHA data-sitekey（iframe 為動態生成）...")
            soup = BeautifulSoup(html_content, "html.parser")
            
            # 尋找含有 data-sitekey 的元素
            recaptcha_element = soup.find(attrs={"data-sitekey": True})
            if recaptcha_element:
                sitekey = recaptcha_element.get("data-sitekey")
                if sitekey:
                    # 手動建構 anchor URL（基於觀察到的 iframe src 格式）
                    anchor_url = f"https://www.google.com/recaptcha/api2/anchor?ar=1&k={sitekey}&co=aHR0cHM6Ly9zdGRzeXMubmt1c3QuZWR1LnR3OjQ0Mw..&hl=zh-TW&v=GUGrl5YkSwpBsxsF3eY665Ye&size=invisible"
                    print(f"✅ [Crawler] 根據 data-sitekey 建構 anchor URL: {anchor_url}")
                    return anchor_url
            
            print("❌ [Crawler] 未能找到 data-sitekey 屬性")
            return None
            
        except Exception as e:
            print(f"❌ [Crawler] 提取 reCaptcha anchor URL 時發生錯誤: {e}")
            return None

    def get_student_info(self, student_id: str, password: str) -> Optional[Dict[str, Any]]:
        """
        登入並爬取學生詳細資訊。
        """
        # **重要**: 為每個學號創建獨立的 session，避免 session 重用造成的照片快取問題
        session = requests.Session()
        print(f"🔄 [Crawler] 為學號 {student_id} 創建獨立的爬蟲 session")

        try:
            # 1. 取得登入頁面的 __RequestVerificationToken 並自動提取 reCaptcha anchor URL
            print(f"ℹ️ [Crawler] 正在存取登入頁面: {self.login_url}")
            resp = session.get(self.login_url, headers=self.headers, timeout=10)
            resp.raise_for_status()
            
            soup = BeautifulSoup(resp.text, "html.parser")
            token_tag = soup.find("input", {"name": "__RequestVerificationToken"})
            if not token_tag:
                print("❌ [Crawler] 找不到 __RequestVerificationToken")
                return None
            token = token_tag["value"]            
            print("✅ [Crawler] 成功取得 __RequestVerificationToken")

            # 1.5. 自動提取 reCaptcha anchor URL
            print("ℹ️ [Crawler] 正在從登入頁面自動提取 reCaptcha anchor URL...")
            self.anchor_url = self._extract_recaptcha_anchor_url(resp.text)
            if not self.anchor_url:
                print("❌ [Crawler] 無法自動提取 reCaptcha anchor URL，無法繼續")
                return None

            # 2. 取得 reCaptcha token
            print(f"ℹ️ [Crawler] 正在取得 reCaptcha token from: {self.anchor_url}")
            try:
                recaptcha_token = reCaptchaV3(self.anchor_url)
                print("✅ [Crawler] 成功取得 reCaptcha token")
            except Exception as e_recaptcha:
                print(f"❌ [Crawler] 取得 reCaptcha token 失敗: {e_recaptcha}")
                print("ℹ️ [Crawler] 請檢查 pypasser 是否正常運作，或 reCaptcha 機制是否變更。")
                return None

            # 3. 組合登入資料
            login_data = {
                "usernameOrEmailAddress": student_id,
                "Password": password,
                "__RequestVerificationToken": token,
                "g-recaptcha-response": recaptcha_token
            }
            print(f"ℹ️ [Crawler] 準備登入，學號: {student_id}")

            # 4. 送出登入請求
            login_resp = session.post(self.login_url, data=login_data, headers=self.headers, timeout=15)
            login_resp.raise_for_status()
            
            # 5. 檢查登入是否成功
            if "student" not in login_resp.url and login_resp.status_code == 200:
                login_soup = BeautifulSoup(login_resp.text, "html.parser")
                error_message = login_soup.find("div", class_="alert-danger")
                if error_message:
                    print(f"❌ [Crawler] 登入失敗，網站訊息: {error_message.text.strip()}")
                    return None
                print(f"❌ [Crawler] 登入失敗，狀態碼: {login_resp.status_code}, URL: {login_resp.url}")
                return None

            print(f"✅ [Crawler] 登入成功! 目前 URL: {login_resp.url}")
            
            # 6. 取得學生資料查詢頁面
            print(f"ℹ️ [Crawler] 正在存取學生資料頁面: {self.query_url}")
            query_resp = session.get(self.query_url, headers=self.headers, timeout=10)
            query_resp.raise_for_status()
            
            # 7. 解析 HTML 並擷取所需資料
            soup_query = BeautifulSoup(query_resp.text, "html.parser")

            def get_data_from_page(label_text):
                label_tag = soup_query.find("label", string=lambda text: text and label_text in text.strip())
                if label_tag:
                    next_span = label_tag.find_next_sibling("span", class_="fielddata")
                    if next_span:
                        return next_span.text.strip()
                return "未找到資料"
            
            student_info_extracted = {
                "姓名": get_data_from_page("姓　　名："),
                "學制": get_data_from_page("學　　制："),
                "科系": get_data_from_page("科　　系："),
                "班級": get_data_from_page("班　　級："),
                "學號": get_data_from_page("學　　號："),
                "在學狀態": get_data_from_page("在學狀態：")
            }
            
            # 8. 擷取學生大頭照
            print("ℹ️ [Crawler] 正在擷取學生大頭照...")
            photo_data = self._extract_student_photo(session, soup_query)
            if photo_data:
                student_info_extracted["大頭照"] = photo_data
                print("✅ [Crawler] 成功擷取學生大頭照")
            else:
                print("❌ [Crawler] 未能擷取學生大頭照")
                student_info_extracted["大頭照"] = None
            
            # 檢查是否真的有抓到資料（排除照片欄位，因為照片可能為 None）
            basic_data_fields = ["姓名", "學制", "科系", "班級", "學號", "在學狀態"]
            if all(student_info_extracted.get(field) == "未找到資料" for field in basic_data_fields):
                print(f"❌ [Crawler] 未能從頁面擷取到任何學生資料，HTML 結構可能已變更。")
                return None            
            print(f"✅ [Crawler] 成功擷取學生資料")
            
            # 添加提取時間
            extraction_time = datetime.now().isoformat()
            
            # 將爬取到的資料與學期等資訊整合
            final_student_data = {
                "basic_info": student_info_extracted,
                "academic_year": "113",
                "semester_number": "2",
                "full_semester_year": "113學年度 第2學期",
                "semester": "下學期",
                "extraction_source": "stdsys_student_data_query_crawler",
                "extraction_time": extraction_time,
                "target_student_id": student_id,  # **重要**: 添加目標學號以便驗證資料歸屬
                "photo": student_info_extracted.get("大頭照")  # 照片資料
            }
            
            # **驗證**: 確保爬取的學號與目標學號一致
            extracted_student_id = student_info_extracted.get("學號", "").strip()
            if extracted_student_id and extracted_student_id != student_id:
                print(f"⚠️ [Crawler] 警告：爬取到的學號 {extracted_student_id} 與目標學號 {student_id} 不一致！")
                print(f"⚠️ [Crawler] 這可能表示 session 快取污染，建議重新登入")
            
            return final_student_data

        except requests.exceptions.RequestException as e_req:
            print(f"❌ [Crawler] 網路請求錯誤: {e_req}")
            return None
        except Exception as e:
            print(f"❌ [Crawler] 爬取學生資料時發生未預期的錯誤: {e}")
            return None
        finally:
            # 關閉session以釋放資源
            session.close()
            print(f"🔄 [Crawler] 已關閉學號 {student_id} 的爬蟲 session")

    def _extract_student_photo(self, session: requests.Session, soup: BeautifulSoup) -> Optional[str]:
        """
        從學生資料查詢頁面擷取學生大頭照並轉換為 base64 格式
        """
        try:
            # 尋找包含學生照片的 img 標籤
            photo_img = soup.find("img", class_="photo")
            if not photo_img:
                print("❌ [Crawler] 未找到 class='photo' 的 img 標籤")
                return None
            
            # 取得照片的相對路徑
            photo_src = photo_img.get("src")
            if not photo_src:
                print("❌ [Crawler] 照片 img 標籤沒有 src 屬性")
                return None
            
            print(f"ℹ️ [Crawler] 找到照片 src: {photo_src}")
            
            # 建構完整的照片 URL
            if photo_src.startswith("http"):
                photo_url = photo_src
            else:
                # 處理相對路徑
                base_url = "https://stdsys.nkust.edu.tw"
                if photo_src.startswith("/"):
                    photo_url = base_url + photo_src
                else:
                    photo_url = base_url + "/" + photo_src
            
            print(f"ℹ️ [Crawler] 準備下載照片: {photo_url}")
            
            # 下載照片
            photo_response = session.get(photo_url, headers=self.headers, timeout=10)
            photo_response.raise_for_status()
            
            # 檢查是否為圖片內容
            content_type = photo_response.headers.get('content-type', '').lower()
            if 'image' not in content_type:
                print(f"❌ [Crawler] 下載的內容不是圖片格式，content-type: {content_type}")
                return None
            
            # 轉換為 base64
            photo_base64 = base64.b64encode(photo_response.content).decode('utf-8')
            
            # 建構完整的 data URL
            if 'jpeg' in content_type or 'jpg' in content_type:
                mime_type = 'image/jpeg'
            elif 'png' in content_type:
                mime_type = 'image/png'
            elif 'gif' in content_type:
                mime_type = 'image/gif'
            else:
                mime_type = 'image/jpeg'  # 預設為 jpeg
            
            photo_data_url = f"data:{mime_type};base64,{photo_base64}"
            
            print(f"✅ [Crawler] 成功下載並轉換照片，大小: {len(photo_response.content)} bytes")
            return photo_data_url
            
        except requests.exceptions.RequestException as e:
            print(f"❌ [Crawler] 下載照片時網路錯誤: {e}")
            return None
        except Exception as e:
            print(f"❌ [Crawler] 擷取照片時發生錯誤: {e}")
            return None

# 建立 StudentInfoCrawler 的實例，方便其他模組直接匯入使用
student_info_crawler = StudentInfoCrawler()
