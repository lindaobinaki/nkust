# -*- coding: utf-8 -*-
"""
成績查詢服務
使用已儲存的session訪問 mobile.nkust.edu.tw/Student/Grades 擷取成績資料
（登入和儲存session由 nkust_mobile 服務負責）
"""
import requests
import urllib3
import time
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from app.services.session_manager import session_manager
from app.core.config import settings
from bs4 import BeautifulSoup
import re

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class GradesService:
    """成績查詢服務 - 僅負責使用已儲存的session查詢成績"""
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.grades_url = f"{self.base_url}/Student/Grades"
        self.login_page_url = f"{self.base_url}/"
    
    def get_grades(self, student_id: str, academic_year: str = None, semester: str = None) -> Optional[str]:
        """
        使用已儲存的session查詢成績
        （前提：用戶已經通過 nkust_mobile 服務登入並儲存了session）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            成績 HTML 內容，如果失敗則返回 None
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        try:
            print(f"📊 開始查詢成績 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 從 session 管理器獲取 session 資料
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 未找到學生 {student_id} 的 session 資料")
                print("   請確保用戶已通過 nkust_mobile 服務登入")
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
                    import json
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
            
            # 使用cookies訪問成績頁面
            return self._fetch_grades_with_session(mobile_cookies, academic_year, semester, student_id)
            
        except Exception as e:
            print(f"❌ 查詢成績時發生錯誤: {str(e)}")
            # 重新拋出異常，讓上層方法能夠捕獲並處理
            raise e
    def _fetch_grades_with_session(self, cookies: Dict[str, str], academic_year: str, semester: str, student_id: str) -> Optional[str]:
        """使用已驗證的session獲取成績資料"""
        try:
            print(f"🔍 使用已儲存的 mobile.nkust.edu.tw session 查詢成績")
            
            # 獲取session建立時間（用於log）
            session_info = session_manager.get_session(student_id)
            print(f"   Session 資訊: 建立時間={session_info.get('created_at', 'N/A')}")
            print(f"   有效 cookies: {len(cookies)} 個")
            
            # 建立session
            session = requests.Session()
            session.verify = False
            
            # 設定cookies
            for name, value in cookies.items():
                session.cookies.set(name, value, domain='.nkust.edu.tw')
                print(f"   設置 Cookie {name}: {value[:10]}...")
            
            # 設定headers
            headers = {
                "Host": "mobile.nkust.edu.tw",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.93 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7,zh-CN;q=0.6",
                "Accept-Encoding": "gzip, deflate",
                "DNT": "1",
                "Connection": "close",
                "Upgrade-Insecure-Requests": "1",
                "Cache-Control": "max-age=0"
            }
            
            # 第一步：發送GET請求獲取成績頁面（包含表單）
            print(f"   正在發送 GET 請求到: {self.grades_url}")
            get_response = session.get(self.grades_url, headers=headers, allow_redirects=True, timeout=30)
            
            print(f"   GET 響應狀態碼: {get_response.status_code}")
            
            if get_response.status_code != 200:
                error_msg = f"GET請求失敗，狀態碼: {get_response.status_code}"
                if get_response.status_code == 500:
                    error_msg = "學校系統內部錯誤 (HTTP 500)"
                elif get_response.status_code == 403:
                    error_msg = "認證失敗，Session已過期 (HTTP 403)"
                elif get_response.status_code == 404:
                    error_msg = "頁面不存在 (HTTP 404)"
                
                print(f"❌ {error_msg}")
                raise Exception(f"HTTP {get_response.status_code}: {error_msg}")
            
            # 解析GET響應以獲取表單token
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(get_response.text, 'html.parser')
            
            # 查找RequestVerificationToken
            token_input = soup.find('input', {'name': '__RequestVerificationToken'})
            verification_token = token_input.get('value') if token_input else None
            
            if verification_token:
                print(f"   找到 RequestVerificationToken: {verification_token[:20]}...")
            
            # 第二步：發送POST請求，包含學期選擇
            yms_value = f"{academic_year}-{semester}"
            print(f"   準備發送POST請求，Yms參數: {yms_value}")
            
            # 準備POST數據
            post_data = {
                'Yms': yms_value
            }
            
            # 如果有token，添加到POST數據中
            if verification_token:
                post_data['__RequestVerificationToken'] = verification_token
            
            print(f"   POST 數據: {post_data}")
            
            # 更新headers為POST請求
            post_headers = headers.copy()
            post_headers.update({
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": "https://mobile.nkust.edu.tw",
                "Referer": self.grades_url
            })
            
            # 發送POST請求
            print(f"   正在發送 POST 請求到: {self.grades_url}")
            response = session.post(self.grades_url, headers=post_headers, data=post_data, allow_redirects=True, timeout=30)
            
            print(f"   POST 響應狀態碼: {response.status_code}")
            print(f"   響應內容長度: {len(response.text)} 字符")
            
            if response.status_code == 200:
                # 驗證回應內容
                validation_result = self._validate_grades_content(response.text, student_id)
                
                if validation_result['is_valid']:
                    print("✅ 成功獲取成績內容")
                    print(f"   內容長度: {len(response.text)} 字符")
                    print(f"   驗證結果: {validation_result['message']}")
                    
                    return response.text
                else:
                    print(f"❌ {validation_result['message']}")
                    return None
            else:
                error_msg = f"POST請求失敗，狀態碼: {response.status_code}"
                if response.status_code == 500:
                    error_msg = "學校系統內部錯誤 (HTTP 500)"
                elif response.status_code == 403:
                    error_msg = "認證失敗，Session已過期 (HTTP 403)"
                
                print(f"❌ {error_msg}")
                raise Exception(f"HTTP {response.status_code}: {error_msg}")
                
        except Exception as e:
            print(f"❌ 獲取成績時發生錯誤: {str(e)}")
            # 重新拋出異常，讓上層方法能夠捕獲並處理
            raise e
    
    def _validate_grades_content(self, html_content: str, student_id: str) -> Dict[str, Any]:
        """驗證成績內容是否有效"""
        try:
            if not html_content or len(html_content) < 100:
                return {
                    'is_valid': False,
                    'message': '內容為空或過短',
                    'auth_error': False
                }
            
            # 簡單檢查是否包含登入頁面指標
            login_indicators = ["請先登入", "請重新登入", "login.aspx", "Login.aspx"]
            for indicator in login_indicators:
                if indicator in html_content:
                    return {
                        'is_valid': False,
                        'message': '認證失敗: 檢測到登入頁面',
                        'auth_error': True
                    }
            
            # 檢查成績相關內容
            grades_indicators = ["成績", "Grade", "學分", "課程名稱", "datatable"]
            found_indicators = [indicator for indicator in grades_indicators if indicator in html_content]
            
            if found_indicators or '<table' in html_content:
                return {
                    'is_valid': True,
                    'message': '有效成績內容',
                    'auth_error': False
                }
            else:
                return {
                    'is_valid': False,
                    'message': '成績內容無效',
                    'auth_error': False
                }
        except Exception as e:
            return {
                'is_valid': False,
                'message': f'驗證過程發生錯誤: {str(e)}',
                'auth_error': False
            }
    
    def parse_grades_info(self, html_content: str) -> Dict[str, Any]:
        """
        解析成績HTML內容，提取結構化資料
        
        Args:
            html_content: 成績頁面的HTML內容
            
        Returns:
            包含成績資訊的字典
        """
        info = {
            "student_name": "",
            "student_id": "",
            "academic_year": "",
            "semester": "",
            "grades": [],
            "statistics": {},
            "grades_table_found": False,
            "total_credits": 0,
            "earned_credits": 0,
            "gpa": 0.0,
            "semester_summary": {},
            "extraction_time": datetime.now().isoformat()
        }
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 提取學生基本資訊
            self._extract_student_info(soup, info)
            
            # 提取成績表格
            self._extract_grades_table(soup, info)
            
            # 計算統計資訊
            self._calculate_statistics(info)
            
            print(f"✅ 成績解析完成:")
            print(f"   學生: {info['student_name']} ({info['student_id']})")
            print(f"   學期: {info['academic_year']}-{info['semester']}")
            print(f"   課程數: {len(info['grades'])}")
            print(f"   GPA: {info['gpa']}")
            print(f"   總學分: {info['total_credits']}")
            
            return info
            
        except Exception as e:
            print(f"❌ 解析成績時發生錯誤: {str(e)}")
            info["error"] = str(e)
            return info
    
    def _extract_student_info(self, soup: BeautifulSoup, info: Dict[str, Any]):
        """提取學生基本資訊"""
        try:
            # 從頁面標題或內容中提取學年度和學期
            page_text = soup.get_text()
            
            # 嘗試提取學年度和學期
            year_match = re.search(r'(\d{3})-(\d)', page_text)
            if year_match:
                info["academic_year"] = year_match.group(1)
                info["semester"] = year_match.group(2)
                    
        except Exception as e:
            print(f"⚠️ 提取學生資訊時發生錯誤: {str(e)}")
    
    def _extract_grades_table(self, soup: BeautifulSoup, info: Dict[str, Any]):
        """從HTML中提取成績表格資料"""
        try:
            # 尋找成績表格 - 查找包含 id="datatable" 的表格
            tables = soup.find_all('table')
            print(f"🔍 找到 {len(tables)} 個表格")
            
            grades_table = None
            
            # 優先查找id為datatable的表格
            datatable = soup.find('table', {'id': 'datatable'})
            if datatable:
                grades_table = datatable
                print("✅ 找到 id='datatable' 的成績表格")
            else:
                # 如果沒有找到，查找包含成績相關內容的表格
                for i, table in enumerate(tables):
                    table_text = table.get_text()
                    if any(keyword in table_text for keyword in ["課程名稱", "學分數", "成績", "分數"]):
                        grades_table = table
                        print(f"✅ 在第 {i+1} 個表格中找到成績資料")
                        break
            
            if grades_table:
                info["grades_table_found"] = True
                # 解析表格內容
                self._parse_grades_table(grades_table, info)
                # 在表格後查找統計資訊
                self._extract_statistics_info(grades_table, soup, info)
            else:
                print("❌ 未找到成績表格")
                    
        except Exception as e:
            print(f"⚠️ 提取成績表格時發生錯誤: {str(e)}")
    
    def _parse_grades_table(self, table_element, info: Dict[str, Any]):
        """解析成績表格內容"""
        try:
            rows = table_element.find_all('tr')
            print(f"🔍 成績表格有 {len(rows)} 行")
            
            if len(rows) < 2:
                print("⚠️ 成績表格行數不足")
                return
            
            # 解析表頭
            header_row = rows[0]
            headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
            print(f"   表頭: {headers}")
            
            # 識別重要欄位的索引
            column_mapping = self._identify_columns(headers)
            
            # 解析每一行成績資料
            for row_idx, row in enumerate(rows[1:], 1):
                cells = row.find_all(['td', 'th'])
                
                if len(cells) < len(headers):
                    continue
                
                # 提取課程成績資料
                grade_info = self._extract_grade_row(cells, column_mapping)
                if grade_info and grade_info.get('course_name'):
                    info["grades"].append(grade_info)
                    print(f"   課程: {grade_info['course_name']} - {grade_info.get('score', 'N/A')}")
            
            print(f"✅ 解析出 {len(info['grades'])} 門課程成績")
            
        except Exception as e:
            print(f"⚠️ 解析成績表格時發生錯誤: {str(e)}")
    
    def _identify_columns(self, headers: List[str]) -> Dict[str, int]:
        """識別表格欄位對應的索引"""
        column_mapping = {}
        
        # 根據實際HTML結構定義欄位對應關係
        # HTML表格順序: 課程名稱, 學分數, 授課時數, 必選修, 開課別, 期中成績, 學期成績, 備註
        expected_order = [
            "course_name",      # 第0列: 課程名稱  
            "credits",          # 第1列: 學分數
            "teaching_hours",   # 第2列: 授課時數
            "required_optional", # 第3列: 必選修
            "course_type",      # 第4列: 開課別
            "midterm_score",    # 第5列: 期中成績
            "final_score",      # 第6列: 學期成績
            "notes"             # 第7列: 備註
        ]
        
        # 如果表頭數量符合預期，直接按順序對應
        if len(headers) >= 8:
            for i, field in enumerate(expected_order):
                if i < len(headers):
                    column_mapping[field] = i
            print(f"   按標準順序對應欄位: {column_mapping}")
        else:
            # 如果不符合預期，回退到關鍵字匹配
            field_patterns = {
                "course_name": ["課程名稱", "科目名稱", "課程", "科目"],
                "credits": ["學分數", "學分", "Credits"],
                "teaching_hours": ["授課時數", "時數"],
                "required_optional": ["必選修", "必修選修", "課程性質"],
                "course_type": ["開課別", "課程類別", "學期"],
                "midterm_score": ["期中成績", "期中", "Mid"],
                "final_score": ["學期成績", "期末成績", "總成績", "成績"],
                "notes": ["備註", "Note", "說明"]
            }
            
            # 匹配每個欄位
            for field, patterns in field_patterns.items():
                for i, header in enumerate(headers):
                    if any(pattern in header for pattern in patterns):
                        column_mapping[field] = i
                        break
            
            print(f"   關鍵字匹配欄位: {column_mapping}")
        return column_mapping
    
    def _extract_grade_row(self, cells: List, column_mapping: Dict[str, int]) -> Optional[Dict[str, Any]]:
        """提取單行成績資料 - 只保留需要的欄位"""
        try:
            grade_info = {
                "course_name": "",
                "credits": 0,
                "required_optional": "",
                "midterm_score": "",
                "final_score": "",
                "score": "",  # 主要成績（優先使用期末，然後期中）
                "notes": ""
            }
            
            # 根據欄位對應提取資料
            for field, col_idx in column_mapping.items():
                if col_idx < len(cells):
                    cell_text = cells[col_idx].get_text(strip=True)
                    
                    if field == "credits":
                        try:
                            grade_info[field] = float(cell_text) if cell_text else 0
                        except ValueError:
                            grade_info[field] = 0
                    elif field in ["course_name", "required_optional", "midterm_score", "final_score", "notes"]:
                        grade_info[field] = cell_text
            
            # 設定主要成績 - 優先使用學期成績，如果沒有則使用期中成績
            final_score = grade_info.get("final_score", "")
            midterm_score = grade_info.get("midterm_score", "")
            
            # 如果學期成績不是"未開放"且有值，使用學期成績
            if final_score and final_score not in ["未開放", "", "N/A"]:
                grade_info["score"] = final_score
            # 否則如果期中成績有值，使用期中成績
            elif midterm_score and midterm_score not in ["", "N/A"]:
                grade_info["score"] = midterm_score
            else:
                grade_info["score"] = "未評分"
            
            # 如果沒有課程名稱，不算有效記錄
            if not grade_info["course_name"]:
                return None
            
            return grade_info
            
        except Exception as e:
            print(f"⚠️ 提取成績行資料時發生錯誤: {str(e)}")
            return None
    
    def _extract_statistics_info(self, table_element, soup: BeautifulSoup, info: Dict[str, Any]):
        """提取統計資訊（總平均、操行成績、名次等）"""
        try:
            # 在表格後查找統計資訊區域
            statistics = {
                "overall_average": "",
                "conduct_score": "",
                "class_rank": "",
                "class_total": "",
                "department_rank": "",
                "department_total": ""
            }
            
            # 查找表格後的統計資訊
            next_sibling = table_element.find_next_sibling()
            search_count = 0
            
            while next_sibling and search_count < 5:  # 限制搜索範圍
                text = next_sibling.get_text() if next_sibling else ""
                
                # 查找總平均
                if "總平均" in text:
                    # 嘗試提取總平均後的數字
                    match = re.search(r'總平均：([0-9.]+)', text)
                    if match:
                        statistics["overall_average"] = match.group(1)
                
                # 查找操行成績
                if "操行成績" in text:
                    match = re.search(r'操行成績：([0-9.]+)', text)
                    if match:
                        statistics["conduct_score"] = match.group(1)
                
                # 查找班級名次
                if "班名次" in text:
                    match = re.search(r'班名次/班人數：([0-9]+)/([0-9]+)', text)
                    if match:
                        statistics["class_rank"] = match.group(1)
                        statistics["class_total"] = match.group(2)
                
                # 查找系名次
                if "系名次" in text:
                    match = re.search(r'系名次/系人數：([0-9]+)/([0-9]+)', text)
                    if match:
                        statistics["department_rank"] = match.group(1)
                        statistics["department_total"] = match.group(2)
                
                next_sibling = next_sibling.find_next_sibling()
                search_count += 1
            
            # 如果沒有找到統計資訊，嘗試在整個文檔中搜索
            if not any(statistics.values()):
                full_text = soup.get_text()
                
                # 總平均
                match = re.search(r'總平均：([0-9.]*)', full_text)
                if match:
                    statistics["overall_average"] = match.group(1)
                
                # 操行成績
                match = re.search(r'操行成績：([0-9.]*)', full_text)
                if match:
                    statistics["conduct_score"] = match.group(1)
                
                # 班級名次
                match = re.search(r'班名次/班人數：([0-9]*)/([0-9]*)', full_text)
                if match:
                    statistics["class_rank"] = match.group(1)
                    statistics["class_total"] = match.group(2)
                
                # 系名次
                match = re.search(r'系名次/系人數：([0-9]*)/([0-9]*)', full_text)
                if match:
                    statistics["department_rank"] = match.group(1)
                    statistics["department_total"] = match.group(2)
            info["statistics"] = statistics
            print(f"📊 統計資訊: {statistics}")
            
        except Exception as e:
            print(f"⚠️ 提取統計資訊時發生錯誤: {str(e)}")
    
    def _calculate_statistics(self, info: Dict[str, Any]):
        """計算統計資訊"""
        try:
            total_credits = 0
            earned_credits = 0
            total_gpa_points = 0
            valid_gpa_count = 0
            
            for grade in info["grades"]:
                credits = grade.get("credits", 0)
                score = grade.get("score", "")
                
                total_credits += credits
                
                # 計算有效分數和GPA
                try:
                    if score and score not in ["未開放", "未評分", "", "N/A"]:
                        numeric_score = float(score)
                        
                        # 根據新的等第制計算GPA
                        gpa_point = self._score_to_gpa(numeric_score)
                        total_gpa_points += gpa_point * credits
                        valid_gpa_count += credits
                        
                        # 判斷是否及格（50分以上為D等第，算及格）
                        if numeric_score >= 50:
                            earned_credits += credits
                except ValueError:
                    # 如果分數不是數字，檢查是否為及格標記
                    if score.upper() in ["PASS", "P", "及格", "通過"]:
                        earned_credits += credits
                        # 假設PASS為C等第 (2.0 GPA)
                        total_gpa_points += 2.0 * credits
                        valid_gpa_count += credits
            
            info["total_credits"] = total_credits
            info["earned_credits"] = earned_credits
            
            # 計算GPA
            if valid_gpa_count > 0:
                info["gpa"] = round(total_gpa_points / valid_gpa_count, 2)
            else:
                info["gpa"] = 0.0
            
            # 計算學分完成率
            credit_completion_rate = (earned_credits / total_credits * 100) if total_credits > 0 else 0
            
            # 學期摘要
            info["semester_summary"] = {
                "total_courses": len(info["grades"]),
                "total_credits": total_credits,
                "earned_credits": earned_credits,
                "gpa": info["gpa"],
                "credit_completion_rate": round(credit_completion_rate, 1)
            }
            
        except Exception as e:
            print(f"⚠️ 計算統計資訊時發生錯誤: {str(e)}")
    
    def _score_to_gpa(self, score: float) -> float:
        """將分數轉換為GPA點數（根據等第制對照表）"""
        if score >= 90:
            return 4.3  # A+
        elif score >= 85:
            return 4.0  # A
        elif score >= 80:
            return 3.7  # A-
        elif score >= 77:
            return 3.3  # B+
        elif score >= 73:
            return 3.0  # B
        elif score >= 70:
            return 2.7  # B-
        elif score >= 67:
            return 2.3  # C+
        elif score >= 63:
            return 2.0  # C
        elif score >= 60:
            return 1.7  # C-
        elif score >= 50:
            return 1.0  # D
        elif score >= 1:
            return 0.0  # E
        else:
            return 0.0  # 無
    
    def get_grades_summary(self, student_id: str, academic_year: str = None, semester: str = None) -> Dict[str, Any]:
        """
        獲取成績摘要資訊（包含解析後的詳細資訊）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            成績摘要資訊
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        result = {
            "success": False,
            "student_id": student_id,
            "academic_year": academic_year,
            "semester": semester,
            "raw_html": None,
            "parsed_info": None,
            "file_path": None,
            "query_time": datetime.now().isoformat(),
            "error": None
        }
        
        # 查詢成績
        try:
            html_content = self.get_grades(student_id, academic_year, semester)
        except Exception as e:
            print(f"❌ 查詢成績時發生錯誤: {str(e)}")
            result["error"] = str(e)
            return result
        
        if html_content:
            result["success"] = True
            result["raw_html"] = len(html_content)  # 只記錄長度，不儲存完整HTML
            
            # 解析成績資訊
            parsed_info = self.parse_grades_info(html_content)
            result["parsed_info"] = parsed_info
            
            # 記錄檔案路徑
            result["file_path"] = f"grades/grades_{student_id}_{academic_year}_{semester}.html"
            
            print(f"📊 成績摘要:")
            print(f"   學生姓名: {parsed_info.get('student_name', 'N/A')}")
            print(f"   課程數量: {len(parsed_info.get('grades', []))} 門")
            print(f"   總學分: {parsed_info.get('total_credits', 0)} 學分")
            print(f"   GPA: {parsed_info.get('gpa', 0.0)}")
            print(f"   有成績表格: {'是' if parsed_info.get('grades_table_found') else '否'}")
        else:
            # 如果沒有獲取到HTML內容，且之前沒有設置錯誤訊息，則設置通用錯誤
            if not result.get("error"):
                result["error"] = "無法獲取成績資料"
        
        return result
    
    def get_current_grades(self, student_id: str) -> Optional[Dict[str, Any]]:
        """
        獲取當前學期成績（113-2學期）
        
        Args:
            student_id: 學生ID
            
        Returns:
            當前學期成績資訊
        """
        return self.get_grades_summary(student_id, "113", "2")
    
    def get_semester_grades(self, student_id: str, academic_year: str = None, semester: str = None) -> Optional[Dict[str, Any]]:
        """
        獲取指定學期成績
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            指定學期成績資訊
        """
        return self.get_grades_summary(student_id, academic_year, semester)


# 建立全域成績服務實例
grades_service = GradesService()
