# -*- coding: utf-8 -*-
"""
課表查詢服務
使用已儲存的session造訪 ag_pro/ag222.jsp 擷取課表資料
（登入和儲存session由 nkust_portal 服務負責）
"""
import requests
import urllib3
import time
import json
from datetime import datetime
from typing import Optional, Dict, Any, Tuple
from app.services.session_manager import session_manager
from app.core.config import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class ScheduleService:
    """課表查詢服務 - 僅負責使用已儲存的session查詢課表"""
    def __init__(self):
        self.base_url = "https://webap.nkust.edu.tw/nkust"
        self.schedule_url = f"{self.base_url}/ag_pro/ag222.jsp"
        self.login_page_url = f"{self.base_url}/index_main.html?1111"
    
    def get_schedule(self, student_id: str, academic_year: str = None, semester: str = None) -> Optional[str]:
        """
        使用已儲存的session查詢課表
        （前提：用戶已經通過 nkust_portal 服務登入並儲存了session）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            課表 HTML 內容，如果失敗則返回 None
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        try:
            print(f"📅 開始查詢課表 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 從 session 管理器獲取 session 資料
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 未找到學生 {student_id} 的 session 資料")
                print("   請確保用戶已通過 nkust_portal 服務登入")
                return None
            
            # 檢查 session 是否活躍
            if not session_info.get('is_active', True):
                print(f"❌ 學生 {student_id} 的 session 已被標記為無效")
                return None            # 獲取 session 資料中的 cookies (只使用 main_portal)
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
                return None
            
            if not cookies:
                print(f"❌ main_portal 中未找到 cookies for {student_id}")
                return None
            
            print(f"🔍 使用已儲存的 webap.nkust.edu.tw session 查詢課表")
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
            
            # 準備課表查詢資料 (根據成功的測試格式)
            score_data = {
                "yms": f"{academic_year},{semester}",
                "spath": "ag_pro/ag222.jsp?",
                "arg01": academic_year,
                "arg02": semester
            }
            
            print(f"   查詢參數: {score_data}")
            
            # 發送 POST 請求到課表查詢頁面
            print(f"   正在發送 POST 請求到: {self.schedule_url}")
            score_response = session.post(
                self.schedule_url,
                data=score_data, 
                headers=headers, 
                verify=False,
                timeout=30
            )
            score_response.raise_for_status()
            
            print(f"   響應狀態碼: {score_response.status_code}")
            print(f"   響應內容長度: {len(score_response.text)} 字符")
            
            if score_response.status_code == 200:
                html_content = score_response.text
                
                # 詳細檢查課表內容的有效性
                validation_result = self._validate_schedule_content(html_content, student_id)
                
                if validation_result['is_valid']:
                    print(f"✅ 成功獲取課表內容")
                    print(f"   內容長度: {len(html_content)} 字符")
                    print(f"   驗證結果: {validation_result['message']}")
                    
                    # 更新 session 的最後驗證時間
                    session_manager.update_last_validated(student_id)
                    
                    return html_content
                else:
                    print(f"❌ 課表內容驗證失敗: {validation_result['message']}")
                    
                    # 如果是認證問題，標記 session 為無效
                    if validation_result['auth_error']:
                        print(f"   標記 session 為無效")
                        session_manager.invalidate_session(student_id)
                    
                    return None
            else:
                print(f"❌ HTTP 錯誤: {score_response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"❌ 網路請求錯誤 for student {student_id}: {str(e)}")
            return None
        except Exception as e:
            print(f"❌ 查詢課表時發生錯誤 for student {student_id}: {str(e)}")
            return None
    
    def _validate_schedule_content(self, html_content: str, student_id: str) -> Dict[str, Any]:
        """
        驗證課表內容的有效性
        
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
        
        # 檢查課表有效內容
        schedule_indicators = [
            "課表",
            "選課清單", 
            "學期課表",
            "<table",
            "授課時間",
            "授課教師"
        ]
        
        found_indicators = []
        for indicator in schedule_indicators:
            if indicator in html_content:
                found_indicators.append(indicator)
        
        # 檢查學生姓名是否存在
        if "學生：" in html_content and student_id in html_content:
            found_indicators.append("學生資訊匹配")
        
        if len(found_indicators) >= 2:  # 至少找到2個有效指標
            return {
                'is_valid': True,
                'message': f'有效課表內容，包含: {", ".join(found_indicators)}',
                'auth_error': False
            }
        elif len(html_content) < 500:  # 內容太短
            return {
                'is_valid': False,
                'message': f'內容太短 ({len(html_content)} 字符)，可能不是有效課表',
                'auth_error': False
            }
        else:            return {
                'is_valid': False,
                'message': f'無法識別課表內容格式，找到指標: {found_indicators}',
                'auth_error': False
            }
    
    def parse_schedule_info(self, html_content: str) -> Dict[str, Any]:
        """
        解析課表 HTML 內容，提取詳細課程資訊和課表結構
        
        Args:
            html_content: 課表 HTML 內容
            
        Returns:
            解析出的課表資訊字典，包含課程詳情和時間表結構
        """
        import re
        from bs4 import BeautifulSoup
        
        info = {
            "student_name": None,
            "student_id": None,
            "course_count": 0,
            "total_credits": 0,
            "courses": [],
            "schedule_table_found": False,
            "schedule_table_html": None,
            "time_slots": [],
            "weekly_schedule": {}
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
            
            if len(tables) >= 2:
                # 獲取第二個table（課表主體）
                schedule_table = tables[1]
                info["schedule_table_found"] = True
                info["schedule_table_html"] = str(schedule_table)
                
                print(f"✅ 找到課表主體表格")
                
                # 解析課表結構
                schedule_data = self._parse_schedule_table(schedule_table)
                info.update(schedule_data)
                
            # 如果沒有找到第二個表格，嘗試查找包含課程資訊的表格
            elif len(tables) >= 1:
                for i, table in enumerate(tables):
                    table_text = table.get_text()
                    if any(keyword in table_text for keyword in ["課程", "時間", "教室", "學分"]):
                        print(f"✅ 在第 {i+1} 個表格中找到課程資訊")
                        info["schedule_table_found"] = True
                        info["schedule_table_html"] = str(table)
                        schedule_data = self._parse_schedule_table(table)
                        info.update(schedule_data)
                        break
              # 統計課程數量和學分
            info["course_count"] = len(info["courses"])
            info["total_credits"] = sum(course.get("credits", 0) for course in info["courses"])
            
            # 生成前端需要的 formatted_table 結構
            if info["schedule_table_found"]:
                info["formatted_table"] = self._generate_formatted_table(info)
            
        except Exception as e:
            print(f"⚠️ 解析課表資訊時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return info
    
    def _parse_schedule_table(self, table_element) -> Dict[str, Any]:
        """
        解析課表表格，提取課程和時間資訊
        根據NKUST課表的實際HTML結構進行解析
        
        Args:
            table_element: BeautifulSoup table 元素
            
        Returns:
            解析出的課程和時間表資訊
        """
        courses = []
        time_slots = []
        weekly_schedule = {
            "Monday": [], "Tuesday": [], "Wednesday": [], 
            "Thursday": [], "Friday": [], "Saturday": [], "Sunday": []
        }
        
        try:
            rows = table_element.find_all('tr')
            print(f"🔍 課表表格有 {len(rows)} 行")
            
            if len(rows) < 2:
                print("⚠️ 課表表格行數不足")
                return {"courses": courses, "time_slots": time_slots, "weekly_schedule": weekly_schedule}
            
            # 解析表頭（星期）
            header_row = rows[0]
            header_cells = header_row.find_all(['th', 'td'])
            day_names_chinese = []
            day_names_english = ["", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            
            for i, cell in enumerate(header_cells):
                cell_text = cell.get_text(strip=True)
                day_names_chinese.append(cell_text)
                print(f"   表頭第{i}列: {cell_text}")
            
            # 解析每一行（時間段）
            for row_idx, row in enumerate(rows[1:], 1):
                cells = row.find_all(['td', 'th'])
                
                if len(cells) < 2:
                    continue
                
                # 第一列是時間資訊
                time_cell = cells[0]
                time_text = time_cell.get_text(strip=True)
                
                # 解析時間段資訊
                time_info = self._parse_time_slot(time_text)
                if time_info:
                    time_slots.append(time_info)
                
                # 解析這個時間段每一天的課程
                for cell_idx, cell in enumerate(cells[1:], 1):
                    if cell_idx >= len(day_names_english):
                        break
                    
                    day_key = day_names_english[cell_idx]
                    day_chinese = day_names_chinese[cell_idx] if cell_idx < len(day_names_chinese) else ""
                    
                    cell_content = cell.get_text(strip=True)
                    
                    # 如果格子有內容且不是空白
                    if cell_content and cell_content not in ["", " ", "&nbsp;"]:                        # 解析課程資訊
                        course_info = self._parse_course_cell(cell_content, cell)
                        
                        if course_info:
                            # 從時間段資訊中獲取實際的節次編號
                            actual_period = time_info.get("period") if time_info else str(row_idx)
                            
                            course_info.update({
                                "day_english": day_key,
                                "day_chinese": day_chinese,
                                "time_slot": actual_period,  # 使用實際節次而非行索引
                                "time_info": time_info
                            })
                            courses.append(course_info)
                            
                            # 添加到週課表
                            if day_key and day_key in weekly_schedule:
                                weekly_schedule[day_key].append(course_info)
            
            print(f"✅ 解析出 {len(courses)} 門課程，{len(time_slots)} 個時間段")
            
        except Exception as e:
            print(f"⚠️ 解析課表表格時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return {
            "courses": courses,
            "time_slots": time_slots,
            "weekly_schedule": weekly_schedule
        }
    
    def _parse_time_slot(self, time_text: str) -> Optional[Dict[str, Any]]:
        """
        解析時間段資訊
        
        Args:
            time_text: 時間文字內容，例如 "第 1 節\n0810-0900"
            
        Returns:
            時間段資訊字典
        """
        try:
            import re
            
            # 清理文本
            text = re.sub(r'\s+', ' ', time_text).strip()
              # 解析節次
            period_match = re.search(r'第\s*([MA\d]+)\s*節', text)
            period = period_match.group(1) if period_match else None
            
            # 解析時間範圍
            time_match = re.search(r'(\d{4})-(\d{4})', text)
            start_time = None
            end_time = None
            
            if time_match:
                start_time = f"{time_match.group(1)[:2]}:{time_match.group(1)[2:]}"
                end_time = f"{time_match.group(2)[:2]}:{time_match.group(2)[2:]}"
            
            return {
                "period": period,
                "start_time": start_time,
                "end_time": end_time,
                "raw_text": text
            }
        except Exception as e:
            print(f"⚠️ 解析時間段時發生錯誤: {str(e)}")
            return {
                "period": None,
                "start_time": None,
                "end_time": None,
                "raw_text": time_text
            }
    
    def _parse_course_cell(self, cell_text: str, cell_element) -> Optional[Dict[str, Any]]:
        """
        解析課程格子的內容
        根據NKUST課表HTML結構：<td>[課程名稱]<br/>[教師]<br/>[教室]<br/></td>
        
        Args:
            cell_text: 格子的文字內容
            cell_element: BeautifulSoup cell 元素
            
        Returns:
            課程資訊字典
        """
        try:
            import re
            
            # 清理文本
            text = cell_text.strip()
            
            if not text or text in ["", " ", "&nbsp;"]:
                return None
            
            course_info = {
                "course_code": None,
                "course_name": None,
                "instructor": None,
                "classroom": None,
                "credits": 0,
                "raw_text": text
            }
            
            # 方法1: 從HTML結構直接解析（最準確的方法）
            if cell_element and hasattr(cell_element, 'contents'):
                # 檢查是否有<br>標籤，這是課程格子的標誌
                br_tags = cell_element.find_all('br')
                if br_tags:
                    # 使用按BR分隔的方法解析
                    parts_by_br = []
                    current_text = ""
                    
                    for content in cell_element.contents:
                        if hasattr(content, 'name') and content.name == 'br':
                            if current_text.strip():
                                parts_by_br.append(current_text.strip())
                            current_text = ""
                        else:
                            current_text += str(content)
                    
                    if current_text.strip():
                        parts_by_br.append(current_text.strip())
                      # 根據NKUST的三行結構解析：課程名稱、教師、教室
                    if len(parts_by_br) >= 3:
                        course_info["course_name"] = parts_by_br[0]
                        course_info["instructor"] = parts_by_br[1]
                        course_info["classroom"] = parts_by_br[2] if parts_by_br[2].strip() else ""
                        
                        print(f"   📚 BR解析: {course_info['course_name']} | {course_info['instructor']} | {course_info['classroom'] or '無教室'}")
                        return course_info
                    elif len(parts_by_br) >= 2:
                        course_info["course_name"] = parts_by_br[0]
                        course_info["instructor"] = parts_by_br[1]
                        course_info["classroom"] = ""  # 沒有教室資訊時設為空字串
                        
                        print(f"   📚 BR解析: {course_info['course_name']} | {course_info['instructor']} | 無教室")
                        return course_info
                    elif len(parts_by_br) >= 1:
                        course_info["course_name"] = parts_by_br[0]
                        course_info["instructor"] = ""  # 沒有教師資訊時設為空字串
                        course_info["classroom"] = ""   # 沒有教室資訊時設為空字串
                        
                        print(f"   📚 BR解析: {course_info['course_name']} | 無教師 | 無教室")
                        return course_info
                        
                # 如果沒有BR標籤，嘗試從文本內容解析
                text_parts = []
                for content in cell_element.contents:
                    try:
                        if hasattr(content, 'strip') and callable(getattr(content, 'strip', None)):
                            # 這是文本節點
                            clean_text = content.strip()
                            if clean_text and clean_text not in ["", " ", "&nbsp;"]:
                                text_parts.append(clean_text)
                    except Exception:
                        # 忽略解析錯誤，繼續下一個內容
                        continue
                  # 根據NKUST的三行結構解析：課程名稱、教師、教室
                if len(text_parts) >= 3:
                    course_info["course_name"] = text_parts[0]
                    course_info["instructor"] = text_parts[1]
                    course_info["classroom"] = text_parts[2] if text_parts[2].strip() else ""
                    
                    print(f"   📚 HTML解析: {course_info['course_name']} | {course_info['instructor']} | {course_info['classroom'] or '無教室'}")
                    return course_info
                elif len(text_parts) >= 2:
                    course_info["course_name"] = text_parts[0]
                    course_info["instructor"] = text_parts[1]
                    course_info["classroom"] = ""  # 沒有教室資訊時設為空字串
                    
                    print(f"   📚 HTML解析: {course_info['course_name']} | {course_info['instructor']} | 無教室")
                    return course_info
                elif len(text_parts) >= 1:
                    course_info["course_name"] = text_parts[0]
                    course_info["instructor"] = ""  # 沒有教師資訊時設為空字串
                    course_info["classroom"] = ""   # 沒有教室資訊時設為空字串
                    
                    print(f"   📚 HTML解析: {course_info['course_name']} | 無教師 | 無教室")
                    return course_info
              # 方法2: 使用換行符分隔解析（備用方法）
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            
            if len(lines) >= 3:
                course_info["course_name"] = lines[0]
                course_info["instructor"] = lines[1]
                course_info["classroom"] = lines[2] if lines[2].strip() else ""
                
                print(f"   📚 換行解析: {course_info['course_name']} | {course_info['instructor']} | {course_info['classroom'] or '無教室'}")
                return course_info
            elif len(lines) >= 2:
                course_info["course_name"] = lines[0]
                course_info["instructor"] = lines[1]
                course_info["classroom"] = ""  # 沒有教室資訊時設為空字串
                
                print(f"   📚 換行解析: {course_info['course_name']} | {course_info['instructor']} | 無教室")
                return course_info
            elif len(lines) >= 1:
                course_info["course_name"] = lines[0]
                course_info["instructor"] = ""  # 沒有教師資訊時設為空字串
                course_info["classroom"] = ""   # 沒有教室資訊時設為空字串
                
                print(f"   📚 換行解析: {course_info['course_name']} | 無教師 | 無教室")
                return course_info
                
                print(f"   📚 換行解析: {course_info['course_name']} | {course_info['instructor']} | 無教室")
                return course_info
            elif len(lines) >= 1:
                course_info["course_name"] = lines[0]
                course_info["instructor"] = ""  # 沒有教師資訊時設為空字串
                course_info["classroom"] = ""   # 沒有教室資訊時設為空字串
                
                print(f"   📚 換行解析: {course_info['course_name']} | 無教師 | 無教室")
                return course_info
              # 方法3: 作為最後手段，使用原始文本
            course_info["course_name"] = text
            course_info["instructor"] = ""  # 沒有教師資訊時設為空字串
            course_info["classroom"] = ""   # 沒有教室資訊時設為空字串
            print(f"   📚 默認解析: {course_info['course_name']} | 無教師 | 無教室")
            
            return course_info
            
        except Exception as e:
            print(f"⚠️ 解析課程格子時發生錯誤: {str(e)}")
            return {
                "course_name": cell_text,
                "raw_text": cell_text,
                "course_code": None,
                "instructor": "",  # 確保教師為空字串而非None
                "classroom": "",   # 確保教室為空字串而非None
                "credits": 0
            }
    
    def get_schedule_summary(self, student_id: str, academic_year: str = None, semester: str = None) -> Dict[str, Any]:
        """
        獲取課表摘要資訊（包含解析後的基本資訊）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            課表摘要資訊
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
            "query_time": datetime.now().isoformat()
        }
        
        # 查詢課表
        html_content = self.get_schedule(student_id, academic_year, semester)
        
        if html_content:
            result["success"] = True
            result["raw_html"] = html_content
              # 解析課表資訊
            result["parsed_info"] = self.parse_schedule_info(html_content)
            
            print(f"📊 課表摘要:")
            if result["parsed_info"]["student_name"]:
                print(f"   學生姓名: {result['parsed_info']['student_name']}")
            print(f"   課程數量: {result['parsed_info']['course_count']} 門")
            print(f"   總學分: {result['parsed_info']['total_credits']} 學分")
            print(f"   有課表表格: {'是' if result['parsed_info']['schedule_table_found'] else '否'}")        
        return result
    
    def get_current_schedule(self, student_id: str) -> Optional[Dict[str, Any]]:
        """
        獲取學生當前學期課表 (為了兼容舊 API)
        
        Args:
            student_id: 學生ID
            
        Returns:
            課表資訊字典，包含 courses, semester_info, extraction_time 等
        """
        try:
            # 使用當前學年度和學期
            current_academic_year = settings.current_academic_year
            current_semester = settings.current_semester
            
            print(f"📅 獲取學生 {student_id} 的當前課表...")
            
            # 使用 get_schedule_summary 獲取完整資訊
            summary = self.get_schedule_summary(student_id, current_academic_year, current_semester)
            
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
                "courses": parsed_info.get("courses", []),  # 傳回解析後的課程詳細資訊
                "formatted_table": parsed_info.get("formatted_table"),  # 添加 formatted_table
                "course_count": parsed_info.get("course_count", 0),
                "total_credits": parsed_info.get("total_credits", 0),
                "schedule_table_found": parsed_info.get("schedule_table_found", False),
                "weekly_schedule": parsed_info.get("weekly_schedule", {}),
                "time_slots": parsed_info.get("time_slots", []),
                "extraction_time": summary["query_time"],
                "file_path": summary["file_path"],
                "raw_html_length": len(summary["raw_html"]) if summary["raw_html"] else 0
            }
            
            print(f"✅ 成功獲取當前課表資訊")
            return result
            
        except Exception as e:
            print(f"❌ 獲取當前課表時發生錯誤: {str(e)}")
            return None
        
    def get_semester_schedule(self, student_id: str, academic_year: str = None, semester: str = None) -> Optional[Dict[str, Any]]:
        """
        獲取學生指定學期課表
        
        Args:
            student_id: 學生ID
            academic_year: 學年度
            semester: 學期
            
        Returns:
            課表資訊字典，包含 courses, semester_info, extraction_time 等
        """
        try:
            print(f"📅 獲取學生 {student_id} 的 {academic_year} 學年第 {semester} 學期課表...")
            
            # 使用 get_schedule_summary 獲取完整資訊
            summary = self.get_schedule_summary(student_id, academic_year, semester)
            
            if not summary["success"]:
                return None
            
            parsed_info = summary["parsed_info"]
            
            # 轉換為 API 期望的格式
            result = {
                "success": True,
                "student_id": student_id,
                "semester_info": {
                    "academic_year": academic_year,
                    "semester": semester,
                    "student_name": parsed_info.get("student_name")
                },
                "courses": parsed_info.get("courses", []),  # 傳回解析後的課程詳細資訊
                "formatted_table": parsed_info.get("formatted_table"),  # 前端需要的格式化表格
                "extraction_time": summary.get("extraction_time"),
                "last_updated": summary.get("extraction_time")
            }
            
            print(f"✅ 成功獲取 {academic_year} 學年第 {semester} 學期課表")
            print(f"   課程數量: {len(result['courses'])} 門")
            
            return result
            
        except Exception as e:
            print(f"❌ 獲取學期課表時發生錯誤: {str(e)}")
            return None
        
    def _generate_formatted_table(self, info: Dict[str, Any]) -> Dict[str, Any]:
        """
        根據解析出的課表資訊生成前端需要的 formatted_table 結構
        
        Args:
            info: 解析出的課表資訊
            
        Returns:
            前端期望的 formatted_table 結構
        """
        try:
            # 定義週一到週五的映射
            weekdays = [
                {"key": "monday", "chinese": "一", "english": "Monday"},
                {"key": "tuesday", "chinese": "二", "english": "Tuesday"},
                {"key": "wednesday", "chinese": "三", "english": "Wednesday"},
                {"key": "thursday", "chinese": "四", "english": "Thursday"},
                {"key": "friday", "chinese": "五", "english": "Friday"}
            ]            # 直接使用固定的默認時間段（根據NKUST實際時間表）
            time_slots = []
            default_times = [
                ("M", "07:10", "08:00"),
                ("1", "08:10", "09:00"),
                ("2", "09:10", "10:00"),
                ("3", "10:10", "11:00"),
                ("4", "11:10", "12:00"),
                ("A", "12:10", "13:00"),
                ("5", "13:30", "14:20"),
                ("6", "14:30", "15:20"),
                ("7", "15:30", "16:20"),
                ("8", "16:30", "17:20"),
                ("9", "17:30", "18:20"),
                ("10", "18:30", "19:20"),
                ("11", "19:25", "20:15"),
                ("12", "20:20", "21:10"),
                ("13", "21:15", "22:05")
            ]
            
            for period, start, end in default_times:
                time_slots.append({
                    "period": period,
                    "start_time": start,
                    "end_time": end,
                    "display": f"第{period}節 {start}-{end}"
                })
            
            # 建立課表映射
            schedule = {}
            courses = info.get("courses", [])
            
            for course in courses:
                day_english = course.get("day_english", "")
                time_slot = course.get("time_slot", 1)
                
                # 轉換英文星期到前端期望的格式
                day_mapping = {
                    "Monday": "monday",
                    "Tuesday": "tuesday", 
                    "Wednesday": "wednesday",
                    "Thursday": "thursday",
                    "Friday": "friday"
                }
                
                day_key = day_mapping.get(day_english)
                if day_key:
                    key = f"{day_key}_{time_slot}"
                    schedule[key] = {
                        "period": str(time_slot),
                        "display": f"第{time_slot}節",
                        "course_name": course.get("course_name", ""),
                        "instructor": course.get("instructor", ""),
                        "classroom": course.get("classroom", ""),
                        "course_code": course.get("course_code", ""),
                        "credits": course.get("credits", 0),
                        "formatted_text": f"{course.get('course_name', '')}\n{course.get('instructor', '')}\n{course.get('classroom', '')}"
                    }
            
            formatted_table = {
                "weekdays": weekdays,
                "time_slots": time_slots,
                "schedule": schedule,
                "summary": {
                    "courses_count": len(courses),
                    "total_credits": sum(course.get("credits", 0) for course in courses)
                }
            }
            
            print(f"✅ 生成 formatted_table，包含 {len(schedule)} 個課程時段")
            return formatted_table
            
        except Exception as e:
            print(f"⚠️ 生成 formatted_table 時發生錯誤: {str(e)}")
            return {
                "weekdays": [],
                "time_slots": [],
                "schedule": {},
                "summary": {"courses_count": 0, "total_credits": 0}
            }
    

# 創建全域實例
schedule_service = ScheduleService()
