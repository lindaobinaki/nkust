import requests
import hashlib
import base64
import json
import urllib3
import re
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
from typing import Optional, Dict, List, Any
from app.services.session_manager import session_manager
from app.core.database import redis_client

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class EnglishService:
    """高科大英語畢業門檻檢定考試成績查詢服務"""
    
    def __init__(self):
        self.base_url = "https://ws2.nkust.edu.tw/clestd"
        self.altcha_url = f"{self.base_url}/Account/Altcha"
        self.login_url = f"{self.base_url}/Account/Login"
        self.ajax_url = f"{self.base_url}/Home/GetCampusCensorlist"
        
        # 快取過期時間（秒）
        self.cache_expire_time = 3600  # 1小時
        # 線程池用於非同步預快取
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
    
    def _get_cache_key(self, student_id: str) -> str:
        """生成快取鍵值"""
        return f"english_scores:{student_id}"
    
    def _parse_score_details(self, total_score: str) -> dict:
        """解析總分字符串，提取各項分數"""
        # 初始化各項分數為 "無"
        scores = {
            "總分": "無",
            "聽": "無", 
            "讀": "無",
            "說": "無", 
            "寫": "無"
        }
        
        if not total_score or total_score.strip() == "":
            return scores
            
        # 處理格式如: "300(聽: 175 讀: 125 說: 作: )"
        match = re.match(r'^(\d+)\((.+)\)$', total_score.strip())
        if match:
            total = match.group(1)
            details = match.group(2)
            
            scores["總分"] = total
            
            # 使用正則表達式來更精確地解析各項分數
            # 匹配 "聽: 175" 或 "說:" (空值) 的格式
            patterns = [
                (r'聽:\s*(\d*)', '聽'),
                (r'讀:\s*(\d*)', '讀'),
                (r'說:\s*(\d*)', '說'),
                (r'作:\s*(\d*)', '寫')  # 作對應寫
            ]
            
            for pattern, key in patterns:
                match_score = re.search(pattern, details)
                if match_score:
                    score_val = match_score.group(1).strip()
                    scores[key] = score_val if score_val else "無"
        else:
            # 如果不是預期格式，直接使用原始分數
            scores["總分"] = total_score.strip() if total_score.strip() else "無"
            
        return scores
    
    def _get_cached_scores(self, student_id: str) -> Optional[Dict[str, Any]]:
        """從快取中獲取英語成績"""
        try:
            cache_key = self._get_cache_key(student_id)
            cached_data = redis_client.get(cache_key)
            if cached_data:
                print(f"✅ 從快取中獲取英語成績: {student_id}")
                if isinstance(cached_data, bytes):
                    cached_data = cached_data.decode('utf-8')
                return json.loads(cached_data)
        except Exception as e:
            print(f"❌ 從快取獲取英語成績失敗: {e}")
        return None
    
    def _set_cached_scores(self, student_id: str, scores_data: Dict[str, Any]) -> bool:
        """將英語成績存入快取"""
        try:
            cache_key = self._get_cache_key(student_id)
            cached_data = json.dumps(scores_data, ensure_ascii=False)
            redis_client.set(cache_key, cached_data, ex=self.cache_expire_time)
            print(f"✅ 英語成績已存入快取: {student_id}")
            return True
        except Exception as e:
            print(f"❌ 英語成績存入快取失敗: {e}")
            return False
    
    def get_cached_english_scores(self, student_id: str) -> Optional[Dict[str, Any]]:
        """獲取快取的英語成績"""
        return self._get_cached_scores(student_id)
    
    def preload_cache_async(self, student_id: str, password: str) -> None:
        """非同步預載英語成績到快取"""
        def preload_task():
            try:
                print(f"🚀 開始預載英語成績: {student_id}")
                scores_data = self.get_english_scores(student_id, password)
                if scores_data:
                    self._set_cached_scores(student_id, scores_data)
                    print(f"✅ 英語成績預載完成: {student_id}")
                else:
                    print(f"⚠️ 英語成績預載失敗: {student_id}")
            except Exception as e:
                print(f"❌ 英語成績預載異常: {student_id}, {e}")
        
        # 在線程池中執行預載任務
        self.executor.submit(preload_task)

    def solve_altcha(self, challenge: str, salt: str) -> int:
        """破解 ALTCHA 挑戰"""
        number = 0
        max_attempts = 200000  # 最大嘗試次數
        
        while number < max_attempts:
            h = hashlib.sha256(f"{salt}{number}".encode()).hexdigest()
            if h == challenge:
                return number
            number += 1
            
            # 每 50000 次顯示進度
            if number % 50000 == 0:
                print(f"   🔄 ALTCHA 破解進度: {number}/{max_attempts}")
        
        # 如果達到最大嘗試次數仍未破解，拋出異常
        raise Exception(f"ALTCHA 破解失敗，已嘗試 {max_attempts} 次")
    
    def get_english_scores_with_session(self, student_id: str) -> Optional[Dict[str, Any]]:
        """
        使用現有 session 獲取英語成績 (免密碼)
        """
        session_data = session_manager.get_session(student_id)
        if not session_data:
            print(f"❌ 找不到 session 資料: {student_id}")
            return None
        
        session = session_data["session"]
        
        try:
            print(f"[INFO] 使用現有 session 獲取英語成績: {student_id}")
            
            # 取得首頁來確認登入狀態
            home_resp = session.get(self.base_url)
            if home_resp.status_code != 200:
                print(f"❌ 無法存取英語檢定首頁，狀態碼：{home_resp.status_code}")
                return None
            
            # 發送 AJAX 請求取得成績資料
            ajax_resp = session.post(self.ajax_url, headers=self.headers)
            
            if ajax_resp.status_code != 200:
                print(f"❌ AJAX 請求失敗，狀態碼：{ajax_resp.status_code}")
                return None
            
            # 解析成績表
            print("[INFO] 正在解析成績資料...")
            html = ajax_resp.text
            soup = BeautifulSoup(html, "html.parser")
            table = soup.find("table", class_="table")
            
            if not table:
                print("❌ 找不到成績表")
                return {
                    "success": True,
                    "student_id": student_id,
                    "scores": [],
                    "summary": {
                        "total_count": 0,
                        "has_scores": False,
                        "highest_score": None,
                        "latest_exam": None
                    },
                    "message": "查無英語成績資料"
                }
            
            tbody = table.find("tbody")
            if not tbody:
                print("❌ 找不到表格內容")
                return {
                    "success": True,
                    "student_id": student_id,
                    "scores": [],
                    "summary": {
                        "total_count": 0,
                        "has_scores": False,
                        "highest_score": None,
                        "latest_exam": None
                    },
                    "message": "查無英語成績資料"
                }
            
            rows = tbody.find_all("tr")
            data_list = []
            
            for tr in rows:
                tds = tr.find_all("td")
                if len(tds) >= 5:  # 確保有足夠的欄位
                    total_score_raw = tds[3].get_text(strip=True).replace("\n", " ")
                    
                    # 解析總分詳情
                    score_details = self._parse_score_details(total_score_raw)
                    
                    item = {
                        "證照名稱": tds[0].get_text(strip=True),
                        "證書號碼": tds[1].get_text(strip=True),
                        "生效日期": tds[2].get_text(strip=True).replace("\n", " ").replace("\r", " "),
                        "總分": score_details["總分"],
                        "聽": score_details["聽"],
                        "讀": score_details["讀"],
                        "說": score_details["說"],
                        "寫": score_details["寫"],
                        "CEFR": tds[4].get_text(strip=True),
                    }
                    data_list.append(item)
            
            print(f"[✓] 成功解析 {len(data_list)} 筆英語成績資料")
            
            result = {
                "success": True,
                "student_id": student_id,
                "scores": data_list,
                "summary": self._generate_summary(data_list),
                "message": f"成功獲取 {len(data_list)} 筆英語成績資料"
            }
            
            # 自動存入快取
            self._set_cached_scores(student_id, result)
            
            return result
            
        except Exception as e:
            print(f"❌ 獲取英語成績失敗: {str(e)}")
            return {
                "success": True,
                "student_id": student_id,
                "scores": [],
                "summary": {
                    "total_count": 0,
                    "has_scores": False,
                    "highest_score": None,
                    "latest_exam": None
                },
                "message": "無法獲取英語成績資料"
            }

    def get_english_scores(self, student_id: str, password: str) -> Optional[Dict[str, Any]]:
        """獲取英語成績 (需要密碼)"""
        
        session = requests.Session()
        session.verify = False
        
        try:
            # Step 1: 取得登入頁面
            print("[INFO] 正在取得登入頁面...")
            login_page = session.get(self.login_url, headers=self.headers)
            
            if login_page.status_code != 200:
                print(f"❌ 無法存取登入頁面，狀態碼：{login_page.status_code}")
                return None
            
            # Step 2: 解析登入表單
            soup = BeautifulSoup(login_page.text, "html.parser")
            
            # 取得防偽標記
            token_input = soup.find("input", {"name": "__RequestVerificationToken"})
            if not token_input:
                print("❌ 找不到防偽標記")
                return None
            
            csrf_token = token_input.get("value")  # 重命名為 csrf_token
            
            # Step 3: 取得 ALTCHA 挑戰
            print("[INFO] 正在取得 ALTCHA 挑戰...")
            altcha_resp = session.get(self.altcha_url, headers=self.headers)
            
            if altcha_resp.status_code != 200:
                print(f"❌ 無法取得 ALTCHA，狀態碼：{altcha_resp.status_code}")
                return None
            
            altcha_data = altcha_resp.json()
            challenge = altcha_data.get("challenge")
            salt = altcha_data.get("salt")
            signature = altcha_data.get("signature")
            altcha_token = 3340  # 使用固定值，如成功案例所示
            
            if not challenge or not salt:
                print("❌ ALTCHA 資料不完整")
                return None
            
            # Step 4: 解決 ALTCHA 挑戰
            print("[INFO] 正在解決 ALTCHA 挑戰...")
            number = self.solve_altcha(challenge, salt)
            
            # Step 5: 組裝 ALTCHA 回應
            altcha_payload = {
                "algorithm": "SHA-256",
                "challenge": challenge,
                "salt": salt,
                "signature": signature,
                "number": number,
                "token": altcha_token
            }
            altcha_response = base64.b64encode(json.dumps(altcha_payload).encode()).decode()
            
            # Step 6: 提交登入表單
            print("[INFO] 正在提交登入表單...")
            login_data = {
                "UserAccount": student_id.upper(),  # 使用 UserAccount 而不是 Account，並轉大寫
                "Password": password,
                "altcha": altcha_response,
                "__RequestVerificationToken": csrf_token  # 使用從登入頁面取得的 CSRF token
            }
            
            # 加入 Referer header
            login_headers = self.headers.copy()
            login_headers["Referer"] = self.login_url
            
            login_resp = session.post(
                self.login_url, 
                data=login_data, 
                headers=login_headers, 
                allow_redirects=False
            )
            
            # 檢查登入結果
            if login_resp.status_code == 302:
                print("[✓] 登入成功，正在導向首頁...")
            elif login_resp.status_code == 303:
                print("[✓] 登入成功，正在導向首頁...")
            elif login_resp.status_code == 200:
                if "帳號或密碼錯誤" in login_resp.text:
                    print("❌ 帳號或密碼錯誤")
                    return None
                elif "登入" in login_resp.text:
                    print("❌ 登入失敗")
                    return None
            else:
                print(f"❌ 登入請求失敗，狀態碼：{login_resp.status_code}")
                return None
            
            # Step 7: 發送 AJAX 請求取得成績資料
            print("[INFO] 正在取得英語成績資料...")
            ajax_resp = session.post(self.ajax_url, headers=self.headers)
            
            if ajax_resp.status_code != 200:
                print(f"❌ AJAX 請求失敗，狀態碼：{ajax_resp.status_code}")
                return None
            
            # Step 8: 解析成績表
            print("[INFO] 正在解析成績資料...")
            html = ajax_resp.text
            soup = BeautifulSoup(html, "html.parser")
            table = soup.find("table", class_="table")
            
            if not table:
                print("❌ 找不到成績表")
                return {
                    "success": True,
                    "student_id": student_id,
                    "scores": [],
                    "summary": {
                        "total_count": 0,
                        "has_scores": False,
                        "highest_score": None,
                        "latest_exam": None
                    },
                    "message": "查無英語成績資料"
                }
            
            tbody = table.find("tbody")
            if not tbody:
                print("❌ 找不到表格內容")
                return {
                    "success": True,
                    "student_id": student_id,
                    "scores": [],
                    "summary": {
                        "total_count": 0,
                        "has_scores": False,
                        "highest_score": None,
                        "latest_exam": None
                    },
                    "message": "查無英語成績資料"
                }
            
            rows = tbody.find_all("tr")
            data_list = []
            
            for tr in rows:
                tds = tr.find_all("td")
                if len(tds) >= 5:  # 確保有足夠的欄位
                    total_score_raw = tds[3].get_text(strip=True).replace("\n", " ")
                    
                    # 解析總分詳情
                    score_details = self._parse_score_details(total_score_raw)
                    
                    item = {
                        "證照名稱": tds[0].get_text(strip=True),
                        "證書號碼": tds[1].get_text(strip=True),
                        "生效日期": tds[2].get_text(strip=True).replace("\n", " ").replace("\r", " "),
                        "總分": score_details["總分"],
                        "聽": score_details["聽"],
                        "讀": score_details["讀"],
                        "說": score_details["說"],
                        "寫": score_details["寫"],
                        "CEFR": tds[4].get_text(strip=True),
                    }
                    data_list.append(item)
            
            print(f"[✓] 成功解析 {len(data_list)} 筆英語成績資料")
            
            result = {
                "success": True,
                "student_id": student_id,
                "scores": data_list,
                "summary": self._generate_summary(data_list),
                "message": f"成功獲取 {len(data_list)} 筆英語成績資料"
            }
            
            # 自動存入快取
            self._set_cached_scores(student_id, result)
            
            return result
            
        except requests.exceptions.Timeout:
            print("❌ 請求超時")
            return None
        except requests.exceptions.ConnectionError:
            print("❌ 網路連線錯誤")
            return None
        except Exception as e:
            print(f"❌ 獲取英語成績失敗: {str(e)}")
            return None
        finally:
            session.close()
    
    def _generate_summary(self, scores: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成成績摘要"""
        total_count = len(scores)
        has_scores = total_count > 0
        
        highest_score = None
        latest_exam = None
        
        if has_scores:
            # 找最高分數 (只看有數字的總分)
            valid_scores = []
            for score in scores:
                total_score = score.get("總分", "")
                if total_score and total_score != "無" and total_score.isdigit():
                    valid_scores.append(int(total_score))
            
            if valid_scores:
                highest_score = max(valid_scores)
            
            # 最新考試 (取最後一筆)
            latest_exam = scores[-1] if scores else None
        
        return {
            "total_count": total_count,
            "has_scores": has_scores,
            "highest_score": highest_score,
            "latest_exam": latest_exam
        }

# 創建全域實例
english_service = EnglishService()
