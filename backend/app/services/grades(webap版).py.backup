# -*- coding: utf-8 -*-
"""
成績查詢服務
使用已儲存的session造訪 ag_pro/ag008.jsp 擷取成績資料
（登入和儲存session由 nkust_portal 服務負責）
"""
import requests
import urllib3
import time
import json
from datetime import datetime
from typing import Optional, Dict, Any, Tuple, List
from app.services.session_manager import session_manager

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class GradesService:
    """成績查詢服務 - 僅負責使用已儲存的session查詢成績"""
    def __init__(self):
        self.base_url = "https://webap.nkust.edu.tw/nkust"
        self.grades_url = f"{self.base_url}/ag_pro/ag008.jsp"
        self.login_page_url = f"{self.base_url}/index_main.html?1111"
    
    def get_grades(self, student_id: str, academic_year: str = "113", semester: str = "2") -> Optional[Dict[str, Any]]:
        """
        使用已儲存的session查詢成績
        （前提：用戶已經通過 nkust_portal 服務登入並儲存了session）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設 113)
            semester: 學期 (預設 2)
            
        Returns:
            成績 HTML 內容和錯誤資訊的字典，如果失敗則返回包含錯誤的字典
        """
        try:
            print(f"📊 開始查詢成績 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 從 session 管理器獲取 session 資料
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 未找到學生 {student_id} 的 session 資料")
                print("   請確保用戶已通過 nkust_portal 服務登入")
                return {
                    "success": False,
                    "error": "no_session",
                    "message": "未找到登入 session，請重新登入",
                    "details": "請確保已通過學校登入頁面成功登入"
                }
            
            # 檢查 session 是否活躍
            if not session_info.get('is_active', True):
                print(f"❌ 學生 {student_id} 的 session 已被標記為無效")
                return {
                    "success": False,
                    "error": "invalid_session",
                    "message": "登入狀態已過期，請重新登入",
                    "details": f"Session 建立時間: {session_info.get('created_at', 'N/A')}"
                }
            
            # 獲取 session 資料中的 cookies (只使用 main_portal)
            session_data = session_info.get('session_data', {})
            
            cookies = {}
            if 'main_portal' in session_data:
                # 解析 main_portal 中的 JSON 字串
                try:
                    main_portal_data = json.loads(session_data['main_portal'])
                    cookies = main_portal_data.get('cookies', {})
                    print(f"✅ 成功從 main_portal 獲取 cookies: {len(cookies)} 個")
                except (json.JSONDecodeError, TypeError) as e:
                    print(f"❌ 解析 main_portal 數據失敗: {e}")
                    print(f"   main_portal 內容: {session_data['main_portal'][:100]}...")
            else:
                print(f"❌ Session 中未找到 main_portal for {student_id}")
                print(f"   Session 結構: {list(session_data.keys())}")
                return {
                    "success": False,
                    "error": "no_main_portal",
                    "message": "Session 資料不完整，請重新登入",
                    "details": f"Session 結構: {list(session_data.keys())}"
                }
            
            if not cookies:
                print(f"❌ main_portal 中未找到 cookies for {student_id}")
                return {
                    "success": False,
                    "error": "no_cookies",
                    "message": "登入 cookies 遺失，請重新登入",
                    "details": "無法從 session 中找到有效的登入憑證"
                }
            
            print(f"🔍 使用已儲存的 webap.nkust.edu.tw session 查詢成績")
            print(f"   Session 資訊: 建立時間={session_info.get('created_at', 'N/A')}")
            print(f"   有效 cookies: {len(cookies)} 個")
            
            # 創建 requests session 並設置 cookies
            session = requests.Session()
            
            # 設置從登入獲得的所有 cookies
            for cookie_name, cookie_value in cookies.items():
                session.cookies.set(
                    cookie_name,
                    cookie_value,
                    domain='webap.nkust.edu.tw',
                    path='/nkust'
                )
                print(f"   設置 Cookie {cookie_name}: {str(cookie_value)[:10]}...")
            
            # 設置真實瀏覽器 headers - 使用登入頁面作為 Referer
            headers = {
                "Host": "webap.nkust.edu.tw",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.93 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7,zh-CN;q=0.6",
                "Accept-Encoding": "gzip, deflate, br",
                "Referer": self.login_page_url,
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": "https://webap.nkust.edu.tw",
                "Sec-Fetch-Dest": "frame",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Ch-Ua": '"Chromium";v="90", "Google Chrome";v="90", ";Not A Brand";v="99"',
                "Sec-Ch-Ua-Mobile": "?0",
                "Upgrade-Insecure-Requests": "1",
                "Connection": "keep-alive"
            }
            
            # 準備成績查詢資料 (根據成功的測試格式)
            grades_data = {
                "yms": f"{academic_year},{semester}",
                "spath": "ag_pro/ag008.jsp?",
                "arg01": academic_year,
                "arg02": semester
            }
            
            print(f"   查詢參數: {grades_data}")
            
            # 發送 POST 請求到成績查詢頁面
            print(f"   正在發送 POST 請求到: {self.grades_url}")
            grades_response = session.post(
                self.grades_url,
                data=grades_data, 
                headers=headers, 
                verify=False,
                timeout=30
            )
            grades_response.raise_for_status()
            
            print(f"   響應狀態碼: {grades_response.status_code}")
            print(f"   響應內容長度: {len(grades_response.text)} 字符")
            
            if grades_response.status_code == 200:
                html_content = grades_response.text
                
                # 詳細檢查成績內容的有效性
                validation_result = self._validate_grades_content(html_content, student_id)
                
                if validation_result['is_valid']:
                    print(f"✅ 成功獲取成績內容")
                    print(f"   內容長度: {len(html_content)} 字符")
                    print(f"   驗證結果: {validation_result['message']}")
                    
                    # 更新 session 的最後驗證時間
                    session_manager.update_last_validated(student_id)
                    
                    return {
                        "success": True,
                        "html_content": html_content,
                        "message": "成功獲取成績內容"
                    }
                else:
                    print(f"❌ 成績內容驗證失敗: {validation_result['message']}")
                    
                    # 如果是認證問題，標記 session 為無效
                    if validation_result['auth_error']:
                        print(f"   標記 session 為無效")
                        session_manager.invalidate_session(student_id)
                        return {
                            "success": False,
                            "error": "auth_failed",
                            "message": "登入狀態已過期，請重新登入",
                            "details": validation_result['message']
                        }
                    else:
                        return {
                            "success": False,
                            "error": "invalid_content",
                            "message": "成績資料格式異常",
                            "details": validation_result['message']
                        }
            else:
                print(f"❌ HTTP 錯誤: {grades_response.status_code}")
                return {
                    "success": False,
                    "error": "http_error",
                    "message": f"學校系統回應錯誤 (HTTP {grades_response.status_code})",
                    "details": "請稍後再試或聯繫系統管理員"
                }
                
        except requests.exceptions.RequestException as e:
            print(f"❌ 網路請求錯誤 for student {student_id}: {str(e)}")
            return {
                "success": False,
                "error": "network_error",
                "message": "網路連線錯誤",
                "details": str(e)
            }
        except Exception as e:
            print(f"❌ 查詢成績時發生錯誤 for student {student_id}: {str(e)}")
            return {
                "success": False,
                "error": "unknown_error",
                "message": "系統錯誤",
                "details": str(e)
            }
    
    def _validate_grades_content(self, html_content: str, student_id: str) -> Dict[str, Any]:
        """
        驗證成績內容的有效性
        
        Args:
            html_content: HTML 內容
            student_id: 學生ID
            
        Returns:
            驗證結果字典，包含 is_valid, message, auth_error 等欄位
        """
        # 檢查認證錯誤
        auth_error_indicators = [
            "Please Logon",
            "top.location.href='../index.html'",
            "alert('Please Logon')",
            "window.location.href='../index.html'",
            "請重新登入"
        ]
        
        for indicator in auth_error_indicators:
            if indicator in html_content:
                return {
                    'is_valid': False,
                    'message': f'認證失敗: 檢測到 "{indicator}"',
                    'auth_error': True
                }
        
        # 檢查成績有效內容
        grades_indicators = [
            "成績",
            "學分",
            "必修",
            "選修",
            "學期成績",
            "總平均",
            "GPA",
            "操行成績",
            "平均",
            "<table"
        ]
        
        found_indicators = []
        for indicator in grades_indicators:
            if indicator in html_content:
                found_indicators.append(indicator)
        
        # 檢查學生姓名是否存在
        if "學生：" in html_content and student_id in html_content:
            found_indicators.append("學生資訊匹配")
        
        if len(found_indicators) >= 2:  # 至少找到2個有效指標
            return {
                'is_valid': True,
                'message': f'有效成績內容，包含: {", ".join(found_indicators)}',
                'auth_error': False
            }
        elif len(html_content) < 500:  # 內容太短
            return {
                'is_valid': False,
                'message': f'內容太短 ({len(html_content)} 字符)，可能不是有效成績',
                'auth_error': False
            }
        else:
            return {
                'is_valid': False,
                'message': f'無法識別成績內容格式，找到指標: {found_indicators}',
                'auth_error': False
            }
    
    def parse_grades_info(self, html_content: str) -> Dict[str, Any]:
        """
        解析成績 HTML 內容，提取詳細成績資訊
        
        Args:
            html_content: 成績 HTML 內容
            
        Returns:
            解析出的成績資訊字典，包含課程成績和統計資訊
        """
        import re
        from bs4 import BeautifulSoup
        
        info = {
            "student_name": None,
            "student_id": None,
            "course_count": 0,
            "total_credits": 0,
            "earned_credits": 0,
            "gpa": 0.0,
            "semester_gpa": 0.0,
            "courses": [],
            "grades_table_found": False,
            "grades_table_html": None,
            "summary": {}
        }
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 提取學生姓名
            name_match = re.search(r"學生：『([^』]+)』", html_content)
            if name_match:
                info["student_name"] = name_match.group(1)
            
            # 提取學生ID  
            id_match = re.search(r"學號：(\w+)", html_content)
            if id_match:
                info["student_id"] = id_match.group(1)
            
            # 找到所有table標籤
            tables = soup.find_all('table')
            print(f"🔍 找到 {len(tables)} 個表格")
            
            # 自動忽略第一個table，從第二個table開始尋找成績表格
            tables_to_check = tables[1:] if len(tables) > 1 else tables
            print(f"🎯 忽略第一個表格，檢查剩餘 {len(tables_to_check)} 個表格")
            
            # 尋找成績表格
            for i, table in enumerate(tables_to_check):
                table_text = table.get_text()
                actual_index = i + 2  # 因為忽略了第一個table，所以實際索引要+2
                if any(keyword in table_text for keyword in ["成績", "學分", "科目", "分數"]):
                    print(f"✅ 在第 {actual_index} 個表格中找到成績資訊")
                    info["grades_table_found"] = True
                    info["grades_table_html"] = str(table)
                    
                    # 解析成績表格
                    grades_data = self._parse_grades_table(table)
                    info.update(grades_data)
                    break
            
            # 計算統計資訊
            if info["courses"]:
                info["course_count"] = len(info["courses"])
                
                total_credits = 0
                earned_credits = 0
                grade_points = 0.0
                
                for course in info["courses"]:
                    credits = course.get("credits", 0)
                    grade = course.get("grade", 0)
                    
                    total_credits += credits
                    
                    # 如果成績及格（60分以上），算入已獲得學分
                    if grade >= 60:
                        earned_credits += credits
                    
                    # 計算GPA（4.0制）
                    gpa_score = self._convert_to_gpa(grade)
                    grade_points += gpa_score * credits
                
                info["total_credits"] = total_credits
                info["earned_credits"] = earned_credits
                
                if total_credits > 0:
                    info["semester_gpa"] = round(grade_points / total_credits, 2)
                    info["gpa"] = info["semester_gpa"]  # 學期GPA
            
            # 提取其他統計資訊
            self._extract_summary_info(html_content, info)
            
        except Exception as e:
            print(f"⚠️ 解析成績資訊時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return info
    
    def _parse_grades_table(self, table_element) -> Dict[str, Any]:
        """
        增強版成績表格解析器
        可以智能識別各種表格格式，包括 ag008.jsp 格式
        
        Args:
            table_element: BeautifulSoup table 元素
            
        Returns:
            解析出的成績資訊
        """
        courses = []
        
        try:
            rows = table_element.find_all('tr')
            print(f"🔍 成績表格有 {len(rows)} 行")
            
            if len(rows) < 2:
                print("⚠️ 成績表格行數不足")
                return {"courses": courses}
            
            # 分析表頭，找出欄位位置
            header_row = rows[0]
            header_cells = header_row.find_all(['td', 'th'])
            headers = [cell.get_text(strip=True) for cell in header_cells]
            print(f"📋 表頭欄位 ({len(headers)}個): {headers}")
            
            # 找出重要欄位的索引
            field_indices = {}
            for i, header in enumerate(headers):
                header_lower = header.lower()
                if '科目' in header or '課程' in header:
                    field_indices['course_name'] = i
                elif '學分' in header:
                    field_indices['credits'] = i
                elif '成績' in header and '期中' not in header:
                    field_indices['grade'] = i
                elif '期中' in header and '成績' in header:
                    field_indices['midterm'] = i
                elif '必選修' in header or '修別' in header:
                    field_indices['required'] = i
                elif '項次' in header or '序號' in header:
                    field_indices['item_no'] = i
                elif '時數' in header:
                    field_indices['hours'] = i
                elif '開課' in header:
                    field_indices['course_type'] = i
                elif '備註' in header:
                    field_indices['remarks'] = i
            
            print(f"🎯 欄位索引: {field_indices}")
            
            # 找出資料行（嘗試多種方式）
            data_rows = []
            
            # 方法1：查找有特定背景色的行
            for row in rows[1:]:  # 跳過表頭
                bgcolor = row.get('bgcolor', '').lower()
                if bgcolor and ('fff' in bgcolor or 'ee' in bgcolor):
                    data_rows.append(row)
            
            # 方法2：如果沒找到特殊格式，使用所有非表頭行
            if not data_rows:
                print("🔍 未找到特定格式的資料行，使用所有非表頭行")
                data_rows = rows[1:]
            
            print(f"🎯 準備解析 {len(data_rows)} 行資料")
            
            # 解析資料行
            for row_idx, row in enumerate(data_rows):
                cells = row.find_all(['td', 'th'])
                cell_texts = [cell.get_text(strip=True) for cell in cells]
                
                print(f"   第 {row_idx+1} 行 ({len(cells)}個欄位): {cell_texts}")
                
                if len(cells) < 3:  # 至少需要3個欄位
                    print(f"   跳過第 {row_idx+1} 行：欄位數太少")
                    continue
                
                try:
                    # 智能提取課程名稱
                    course_name = ""
                    if 'course_name' in field_indices and field_indices['course_name'] < len(cell_texts):
                        course_name = cell_texts[field_indices['course_name']]
                    else:
                        # 智能猜測：通常課程名稱是較長的文字欄位
                        for i, text in enumerate(cell_texts):
                            if len(text) > 2 and not text.isdigit() and '.' not in text and text not in ['必修', '選修', '-', '']:
                                course_name = text
                                break
                    
                    if not course_name or course_name in ['', '-', '無', '小計', '合計']:
                        print(f"   跳過第 {row_idx+1} 行：無有效課程名稱 ('{course_name}')")
                        continue
                    
                    # 智能提取學分
                    credits = 0
                    if 'credits' in field_indices and field_indices['credits'] < len(cell_texts):
                        credits_text = cell_texts[field_indices['credits']]
                        try:
                            if credits_text and credits_text.replace('.', '').isdigit():
                                credits = int(float(credits_text))
                        except:
                            credits = 0
                    else:
                        # 智能猜測：找數字且通常在1-6範圍內
                        for text in cell_texts:
                            try:
                                val = float(text)
                                if 1 <= val <= 6:
                                    credits = int(val)
                                    break
                            except:
                                continue
                    
                    # 智能提取成績
                    grade = 0.0
                    if 'grade' in field_indices and field_indices['grade'] < len(cell_texts):
                        grade_text = cell_texts[field_indices['grade']]
                        try:
                            if grade_text and grade_text.replace('.', '').replace('-', '').isdigit():
                                grade = float(grade_text)
                        except:
                            grade = 0.0
                    else:
                        # 智能猜測：找0-100範圍的數字
                        for text in cell_texts:
                            try:
                                val = float(text)
                                if 0 <= val <= 100:
                                    grade = val
                                    break
                            except:
                                continue
                    
                    # 提取其他資訊
                    required = ""
                    if 'required' in field_indices and field_indices['required'] < len(cell_texts):
                        required = cell_texts[field_indices['required']]
                    
                    midterm = ""
                    if 'midterm' in field_indices and field_indices['midterm'] < len(cell_texts):
                        midterm = cell_texts[field_indices['midterm']]
                    
                    item_no = ""
                    if 'item_no' in field_indices and field_indices['item_no'] < len(cell_texts):
                        item_no = cell_texts[field_indices['item_no']]
                    else:
                        item_no = str(row_idx + 1)
                    
                    hours = ""
                    if 'hours' in field_indices and field_indices['hours'] < len(cell_texts):
                        hours = cell_texts[field_indices['hours']]
                    
                    course_type = ""
                    if 'course_type' in field_indices and field_indices['course_type'] < len(cell_texts):
                        course_type = cell_texts[field_indices['course_type']]
                    
                    remarks = ""
                    if 'remarks' in field_indices and field_indices['remarks'] < len(cell_texts):
                        remarks = cell_texts[field_indices['remarks']]
                    
                    # 創建課程資訊
                    course_info = {
                        "course_code": item_no,
                        "course_name": course_name,
                        "credits": credits,
                        "grade": grade,
                        "grade_level": "",
                        "required": required,
                        "semester": "",
                        "midterm_grade": midterm,
                        "course_type": course_type,
                        "hours": hours,
                        "remarks": remarks,
                        "raw_data": cell_texts
                    }
                    
                    courses.append(course_info)
                    print(f"   ✅ 解析課程: {course_name} | {credits}學分 | {grade}分 | {required}")
                
                except Exception as e:
                    print(f"   ⚠️ 解析第 {row_idx+1} 行時發生錯誤: {str(e)}")
                    continue
            
            print(f"✅ 總共解析出 {len(courses)} 門課程")
            
        except Exception as e:
            print(f"⚠️ 解析成績表格時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return {"courses": courses}
    
    def _convert_to_gpa(self, grade: float) -> float:
        """
        將百分制成績轉換為4.0制GPA
        
        Args:
            grade: 百分制成績
            
        Returns:
            4.0制GPA分數
        """
        if grade >= 90:
            return 4.0
        elif grade >= 80:
            return 3.0
        elif grade >= 70:
            return 2.0
        elif grade >= 60:
            return 1.0
        else:
            return 0.0
    
    def _extract_summary_info(self, html_content: str, info: Dict[str, Any]) -> None:
        """
        從HTML內容中提取摘要統計資訊
        針對 ag008.jsp 格式的總平均等資訊
        
        Args:
            html_content: HTML內容
            info: 要更新的資訊字典
        """
        import re
        
        try:
            print("🔍 提取摘要統計資訊...")
            
            # 提取總平均 - ag008.jsp 格式: "總平均：80.09"
            avg_patterns = [
                r"總平均[:：]\s*([0-9.]+)",
                r"總平均\s*[:：]?\s*([0-9.]+)",
                r"平均[:：]\s*([0-9.]+)"
            ]
            
            total_avg_found = False
            for pattern in avg_patterns:
                avg_match = re.search(pattern, html_content)
                if avg_match:
                    avg_value = float(avg_match.group(1))
                    info["summary"]["total_average"] = avg_value
                    print(f"   ✅ 找到總平均: {avg_value}")
                    total_avg_found = True
                    break
            
            if not total_avg_found:
                print("   ⚠️ 未找到總平均資訊")
            
            # 提取學期平均
            semester_avg_patterns = [
                r"學期平均[:：]\s*([0-9.]+)",
                r"本學期平均[:：]\s*([0-9.]+)"
            ]
            
            for pattern in semester_avg_patterns:
                semester_avg_match = re.search(pattern, html_content)
                if semester_avg_match:
                    sem_avg = float(semester_avg_match.group(1))
                    info["summary"]["semester_average"] = sem_avg
                    print(f"   ✅ 找到學期平均: {sem_avg}")
                    break
            
            # 提取操行成績
            conduct_patterns = [
                r"操行成績[:：]\s*([0-9.]+)",
                r"操行[:：]\s*([0-9.]+)"
            ]
            
            for pattern in conduct_patterns:
                conduct_match = re.search(pattern, html_content)
                if conduct_match:
                    conduct = float(conduct_match.group(1))
                    info["summary"]["conduct_grade"] = conduct
                    print(f"   ✅ 找到操行成績: {conduct}")
                    break
            
            # 如果有總平均但沒有 GPA，用總平均作為學期 GPA
            if "total_average" in info["summary"] and info.get("semester_gpa", 0) == 0:
                # 將百分制轉換為 4.0 制 GPA
                total_avg = info["summary"]["total_average"]
                converted_gpa = self._convert_to_gpa(total_avg)
                info["semester_gpa"] = converted_gpa
                info["gpa"] = converted_gpa
                print(f"   📊 用總平均計算GPA: {total_avg} -> {converted_gpa}")
            
        except Exception as e:
            print(f"⚠️ 提取摘要資訊時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def get_grades_summary(self, student_id: str, academic_year: str = "113", semester: str = "2") -> Dict[str, Any]:
        """
        獲取成績摘要資訊（包含解析後的基本資訊）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度
            semester: 學期
            
        Returns:
            成績摘要資訊
        """
        result = {
            "success": False,
            "student_id": student_id,
            "academic_year": academic_year,
            "semester": semester,
            "raw_html": None,
            "parsed_info": None,
            "file_path": None,
            "query_time": datetime.now().isoformat()
        }
        
        # 查詢成績
        grades_result = self.get_grades(student_id, academic_year, semester)
        
        if grades_result and grades_result.get("success"):
            result["success"] = True
            html_content = grades_result.get("html_content")
            result["raw_html"] = html_content
            
            # 解析成績資訊
            result["parsed_info"] = self.parse_grades_info(html_content)
            
            print(f"📊 成績摘要:")
            if result["parsed_info"]["student_name"]:
                print(f"   學生姓名: {result['parsed_info']['student_name']}")
            print(f"   課程數量: {result['parsed_info']['course_count']} 門")
            print(f"   總學分: {result['parsed_info']['total_credits']} 學分")
            print(f"   已獲得學分: {result['parsed_info']['earned_credits']} 學分")
            print(f"   學期GPA: {result['parsed_info']['semester_gpa']}")
            print(f"   有成績表格: {'是' if result['parsed_info']['grades_table_found'] else '否'}")
        else:
            # 傳遞錯誤資訊
            if grades_result:
                result["error"] = grades_result.get("error", "unknown")
                result["message"] = grades_result.get("message", "查詢失敗")
                result["details"] = grades_result.get("details", "")
            else:
                result["error"] = "unknown"
                result["message"] = "查詢失敗"
                result["details"] = "無法獲取成績資料"
            
            print(f"❌ 成績摘要失敗: {result['message']}")
        
        return result
    
    def get_current_grades(self, student_id: str) -> Optional[Dict[str, Any]]:
        """
        獲取學生當前學期成績 (為了兼容舊 API)
        
        Args:
            student_id: 學生ID
            
        Returns:
            成績資訊字典，包含 courses, semester_info, extraction_time 等
        """
        try:
            # 使用當前學年度和學期
            current_academic_year = "113"
            current_semester = "2"
            
            print(f"📊 獲取學生 {student_id} 的當前成績...")
            
            # 使用 get_grades_summary 獲取完整資訊
            summary = self.get_grades_summary(student_id, current_academic_year, current_semester)
            
            if not summary["success"]:
                return None
            
            parsed_info = summary["parsed_info"]
            
            # 轉換為舊 API 期望的格式
            result = {
                "student_id": student_id,
                "semester_info": {
                    "academic_year": current_academic_year,
                    "semester": current_semester,
                    "student_name": parsed_info.get("student_name")
                },
                "courses": parsed_info.get("courses", []),
                "course_count": parsed_info.get("course_count", 0),
                "total_credits": parsed_info.get("total_credits", 0),
                "earned_credits": parsed_info.get("earned_credits", 0),
                "gpa": parsed_info.get("gpa", 0.0),
                "semester_gpa": parsed_info.get("semester_gpa", 0.0),
                "grades_table_found": parsed_info.get("grades_table_found", False),
                "summary": parsed_info.get("summary", {}),
                "extraction_time": summary["query_time"],
                "file_path": summary["file_path"],
                "raw_html_length": len(summary["raw_html"]) if summary["raw_html"] else 0
            }
            
            print(f"✅ 成功獲取當前成績資訊")
            return result
            
        except Exception as e:
            print(f"❌ 獲取當前成績時發生錯誤: {str(e)}")
            return None
        
    def get_semester_grades(self, student_id: str, academic_year: str = "113", semester: str = "2") -> Optional[Dict[str, Any]]:
        """
        獲取學生指定學期成績
        
        Args:
            student_id: 學生ID
            academic_year: 學年度
            semester: 學期
            
        Returns:
            成績資訊字典，符合前端期望的格式
        """
        try:
            print(f"📊 獲取學生 {student_id} 的 {academic_year} 學年第 {semester} 學期成績...")
            
            # 使用 get_grades_summary 獲取完整資訊
            summary = self.get_grades_summary(student_id, academic_year, semester)
            
            if not summary["success"]:
                return None
            
            parsed_info = summary["parsed_info"]
            courses = parsed_info.get("courses", [])
            
            # 轉換 courses 為前端期望的 grades 格式
            grades = []
            for course in courses:
                grade_item = {
                    "course_name": course.get("course_name", ""),
                    "credits": course.get("credits", 0),
                    "required_optional": course.get("required", ""),
                    "midterm_score": course.get("midterm_grade", ""),
                    "final_score": str(course.get("grade", "")),
                    "score": str(course.get("grade", "")),  # 主要成績
                    "notes": course.get("remarks", "")
                }
                grades.append(grade_item)
            
            # 計算學分完成率
            total_credits = parsed_info.get("total_credits", 0)
            earned_credits = parsed_info.get("earned_credits", 0)
            credit_completion_rate = round((earned_credits / total_credits * 100), 1) if total_credits > 0 else 0.0
            
            # 構建符合前端期望的完整格式
            result = {
                "success": True,
                "student_name": parsed_info.get("student_name", ""),
                "student_id": student_id,
                "academic_year": academic_year,
                "semester": semester,
                "grades": grades,  # 前端期望的是 grades 而不是 courses
                "statistics": {
                    "overall_average": str(parsed_info.get("summary", {}).get("total_average", "")),
                    "conduct_score": str(parsed_info.get("summary", {}).get("conduct_grade", "")),
                    "class_rank": "",
                    "class_total": "",
                    "department_rank": "",
                    "department_total": ""
                },
                "grades_table_found": parsed_info.get("grades_table_found", False),
                "total_credits": total_credits,
                "earned_credits": earned_credits,
                "gpa": parsed_info.get("gpa", 0.0),
                "semester_summary": {
                    "total_courses": len(grades),
                    "total_credits": total_credits,
                    "earned_credits": earned_credits,
                    "gpa": parsed_info.get("gpa", 0.0),
                    "credit_completion_rate": credit_completion_rate
                },
                "extraction_time": summary.get("query_time"),
                "no_data": len(grades) == 0,  # 如果沒有課程就標記為無資料
                "message": "無相關資料" if len(grades) == 0 else ""
            }
            
            print(f"✅ 成功獲取 {academic_year} 學年第 {semester} 學期成績")
            print(f"   課程數量: {len(grades)} 門")
            print(f"   總學分: {total_credits} 學分")
            print(f"   學期GPA: {result['gpa']}")
            print(f"   學分完成率: {credit_completion_rate}%")
            
            return result
            
        except Exception as e:
            print(f"❌ 獲取學期成績時發生錯誤: {str(e)}")
            return None


# 創建全域實例
grades_service = GradesService()
