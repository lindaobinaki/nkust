# -*- coding: utf-8 -*-
"""
請假查詢服務

使用已儲存的session訪問 mobile.nkust.edu.tw/Student/Absenteeism 擷取請假資料
（登入和儲存session由 nkust_mobile 服務負責）
"""

import requests
import urllib3
import time
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Optional, Dict, Any, List
from app.services.session_manager import session_manager
from bs4 import BeautifulSoup
import re

# 添加快取支援
from app.core.database import redis_client

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class LeavesService:
    """請假查詢服務 - 僅負責使用已儲存的session查詢請假記錄"""
    
    def __init__(self):
        self.base_url = "https://mobile.nkust.edu.tw"
        self.leaves_url = f"{self.base_url}/Student/Absenteeism"
        self.login_page_url = f"{self.base_url}/"
        # 快取過期時間（秒）
        self.cache_expire_time = 300  # 5分鐘
        # 線程池用於非同步預快取
        self.executor = ThreadPoolExecutor(max_workers=3)
    
    def _get_cache_key(self, student_id: str, academic_year: str, semester: str) -> str:
        """生成快取鍵值"""
        return f"leaves_cache:{student_id}:{academic_year}:{semester}"
    
    def _get_cached_leaves(self, student_id: str, academic_year: str, semester: str) -> Optional[str]:
        """從快取中獲取請假記錄"""
        try:
            cache_key = self._get_cache_key(student_id, academic_year, semester)
            cached_data = redis_client.get(cache_key)
            if cached_data:
                print(f"✅ 從快取中獲取請假記錄: {student_id}")
                # 檢查資料類型，統一轉換為字串
                if isinstance(cached_data, bytes):
                    try:
                        return cached_data.decode('utf-8')
                    except UnicodeDecodeError:
                        print(f"⚠️ 快取資料解碼失敗，刪除快取: {cache_key}")
                        redis_client.delete(cache_key)
                        return None
                elif isinstance(cached_data, str):
                    return cached_data
                else:
                    # 其他類型嘗試轉換為字串
                    return str(cached_data)
            return None
        except Exception as e:
            print(f"⚠️ 讀取快取時發生錯誤: {e}")
            return None
    
    def _cache_leaves(self, student_id: str, academic_year: str, semester: str, data: str):
        """將請假記錄存入快取"""
        try:
            cache_key = self._get_cache_key(student_id, academic_year, semester)
            # 確保資料是字串格式
            if isinstance(data, bytes):
                data = data.decode('utf-8')
            elif not isinstance(data, str):
                data = str(data)
                
            redis_client.set(cache_key, data, ex=self.cache_expire_time)
            print(f"✅ 請假記錄已存入快取: {student_id} (過期時間: {self.cache_expire_time}秒)")
        except Exception as e:
            print(f"⚠️ 存入快取時發生錯誤: {e}")

    def get_leaves(self, student_id: str, academic_year: str = "114", semester: str = "1") -> Optional[str]:
        """
        使用已儲存的session查詢請假記錄
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設 113)
            semester: 學期 (預設 2)
            
        Returns:
            請假記錄 HTML 內容，如果失敗則返回 None
        """
        try:
            print(f"📝 開始查詢請假記錄 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 從快取中獲取請假記錄
            cached_leaves = self._get_cached_leaves(student_id, academic_year, semester)
            if cached_leaves:
                print(f"✅ 快取命中，直接返回請假記錄")
                return cached_leaves
            
            # 從 session 管理器獲取 session 資料
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 未找到學生 {student_id} 的 session 資料")
                print("   請確保用戶已通過 nkust_mobile 服務登入")
                return None
            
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
            
            # 使用cookies訪問請假頁面
            return self._fetch_leaves_with_session(mobile_cookies, academic_year, semester, student_id)
            
        except Exception as e:
            print(f"❌ 查詢請假記錄時發生錯誤: {str(e)}")
            return None

    def _fetch_leaves_with_session(self, cookies: Dict[str, str], academic_year: str, semester: str, student_id: str) -> Optional[str]:
        """使用已驗證的session獲取請假資料"""
        try:
            print(f"🔍 使用已儲存的 mobile.nkust.edu.tw session 查詢請假記錄")
            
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
              # 第一步：發送GET請求獲取請假頁面（包含表單）
            print(f"   正在發送 GET 請求到: {self.leaves_url}")
            get_response = session.get(self.leaves_url, headers=headers, allow_redirects=True, timeout=10)
            
            print(f"   GET 響應狀態碼: {get_response.status_code}")
            
            if get_response.status_code != 200:
                print(f"❌ GET 請求失敗，狀態碼: {get_response.status_code}")
                return None
            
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
                "Referer": self.leaves_url
            })
            
            # 發送POST請求
            print(f"   正在發送 POST 請求到: {self.leaves_url}")
            response = session.post(self.leaves_url, headers=post_headers, data=post_data, allow_redirects=True, timeout=10)
            
            print(f"   POST 響應狀態碼: {response.status_code}")
            print(f"   響應內容長度: {len(response.text)} 字符")
            
            if response.status_code == 200:
                # 驗證回應內容
                validation_result = self._validate_leaves_content(response.text, student_id)
                
                if validation_result['is_valid']:
                    print("✅ 成功獲取請假記錄內容")
                    print(f"   內容長度: {len(response.text)} 字符")
                    print(f"   驗證結果: {validation_result['message']}")
                      # 更新session最後驗證時間
                    session_manager.update_last_validated(student_id)
                    print(f"✅ Session驗證時間已更新: {student_id}")
                    
                    # 快取請假記錄
                    self._cache_leaves(student_id, academic_year, semester, response.text)
                    
                    return response.text
                else:
                    print(f"❌ {validation_result['message']}")
                    if validation_result.get('auth_error'):
                        print("   標記 session 為無效")
                        session_manager.invalidate_session(student_id)
                        print(f"⚠️ Session已標記為無效: {student_id}")
                    return None
            else:
                print(f"❌ 獲取請假記錄失敗，狀態碼: {response.status_code}")
                return None
            
        except Exception as e:
            print(f"❌ 獲取請假記錄時發生錯誤: {str(e)}")
            return None

    def _validate_leaves_content(self, html_content: str, student_id: str) -> Dict[str, Any]:
        """驗證請假記錄內容是否有效"""
        try:
            if not html_content or len(html_content) < 100:
                return {
                    'is_valid': False,
                    'message': '內容為空或過短',
                    'auth_error': False
                }
            
            # 檢查是否包含登入頁面指標 - 更精確的檢測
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
            
            # 檢查是否包含表格結構（請假記錄通常以表格形式呈現）
            if any(pattern in html_content for pattern in ["<table", "table class", "<tr>", "<td>"]):
                found_indicators.append("包含表格結構")
            
            # 只要找到2個或以上有效指標就認為是有效請假頁面
            if len(found_indicators) >= 2:
                return {
                    'is_valid': True,
                    'message': f'有效請假內容，包含: {", ".join(found_indicators)}',
                    'auth_error': False
                }
            else:                return {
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

    def parse_leaves_data(self, html_content: str) -> Dict[str, Any]:
        """
        解析請假記錄HTML內容，提取結構化資料
        專門處理高科大校務系統的請假記錄表格結構
        
        Args:
            html_content: 請假頁面的HTML內容
            
        Returns:
            包含請假資訊的字典
        """
        if not html_content:
            return {
                'success': False,
                'message': '沒有提供HTML內容',
                'data': {}
            }
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            leaves_data = []
            
            # 專門尋找 class="table-responsive mt-3" 的 div
            table_responsive_div = soup.find('div', class_='table-responsive mt-3')
            print(f"🔍 查找 table-responsive mt-3 div: {'找到' if table_responsive_div else '未找到'}")
            
            if not table_responsive_div:
                # 嘗試查找其他可能的容器
                print("   嘗試查找其他可能的容器...")
                fallback_containers = [
                    soup.find('div', class_='table-responsive'),
                    soup.find('div', class_=re.compile(r'table.*responsive')),
                ]
                
                for container in fallback_containers:
                    if container:
                        table_responsive_div = container
                        print(f"   使用備用容器: {container.name} with class {container.get('class')}")
                        break
            
            if table_responsive_div:
                # 在找到的容器中尋找主要表格 (DataTable)
                main_table = table_responsive_div.find('table', {'id': 'datatable'})
                if not main_table:
                    main_table = table_responsive_div.find('table')
                
                if main_table:
                    print(f"✅ 找到主要請假記錄表格")
                    
                    # 獲取表頭 - 從 thead 中提取
                    thead = main_table.find('thead')
                    headers = []
                    if thead:
                        header_row = thead.find('tr')
                        if header_row:
                            header_cells = header_row.find_all('th')
                            headers = [cell.get_text(strip=True) for cell in header_cells]
                            print(f"   表頭: {headers}")                    # 獲取表格主體
                    tbody = main_table.find('tbody')
                    if tbody:
                        # 獲取所有資料行
                        data_rows = tbody.find_all('tr')
                        print(f"   找到 {len(data_rows)} 筆請假記錄")
                        
                        for row_index, row in enumerate(data_rows):
                            # 獲取所有儲存格
                            cells = row.find_all('td')
                            
                            if len(cells) >= 2:  # 至少要有日期和假單編號
                                # 提取基本資訊（前兩個欄位是日期和假單編號）
                                date_text = cells[0].get_text(strip=True) if len(cells) > 0 else ''
                                leave_id = cells[1].get_text(strip=True) if len(cells) > 1 else ''
                                
                                # 跳過空白或無效的記錄
                                if not date_text or not leave_id or len(date_text) < 3:
                                    continue
                                
                                # 確保這是一個有效的請假記錄（包含日期格式）
                                if not ('/' in date_text or '年' in date_text or '月' in date_text):
                                    continue
                                
                                leave_record = {
                                    '日期': date_text,
                                    '假單編號': leave_id
                                }
                                
                                # 解析節次資訊
                                periods_info = []
                                leave_types = {}
                                
                                # 定義節次順序 (對應表格欄位)
                                period_headers = ['M', '1', '2', '3', '4', 'A', '5', '6', '7', '8', '9', '10', '11', '12', '13']
                                
                                # 方法1: 先嘗試桌面版顯示 (d-none d-lg-table-cell)
                                desktop_found = False
                                if len(cells) >= len(period_headers) + 2:  # 確保有足夠的欄位
                                    for i, period in enumerate(period_headers):
                                        cell_index = i + 2  # 跳過日期和假單編號欄位
                                        if cell_index < len(cells):
                                            cell = cells[cell_index]
                                            # 檢查是否為桌面版顯示欄位
                                            cell_classes = cell.get('class', [])
                                            if 'd-none' in cell_classes and 'd-lg-table-cell' in cell_classes:
                                                period_value = cell.get_text(strip=True)
                                                if period_value and period_value != '　':  # 排除全形空白
                                                    periods_info.append(f"{period}:{period_value}")
                                                    # 統計假別
                                                    if period_value in leave_types:
                                                        leave_types[period_value] += 1
                                                    else:
                                                        leave_types[period_value] = 1
                                                    desktop_found = True
                                
                                # 方法2: 如果桌面版沒有資料，檢查手機版顯示 (d-table-cell d-lg-none)
                                if not desktop_found:
                                    mobile_cell = None
                                    for cell in cells:
                                        cell_classes = cell.get('class', [])
                                        if 'd-table-cell' in cell_classes and 'd-lg-none' in cell_classes:
                                            mobile_cell = cell
                                            break
                                    
                                    if mobile_cell:
                                        # 解析手機版的嵌套表格
                                        nested_table = mobile_cell.find('table')
                                        if nested_table:
                                            nested_rows = nested_table.find_all('tr')
                                            current_headers = []
                                            
                                            for nested_row in nested_rows:
                                                nested_cells = nested_row.find_all(['th', 'td'])
                                                
                                                # 如果這行都是 th，則為表頭
                                                if nested_cells and all(cell.name == 'th' for cell in nested_cells):
                                                    current_headers = [cell.get_text(strip=True) for cell in nested_cells]
                                                
                                                # 如果這行都是 td，則為資料行
                                                elif nested_cells and all(cell.name == 'td' for cell in nested_cells):
                                                    for j, cell in enumerate(nested_cells):
                                                        period_value = cell.get_text(strip=True)
                                                        if (period_value and period_value != '　' and 
                                                            j < len(current_headers)):
                                                            period_name = current_headers[j]
                                                            periods_info.append(f"{period_name}:{period_value}")
                                                            # 統計假別
                                                            if period_value in leave_types:
                                                                leave_types[period_value] += 1
                                                            else:
                                                                leave_types[period_value] = 1
                                
                                # 處理解析結果
                                if periods_info:
                                    leave_record['請假節次'] = ', '.join(periods_info)
                                    
                                    # 找出主要請假類型（出現次數最多的）
                                    if leave_types:
                                        main_leave_type = max(leave_types.items(), key=lambda x: x[1])
                                        leave_record['主要假別'] = main_leave_type[0]
                                        leave_record['請假節數'] = str(sum(leave_types.values()))
                                        
                                        # 添加詳細的假別統計
                                        leave_record['假別統計'] = dict(leave_types)
                                    else:
                                        leave_record['主要假別'] = '未知'
                                        leave_record['請假節數'] = '0'
                                else:
                                    leave_record['請假節次'] = '無請假記錄'
                                    leave_record['主要假別'] = '正常出席'
                                    leave_record['請假節數'] = '0'
                                
                                # 添加記錄到列表
                                leaves_data.append(leave_record)
                                print(f"     ✅ 解析請假記錄 {len(leaves_data)}: {leave_record['日期']} - {leave_record['假單編號']} - {leave_record.get('主要假別', '未知')} ({leave_record.get('請假節數', '0')}節)")
                    
                    else:
                        print("❌ 未找到表格主體 (tbody)")
                else:
                    print("❌ 在 table-responsive div 中未找到表格")
            
            # 如果沒有找到主要結構，嘗試備用解析方式
            if not leaves_data:
                print("❌ 未找到標準結構，嘗試備用解析方式...")
                tables = soup.find_all('table')
                print(f"   找到 {len(tables)} 個表格")
                
                for table_index, table in enumerate(tables):
                    print(f"   檢查表格 {table_index + 1}")
                    rows = table.find_all('tr')
                    
                    if len(rows) > 1:  # 至少要有表頭和一行資料
                        print(f"     表格有 {len(rows)} 行")
                        
                        # 簡單處理：將包含日期和假單編號的行視為請假記錄
                        for row_index, row in enumerate(rows):
                            cells = row.find_all(['td', 'th'])
                            if len(cells) >= 2:
                                row_data = [cell.get_text(strip=True) for cell in cells]
                                
                                # 檢查是否像請假記錄（包含日期格式）
                                if len(row_data) >= 2 and ('/' in row_data[0] or '年' in row_data[0]):
                                    leave_record = {
                                        '日期': row_data[0],
                                        '假單編號': row_data[1] if len(row_data) > 1 else '未知',
                                        '原始資料': ', '.join(row_data[2:]) if len(row_data) > 2 else ''
                                    }
                                    leaves_data.append(leave_record)
                                    print(f"       添加記錄 (表格{table_index+1}): {leave_record}")
            
            # 回傳結果
            if leaves_data:
                return {
                    'success': True,
                    'message': f'成功解析 {len(leaves_data)} 筆請假記錄',
                    'data': {
                        'leaves': leaves_data,
                        'total_count': len(leaves_data),
                        'last_updated': datetime.now().isoformat()
                    }
                }
            else:
                return {
                    'success': True,
                    'message': '頁面正常但沒有找到請假記錄',
                    'data': {
                        'leaves': [],
                        'total_count': 0,
                        'last_updated': datetime.now().isoformat()
                    }
                }
                
        except Exception as e:
            print(f"❌ 解析請假記錄時發生錯誤: {str(e)}")
            return {
                'success': False,
                'message': f'解析失敗: {str(e)}',
                'data': {}
            }

    def get_current_leaves(self, student_id: str) -> Dict[str, Any]:
        """獲取當前學期的請假記錄（預設為114學年度第1學期）"""
        try:
            # 獲取HTML內容
            html_content = self.get_leaves(student_id, "114", "1")
            
            if not html_content:
                return {
                    'success': False,
                    'message': '無法獲取請假記錄頁面',
                    'data': {}
                }
            
            # 解析HTML內容
            return self.parse_leaves_data(html_content)
            
        except Exception as e:
            print(f"❌ 獲取當前請假記錄時發生錯誤: {str(e)}")
            return {
                'success': False,
                'message': f'獲取失敗: {str(e)}',
                'data': {}
            }

    def get_semester_leaves(self, student_id: str, academic_year: str, semester: str) -> Dict[str, Any]:
        """獲取指定學期的請假記錄"""
        try:
            # 獲取HTML內容
            html_content = self.get_leaves(student_id, academic_year, semester)
            
            if not html_content:
                return {
                    'success': False,
                    'message': f'無法獲取 {academic_year} 學年度第 {semester} 學期的請假記錄',
                    'data': {}
                }
            
            # 解析HTML內容
            result = self.parse_leaves_data(html_content)
            
            # 添加學期資訊
            if result.get('success') and result.get('data'):
                result['data']['academic_year'] = academic_year
                result['data']['semester'] = semester
            
            return result
            
        except Exception as e:
            print(f"❌ 獲取學期請假記錄時發生錯誤: {str(e)}")
            return {
                'success': False,
                'message': f'獲取失敗: {str(e)}',
                'data': {}
            }
    
    def preload_cache_async(self, student_id: str, academic_year: str = "114", semester: str = "1"):
        """非同步預載快取"""
        def _preload():
            try:
                print(f"🔄 開始預載快取: {student_id} ({academic_year}-{semester})")
                # 檢查是否已有快取
                cache_key = self._get_cache_key(student_id, academic_year, semester)
                if redis_client.exists(cache_key):
                    print(f"✅ 快取已存在，跳過預載: {student_id}")
                    return
                
                # 靜默模式查詢（不輸出詳細日誌）
                original_print = print
                def silent_print(*args, **kwargs):
                    pass
                
                # 暫時替換print函式
                import builtins
                builtins.print = silent_print
                
                try:
                    result = self.get_leaves(student_id, academic_year, semester)
                    if result:
                        print = original_print
                        print(f"✅ 預載快取完成: {student_id}")
                    else:
                        print = original_print
                        print(f"⚠️ 預載快取失敗: {student_id}")
                finally:
                    builtins.print = original_print
                    
            except Exception as e:
                print(f"⚠️ 預載快取異常: {student_id} - {str(e)}")
        
        # 提交到線程池執行
        self.executor.submit(_preload)
        print(f"🚀 已提交預載任務: {student_id}")

# 建立全域請假服務實例
leaves_service = LeavesService()