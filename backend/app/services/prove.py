# -*- coding: utf-8 -*-
"""
證明文件查詢服務
使用已儲存的session造訪相關頁面擷取證明文件資料
（登入和儲存session由 nkust_portal 服務負責）
"""
import requests
import urllib3
import time
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from app.services.session_manager import session_manager
from app.core.config import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class ProveService:
    """證明文件查詢服務 - 僅負責使用已儲存的session查詢證明文件"""
    def __init__(self):
        self.base_url = "https://webap.nkust.edu.tw/nkust"
        self.prove_url = f"{self.base_url}/ag_pro/ag225.jsp"  # 證明文件申請頁面
        self.login_page_url = f"{self.base_url}/index_main.html?1111"
    
    def get_prove_data(self, student_id: str, academic_year: str = None, semester: str = None) -> Optional[str]:
        """
        使用已儲存的session查詢證明文件
        （前提：用戶已經通過 nkust_portal 服務登入並儲存了session）
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            證明文件 HTML 內容，如果失敗則返回 None
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        try:
            print(f"📋 開始查詢證明文件 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 從 session 管理器獲取 session 資料
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 未找到學生 {student_id} 的 session 資料")
                print("   請確保用戶已通過 nkust_portal 服務登入")
                return None
            
            # 檢查 session 是否活躍
            if not session_info.get('is_active', True):
                print(f"❌ 學生 {student_id} 的 session 已被標記為無效")
                return None
            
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
                return None
            
            if not cookies:
                print(f"❌ main_portal 中未找到 cookies for {student_id}")
                return None
            
            print(f"🔍 使用已儲存的 webap.nkust.edu.tw session 查詢證明文件")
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
                "Sec-Fetch-Dest": "frame",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Ch-Ua": '"Chromium";v="90", "Google Chrome";v="90", ";Not A Brand";v="99"',
                "Sec-Ch-Ua-Mobile": "?0",
                "Upgrade-Insecure-Requests": "1",
                "Connection": "keep-alive"
            }
            
            # 發送 GET 請求到證明文件頁面
            print(f"   正在發送 GET 請求到: {self.prove_url}")
            prove_response = session.get(
                self.prove_url,
                headers=headers, 
                verify=False,
                timeout=30
            )
            prove_response.raise_for_status()
            
            print(f"   響應狀態碼: {prove_response.status_code}")
            print(f"   響應內容長度: {len(prove_response.text)} 字符")
            
            if prove_response.status_code == 200:
                html_content = prove_response.text
                print(f"✅ 成功獲取證明文件內容，頁面大小: {len(html_content)} 字符")
                return html_content
            else:
                print(f"❌ HTTP 錯誤: {prove_response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"❌ 網路請求錯誤 for student {student_id}: {str(e)}")
            return None
        except Exception as e:
            print(f"❌ 查詢證明文件時發生錯誤 for student {student_id}: {str(e)}")
            return None
    
    def parse_prove_info(self, html_content: str) -> Dict[str, Any]:
        """
        解析證明文件 HTML 內容，提取申請記錄和狀態資訊
        
        Args:
            html_content: 證明文件 HTML 內容
            
        Returns:
            解析出的證明文件資訊字典
        """
        import re
        from bs4 import BeautifulSoup
        
        info = {
            "student_name": None,
            "student_id": None,
            "applications_count": 0,
            "applications": [],
            "table_found": False,
            "table_html": None,
            "available_types": [],
            "pdf_url": None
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
            
            # 提取 PDF 檔案 URL
            pdf_object = soup.find('object', {'id': 'pdf1'})
            if pdf_object and pdf_object.get('data'):
                pdf_path = pdf_object.get('data')
                # 正規化路徑 - 將反斜線轉換為正斜線
                pdf_path = pdf_path.replace('\\', '/')
                # 組合完整的 PDF URL
                info["pdf_url"] = f"https://webap.nkust.edu.tw/nkust/ag_pro/{pdf_path}"
                print(f"✅ 找到 PDF 檔案: {info['pdf_url']}")
            else:
                # 也檢查 embed 標籤
                pdf_embed = soup.find('embed', src=True)
                if pdf_embed:
                    pdf_path = pdf_embed.get('src')
                    # 正規化路徑 - 將反斜線轉換為正斜線
                    pdf_path = pdf_path.replace('\\', '/')
                    info["pdf_url"] = f"https://webap.nkust.edu.tw/nkust/ag_pro/{pdf_path}"
                    print(f"✅ 找到 PDF 檔案 (embed): {info['pdf_url']}")
                else:
                    print("⚠️ 未找到 PDF 檔案")
            
            # 找到所有table標籤
            tables = soup.find_all('table')
            print(f"🔍 找到 {len(tables)} 個表格")
            
            # 尋找包含證明文件申請記錄的表格
            for i, table in enumerate(tables):
                table_text = table.get_text()
                if any(keyword in table_text for keyword in ["申請日期", "證明類型", "申請狀態", "處理狀態"]):
                    print(f"✅ 在第 {i+1} 個表格中找到證明文件申請記錄")
                    info["table_found"] = True
                    info["table_html"] = str(table)
                    
                    # 解析申請記錄
                    applications_data = self._parse_applications_table(table)
                    info.update(applications_data)
                    break
            
            # 統計申請數量
            info["applications_count"] = len(info["applications"])
            
        except Exception as e:
            print(f"⚠️ 解析證明文件資訊時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return info
    
    def _parse_applications_table(self, table_element) -> Dict[str, Any]:
        """
        解析證明文件申請記錄表格
        
        Args:
            table_element: BeautifulSoup table 元素
            
        Returns:
            解析出的申請記錄資訊
        """
        applications = []
        available_types = []
        
        try:
            rows = table_element.find_all('tr')
            print(f"🔍 證明文件表格有 {len(rows)} 行")
            
            if len(rows) < 2:
                print("⚠️ 證明文件表格行數不足")
                return {"applications": applications, "available_types": available_types}
            
            # 解析表頭
            header_row = rows[0]
            header_cells = header_row.find_all(['th', 'td'])
            headers = [cell.get_text(strip=True) for cell in header_cells]
            print(f"   表頭: {headers}")
            
            # 解析每一行申請記錄
            for row_idx, row in enumerate(rows[1:], 1):
                cells = row.find_all(['td', 'th'])
                
                if len(cells) < 3:  # 至少需要日期、類型、狀態三欄
                    continue
                
                application_info = {}
                
                # 根據常見的欄位順序解析
                for cell_idx, cell in enumerate(cells):
                    cell_text = cell.get_text(strip=True)
                    
                    if cell_idx < len(headers):
                        header = headers[cell_idx]
                        
                        # 根據表頭名稱分配資料
                        if "日期" in header or "申請日" in header:
                            application_info["application_date"] = cell_text
                        elif "類型" in header or "項目" in header:
                            application_info["prove_type"] = cell_text
                            if cell_text and cell_text not in available_types:
                                available_types.append(cell_text)
                        elif "狀態" in header or "處理" in header:
                            application_info["status"] = cell_text
                        elif "編號" in header or "序號" in header:
                            application_info["application_id"] = cell_text
                        else:
                            # 其他欄位
                            application_info[f"field_{cell_idx}"] = cell_text
                    else:
                        application_info[f"extra_{cell_idx}"] = cell_text
                
                if application_info:
                    applications.append(application_info)
                    print(f"   📋 申請記錄: {application_info.get('prove_type', 'N/A')} - {application_info.get('status', 'N/A')}")
            
            print(f"✅ 解析出 {len(applications)} 筆申請記錄，{len(available_types)} 種證明類型")
            
        except Exception as e:
            print(f"⚠️ 解析證明文件申請表格時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return {
            "applications": applications,
            "available_types": available_types
        }
    
    def get_prove_summary(self, student_id: str, academic_year: str = None, semester: str = None) -> Dict[str, Any]:
        """
        獲取證明文件摘要資訊
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            證明文件摘要資訊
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
            "query_time": datetime.now().isoformat()
        }
        
        # 查詢證明文件
        html_content = self.get_prove_data(student_id, academic_year, semester)
        
        if html_content:
            result["success"] = True
            result["raw_html"] = html_content
            
            # 解析證明文件資訊
            result["parsed_info"] = self.parse_prove_info(html_content)
            
            print(f"📊 證明文件摘要:")
            if result["parsed_info"]["student_name"]:
                print(f"   學生姓名: {result['parsed_info']['student_name']}")
            print(f"   申請記錄: {result['parsed_info']['applications_count']} 筆")
            print(f"   可用類型: {len(result['parsed_info']['available_types'])} 種")
            print(f"   有申請表格: {'是' if result['parsed_info']['table_found'] else '否'}")
        
        return result
    
    def get_current_proves(self, student_id: str) -> Optional[Dict[str, Any]]:
        """
        獲取學生當前的證明文件申請記錄
        
        Args:
            student_id: 學生ID
            
        Returns:
            證明文件資訊字典
        """
        try:
            # 使用當前學年度和學期
            current_academic_year = settings.current_academic_year
            current_semester = settings.current_semester
            
            print(f"📋 獲取學生 {student_id} 的證明文件申請記錄...")
            
            # 使用 get_prove_summary 獲取完整資訊
            summary = self.get_prove_summary(student_id, current_academic_year, current_semester)
            
            if not summary["success"]:
                return None
            
            parsed_info = summary["parsed_info"]
            
            # 轉換為 API 期望的格式
            result = {
                "student_id": student_id,
                "semester_info": {
                    "academic_year": current_academic_year,
                    "semester": current_semester,
                    "student_name": parsed_info.get("student_name")
                },
                "applications": parsed_info.get("applications", []),
                "applications_count": parsed_info.get("applications_count", 0),
                "available_types": parsed_info.get("available_types", []),
                "table_found": parsed_info.get("table_found", False),
                "pdf_url": parsed_info.get("pdf_url"),
                "extraction_time": summary["query_time"],
                "raw_html_length": len(summary["raw_html"]) if summary["raw_html"] else 0
            }
            
            print(f"✅ 成功獲取證明文件申請記錄")
            return result
            
        except Exception as e:
            print(f"❌ 獲取證明文件申請記錄時發生錯誤: {str(e)}")
            return None
    
    def get_semester_proves(self, student_id: str, academic_year: str = None, semester: str = None) -> Optional[Dict[str, Any]]:
        """
        獲取學生指定學期的證明文件申請記錄
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            證明文件資訊字典
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        try:
            print(f"📋 獲取學生 {student_id} 的 {academic_year} 學年第 {semester} 學期證明文件申請記錄...")
            
            # 使用 get_prove_summary 獲取完整資訊
            summary = self.get_prove_summary(student_id, academic_year, semester)
            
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
                "applications": parsed_info.get("applications", []),
                "applications_count": parsed_info.get("applications_count", 0),
                "available_types": parsed_info.get("available_types", []),
                "pdf_url": parsed_info.get("pdf_url"),
                "extraction_time": summary.get("extraction_time"),
                "last_updated": summary.get("extraction_time")
            }
            
            print(f"✅ 成功獲取 {academic_year} 學年第 {semester} 學期證明文件申請記錄")
            print(f"   申請記錄: {len(result['applications'])} 筆")
            
            return result
            
        except Exception as e:
            print(f"❌ 獲取學期證明文件申請記錄時發生錯誤: {str(e)}")
            return None


# 創建全域實例
prove_service = ProveService()
