# -*- coding: utf-8 -*-
"""
期中預警查詢服務
使用已儲存的session訪問 mobile.nkust.edu.tw/Student/Grades/MidWarning 擷取期中預警資料
（登入和儲存session由 nkust_mobile 服務負責）
"""
import requests
import urllib3
import time
import json
import os
from datetime import datetime
from typing import Optional, Dict, Any, List
from app.services.session_manager import session_manager
from bs4 import BeautifulSoup
import re

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class MidWarningService:
    """期中預警查詢服務 - 僅負責使用已儲存的session查詢期中預警"""
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.midwarning_url = f"{self.base_url}/Student/Grades/MidWarning"
        self.login_page_url = f"{self.base_url}/"    
    def get_midwarning(self, student_id: str, academic_year: str = "114", semester: str = "1") -> Optional[str]:
        """
        使用已儲存的session查詢期中預警
        （前提：用戶已經通過 nkust_mobile 服務登入並儲存了session）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設 114)
            semester: 學期 (預設 2)
            
        Returns:
            期中預警 HTML 內容，如果失敗則返回 None
        """
        try:
            print(f"⚠️ 開始查詢期中預警 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 檢查 session 是否存在且有效
            session_info = session_manager.get_session(student_id)
            if not session_info or not session_info.get('is_active'):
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
            
            # 使用cookies訪問期中預警頁面
            return self._fetch_midwarning_with_session(mobile_cookies, academic_year, semester, student_id)
            
        except Exception as e:
            print(f"❌ 查詢期中預警時發生錯誤: {str(e)}")
            return None
    
    def _fetch_midwarning_with_session(self, cookies: Dict[str, str], academic_year: str, semester: str, student_id: str) -> Optional[str]:
        """使用已驗證的session獲取期中預警資料"""
        try:
            print(f"🔍 使用已儲存的 mobile.nkust.edu.tw session 查詢期中預警")
            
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
            
            # 第一步：發送GET請求獲取期中預警頁面（包含表單）
            print(f"   正在發送 GET 請求到: {self.midwarning_url}")
            get_response = session.get(self.midwarning_url, headers=headers, allow_redirects=True, timeout=30)
            
            print(f"   GET 響應狀態碼: {get_response.status_code}")
            
            if get_response.status_code != 200:
                print(f"❌ GET 請求失敗，狀態碼: {get_response.status_code}")
                return None
            
            # 儲存GET回應以供調試
            self._save_debug_html(get_response.text, student_id, academic_year, semester, "GET_response")
            
            # 解析GET響應以獲取表單token
            soup = BeautifulSoup(get_response.text, 'html.parser')
            
            # 查找RequestVerificationToken
            token_input = soup.find('input', {'name': '__RequestVerificationToken'})
            verification_token = token_input.get('value') if token_input else None
            
            if verification_token:
                print(f"   找到 RequestVerificationToken: {verification_token[:20]}...")
            else:
                print("   ⚠️ 未找到 RequestVerificationToken")
            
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
                "Referer": self.midwarning_url
            })
            
            # 發送POST請求
            print(f"   正在發送 POST 請求到: {self.midwarning_url}")
            response = session.post(self.midwarning_url, headers=post_headers, data=post_data, allow_redirects=True, timeout=30)
            
            print(f"   POST 響應狀態碼: {response.status_code}")
            print(f"   響應內容長度: {len(response.text)} 字符")
            
            if response.status_code == 200:
                # 儲存POST回應以供調試
                self._save_debug_html(response.text, student_id, academic_year, semester, "POST_response")
                
                # 驗證回應內容
                validation_result = self._validate_midwarning_content(response.text, student_id)
                
                if validation_result['is_valid']:
                    print("✅ 成功獲取期中預警內容")
                    print(f"   內容長度: {len(response.text)} 字符")
                    print(f"   驗證結果: {validation_result['message']}")
                      
                    # 更新session最後驗證時間
                    session_manager.update_last_validated(student_id)
                    print(f"✅ Session驗證時間已更新: {student_id}")
                    
                    return response.text
                else:
                    print(f"❌ {validation_result['message']}")
                    if validation_result.get('auth_error'):
                        print("   標記 session 為無效")
                        session_manager.invalidate_session(student_id)
                        print(f"⚠️ Session已標記為無效: {student_id}")
                    return None
            else:
                print(f"❌ 獲取期中預警失敗，狀態碼: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ 獲取期中預警時發生錯誤: {str(e)}")
            return None
      
    def _save_debug_html(self, html_content: str, student_id: str, academic_year: str, semester: str, request_type: str):
        """儲存HTML回應以供調試"""
        try:
            # 創建 midwarning_debug 目錄如果不存在
            debug_dir = "midwarning_debug"
            if not os.path.exists(debug_dir):
                os.makedirs(debug_dir)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"midwarning_{student_id}_{academic_year}_{semester}_{request_type}_{timestamp}.html"
            filepath = os.path.join(debug_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            print(f"   💾 調試HTML已儲存: {filepath}")
            
        except Exception as e:
            print(f"   ⚠️ 儲存調試HTML時發生錯誤: {str(e)}")
    
    def _validate_midwarning_content(self, html_content: str, student_id: str) -> Dict[str, Any]:
        """驗證期中預警內容是否有效"""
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
            
            # 檢查是否為真正的登入頁面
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
              
            # 檢查期中預警有效內容
            midwarning_indicators = [
                "期中預警", "Mid Warning", "預警", "Warning", "期中成績預警",
                "課程名稱", "科目名稱", "課程代碼", "授課教師", "預警原因",
                "Student/Grades/MidWarning", "datatable", "預警查詢",
                "缺課", "作業", "期中考", "平時成績", "出席", "學習狀況"
            ]
            
            found_indicators = []
            for indicator in midwarning_indicators:
                if indicator in html_content:
                    found_indicators.append(indicator)
            
            # 檢查學生ID是否匹配（如果提供的話）
            if student_id and student_id in html_content:
                found_indicators.append("學生ID匹配")
            
            # 檢查是否包含表格結構（預警通常以表格形式呈現）
            if '<table' in html_content and '</table>' in html_content:
                found_indicators.append("包含表格結構")
            
            # 只要找到2個或以上有效指標就認為是有效期中預警頁面
            if len(found_indicators) >= 2:
                return {
                    'is_valid': True,
                    'message': f'有效期中預警內容，包含: {", ".join(found_indicators)}',
                    'auth_error': False
                }
            else:
                return {
                    'is_valid': False,
                    'message': f'期中預警內容無效，僅找到: {", ".join(found_indicators) if found_indicators else "無"}',
                    'auth_error': False
                }
                
        except Exception as e:
            return {
                'is_valid': False,
                'message': f'驗證過程發生錯誤: {str(e)}',
                'auth_error': False
            }
      
    def parse_midwarning_info(self, html_content: str) -> Dict[str, Any]:
        """
        解析期中預警HTML內容，提取結構化資料
        
        Args:
            html_content: 期中預警頁面的HTML內容
            
        Returns:
            包含期中預警資訊的字典
        """
        info = {
            "student_name": "",
            "student_id": "",
            "academic_year": "",
            "semester": "",
            "warnings": [],
            "warning_table_found": False,
            "total_warnings": 0,
            "extraction_time": datetime.now().isoformat()
        }
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 提取學生基本資訊
            self._extract_student_info(soup, info)
            
            # 提取期中預警表格
            self._extract_warnings_table(soup, info)
            
            print(f"✅ 期中預警解析完成:")
            print(f"   學生: {info['student_name']} ({info['student_id']})")
            print(f"   學期: {info['academic_year']}-{info['semester']}")
            print(f"   預警課程數: {len(info['warnings'])}")
            
            return info
            
        except Exception as e:
            print(f"❌ 解析期中預警時發生錯誤: {str(e)}")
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
            else:
                # 預設值
                info["academic_year"] = "114"
                info["semester"] = "1"
                    
        except Exception as e:
            print(f"⚠️ 提取學生資訊時發生錯誤: {str(e)}")
    
    def _extract_warnings_table(self, soup: BeautifulSoup, info: Dict[str, Any]):
        """從HTML中提取期中預警表格資料"""
        try:
            # 尋找期中預警表格 - 查找包含 id="datatable" 的表格
            tables = soup.find_all('table')
            print(f"🔍 找到 {len(tables)} 個表格")
            
            warnings_table = None
            
            # 優先查找id為datatable的表格
            datatable = soup.find('table', {'id': 'datatable'})
            if datatable:
                warnings_table = datatable
                print("✅ 找到 id='datatable' 的期中預警表格")
            else:
                # 如果沒有找到，查找包含預警相關內容的表格
                for i, table in enumerate(tables):
                    table_text = table.get_text()
                    if any(keyword in table_text for keyword in ["課程名稱", "預警", "Warning", "原因"]):
                        warnings_table = table
                        print(f"✅ 在第 {i+1} 個表格中找到期中預警資料")
                        break
            
            if warnings_table:
                info["warning_table_found"] = True
                # 解析表格內容
                self._parse_warnings_table(warnings_table, info)
            else:
                print("❌ 未找到期中預警表格")
                    
        except Exception as e:
            print(f"⚠️ 提取期中預警表格時發生錯誤: {str(e)}")
    
    def _parse_warnings_table(self, table_element, info: Dict[str, Any]):
        """解析期中預警表格內容 - 參考原本的實作但簡化"""
        try:
            rows = table_element.find_all('tr')
            print(f"� 期中預警表格有 {len(rows)} 行")
            
            if len(rows) < 2:
                print("⚠️ 期中預警表格行數不足")
                return
            
            # 解析每一行資料，跳過表頭
            for row_idx, row in enumerate(rows[1:], 1):
                try:
                    # 檢查這一行是否包含課程資料（不是空行）
                    if not row.get_text(strip=True):
                        continue
                    
                    # 找到所有的td欄位
                    all_cells = row.find_all('td')
                    
                    # 從HTML結構可以看出，桌面版的欄位有特定的class模式
                    desktop_cells = []
                    for cell in all_cells:
                        cell_classes = cell.get('class', [])
                        if 'align-middle' in cell_classes and 'd-none' in cell_classes and 'd-lg-table-cell' in cell_classes:
                            desktop_cells.append(cell)
                    
                    # 如果找不到桌面版欄位，嘗試直接取前7個td
                    if len(desktop_cells) < 6:
                        desktop_cells = all_cells[:7] if len(all_cells) >= 7 else all_cells
                    
                    if len(desktop_cells) >= 6:  # 至少需要6個欄位
                        # 根據HTML結構提取資料
                        course_name = desktop_cells[0].get_text(strip=True) if len(desktop_cells) > 0 else ""
                        class_name = desktop_cells[1].get_text(strip=True) if len(desktop_cells) > 1 else ""
                        group = desktop_cells[2].get_text(strip=True) if len(desktop_cells) > 2 else ""
                        instructor = desktop_cells[3].get_text(strip=True) if len(desktop_cells) > 3 else ""
                        warning_status_raw = desktop_cells[4].get_text(strip=True) if len(desktop_cells) > 4 else ""
                        warning_reason = desktop_cells[5].get_text(strip=True) if len(desktop_cells) > 5 else ""
                        remarks = desktop_cells[6].get_text(strip=True) if len(desktop_cells) > 6 else ""
                        
                        # 跳過空的課程名稱或明顯是表格標題的行
                        if not course_name or course_name in ['課程名稱', '科目', '課程']:
                            continue
                        
                        # 預警狀態判斷
                        warning_status_cleaned = warning_status_raw.strip()
                        has_warning = warning_status_cleaned == "是"
                        
                        course_info = {
                            "course_name": course_name,
                            "class_name": class_name,
                            "group": group,
                            "instructor": instructor,
                            "warning_status": "是" if has_warning else "否",
                            "warning_reason": warning_reason.strip(),
                            "remarks": remarks.strip(),
                            "academic_year": info.get("academic_year", "114"),
                            "semester": info.get("semester", "1")
                        }
                        
                        # 只記錄有預警的課程
                        if has_warning:
                            info["warnings"].append(course_info)
                            print(f"⚠️  發現預警課程: {course_name} - {warning_reason}")
                            
                except Exception as e:
                    print(f"❌ 解析表格第 {row_idx} 行時發生錯誤: {str(e)}")
                    continue
            
            info["total_warnings"] = len(info["warnings"])
            print(f"✅ 解析出 {len(info['warnings'])} 門預警課程")
            
        except Exception as e:
            print(f"⚠️ 解析期中預警表格時發生錯誤: {str(e)}")
    
    def get_midwarning_summary(self, student_id: str, academic_year: str = "114", semester: str = "1") -> Dict[str, Any]:
        """
        獲取期中預警摘要資訊（包含解析後的詳細資訊）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度
            semester: 學期
            
        Returns:
            期中預警摘要資訊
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
        
        # 查詢期中預警
        html_content = self.get_midwarning(student_id, academic_year, semester)
        
        if html_content:
            result["success"] = True
            result["raw_html"] = len(html_content)  # 只記錄長度，不儲存完整HTML
            
            # 解析期中預警資訊
            parsed_info = self.parse_midwarning_info(html_content)
            result["parsed_info"] = parsed_info
            
            # 記錄檔案路徑
            result["file_path"] = f"midwarning/midwarning_{student_id}_{academic_year}_{semester}.html"
            
            print(f"⚠️ 期中預警摘要:")
            print(f"   學生姓名: {parsed_info.get('student_name', 'N/A')}")
            print(f"   預警課程數量: {len(parsed_info.get('warnings', []))} 門")
            print(f"   有預警表格: {'是' if parsed_info.get('warning_table_found') else '否'}")
        
        return result
    
    def get_current_midwarning(self, student_id: str) -> Optional[Dict[str, Any]]:
        """
        獲取當前學期期中預警（114-2學期）
        
        Args:
            student_id: 學生ID
            
        Returns:
            當前學期期中預警資訊
        """
        return self.get_midwarning_summary(student_id, "114", "1")


# 建立全域期中預警服務實例
midwarning_service = MidWarningService()
