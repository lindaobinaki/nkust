#!/usr/bin/env python3
"""
繳費查詢服務 - 簡化版本（移除 PDF base64 功能）
僅負責查詢和解析繳費資訊，使用直接 POST 工作流程
"""

import requests
import json
import re
import traceback
from datetime import datetime
from typing import Dict, Any, Optional, List
from bs4 import BeautifulSoup

from .session_manager import session_manager
from ..core.config import settings


class ReceiptsService:
    """繳費查詢服務 - 簡潔版本，專注於查詢和解析功能"""
    
    def __init__(self):
        self.base_url = "https://webap.nkust.edu.tw/nkust"
        self.pay_url = f"{self.base_url}/ay_pro/ay101_00.jsp"
        self.login_page_url = f"{self.base_url}/index_main.html?1111"
    
    def get_receipts_records(self, student_id: str, academic_year: str = None, semester: str = None) -> Optional[str]:
        """
        使用已儲存的session查詢繳費記錄
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            繳費記錄 HTML 內容，如果失敗則返回 None
        """
        # 使用 config 預設值
        if academic_year is None:
            academic_year = settings.current_academic_year
        if semester is None:
            semester = settings.current_semester
            
        try:
            print(f"💳 開始查詢繳費記錄 for {student_id} (學年度: {academic_year}, 學期: {semester})")
            
            # 從 session 管理器獲取 session 資料
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 找不到學生 {student_id} 的有效session")
                return None
            
            # 檢查 session 是否處於活躍狀態
            if not session_info.get('is_active', True):
                print(f"❌ 學生 {student_id} 的session已失效")
                return None
            
            # 獲取 cookies
            session_data = session_info.get('session_data', {})
            if 'main_portal' not in session_data:
                print(f"❌ 學生 {student_id} 的session數據不完整")
                return None
            
            main_portal_data = json.loads(session_data['main_portal'])
            cookies = main_portal_data.get('cookies', {})
            
            if not cookies:
                print(f"❌ 學生 {student_id} 的session cookies不可用")
                return None
            
            # 創建 requests session
            session = requests.Session()
            for cookie_name, cookie_value in cookies.items():
                session.cookies.set(
                    cookie_name, 
                    cookie_value, 
                    domain='webap.nkust.edu.tw',
                    path='/nkust'
                )
            
            # 設置請求 headers
            headers = {
                "Host": "webap.nkust.edu.tw",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.93 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
                "Accept-Encoding": "gzip, deflate, br",
                "Referer": self.login_page_url,
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": "https://webap.nkust.edu.tw",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1"
            }
            
            # 設置查詢參數
            data = {
                "syear": academic_year,
                "sms": semester
            }
            
            print(f"🔍 發送繳費查詢請求到: {self.pay_url}")
            
            # 發送 POST 請求
            response = session.post(
                self.pay_url,
                data=data,
                headers=headers,
                verify=False,
                timeout=10
            )
            
            if response.status_code == 200:
                content = response.text
                print(f"✅ 成功獲取繳費記錄，頁面大小: {len(content)} 字符")
                return content
            else:
                print(f"❌ 查詢繳費記錄失敗，狀態碼: {response.status_code}")
                return None
                
        except requests.exceptions.Timeout:
            print(f"❌ 查詢繳費記錄超時")
            return None
        except requests.exceptions.RequestException as e:
            print(f"❌ 網路請求錯誤: {str(e)}")
            return None
        except Exception as e:
            print(f"❌ 查詢繳費記錄時發生錯誤: {str(e)}")
            traceback.print_exc()
            return None
    
    def parse_receipts_records(self, html_content: str) -> List[Dict[str, Any]]:
        """
        解析繳費記錄 HTML 內容
        
        Args:
            html_content: 從查詢API獲取的HTML內容
            
        Returns:
            繳費記錄列表
        """
        try:
            print(f"📊 開始解析繳費記錄...")
            
            soup = BeautifulSoup(html_content, 'html.parser')
            receipts_records = []
            
            # 新版解析：尋找帶有 go_selclick 的 radio 輸入項目
            radio_inputs = soup.find_all('input', {'type': 'radio', 'name': 'chk_item'})
            
            for radio in radio_inputs:
                try:
                    # 獲取 onclick 事件中的 go_selclick 參數
                    onclick = radio.get('onclick', '')
                    go_selclick_params = self._parse_go_selclick_from_onclick(onclick)
                    
                    if not go_selclick_params:
                        continue
                    
                    # 尋找對應的 label 來獲取繳費項目名稱
                    radio_id = radio.get('id', '')
                    fee_name = ""
                    
                    if radio_id:
                        # 尋找 for="radio_id" 的 label
                        label = soup.find('label', {'for': radio_id})
                        if label:
                            fee_name = label.get_text(strip=True)
                    
                    # 如果沒找到 label，嘗試找下一個兄弟元素
                    if not fee_name:
                        next_element = radio.find_next_sibling()
                        if next_element and next_element.name == 'label':
                            fee_name = next_element.get_text(strip=True)
                    
                    # 如果還是沒找到，尋找同一個 td 中的文字
                    if not fee_name:
                        parent_td = radio.find_parent('td')
                        if parent_td:
                            fee_name = parent_td.get_text(strip=True)
                            # 移除 radio 按鈕文字
                            fee_name = re.sub(r'^[^a-zA-Z0-9\u4e00-\u9fff]*', '', fee_name)
                    
                    if fee_name and go_selclick_params:
                        # 從費用名稱中提取學年度和學期資訊
                        academic_year = ""
                        semester = ""
                        
                        # 解析費用名稱，提取學年度和學期
                        year_semester_match = re.search(r'(\d+)學年\s*第?(\d+)學期', fee_name)
                        if year_semester_match:
                            academic_year = year_semester_match.group(1)
                            semester = year_semester_match.group(2)
                        
                        # 收據記錄格式（已完成繳費的項目）
                        record = {
                            "fee_name": fee_name,
                            "academic_year": academic_year,
                            "semester": semester,
                            "status": "已完成繳費",  # 收據都是已完成繳費的項目
                            "paid_amount": 0,  # 預設值，實際金額需要進入詳細頁面才能取得
                            "can_download": True,  # 有 go_selclick 參數就可以下載
                            "receipt_no": f"{academic_year}{semester}_{go_selclick_params.get('ls_clsid', '')}", # 生成收據編號
                            "payment_date": "",  # 需要進入詳細頁面才能取得
                            "download_url": "",  # 會由 PDF API 生成
                            "pdf_url_template": "",
                            "pdf_filename_template": "",
                            "additional_info": "",
                            "fee_code": go_selclick_params.get('ls_clsid', ''),
                            "param_year": academic_year,
                            "param_semester": semester,
                            "param_type": go_selclick_params.get('ls_untid', ''),
                            "go_selclick_params": go_selclick_params,
                            # 保留原有欄位作為相容性
                            "full_description": fee_name,
                            "contact_info": ""
                        }
                        
                        receipts_records.append(record)
                        print(f"✅ 找到繳費記錄: {fee_name}")
                        
                except Exception as e:
                    print(f"⚠️ 解析單筆記錄時發生錯誤: {str(e)}")
                    continue
            
            # 舊版解析（作為備用）：尋找繳費記錄表格
            if not receipts_records:
                print("📊 使用舊版表格解析方法...")
                tables = soup.find_all('table1')
                
                for table in tables:
                    rows = table.find_all('tr')
                    
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        
                        if len(cells) >= 4:  # 至少要有4個欄位
                            # 檢查是否為繳費記錄行
                            cell_texts = [cell.get_text(strip=True) for cell in cells]
                            
                            # 尋找包含金額的行（通常包含數字和逗號）
                            if any(re.search(r'\d+,?\d*', text) for text in cell_texts):
                                
                                # 查找可能的 go_selclick 參數
                                go_selclick_params = self._extract_go_selclick_params(row)
                                
                                record = {
                                    "fee_name": cell_texts[0] if len(cell_texts) > 0 else "",
                                    "amount": cell_texts[1] if len(cell_texts) > 1 else "",
                                    "status": cell_texts[2] if len(cell_texts) > 2 else "",
                                    "due_date": cell_texts[3] if len(cell_texts) > 3 else "",
                                    "cells": cell_texts,
                                    "go_selclick_params": go_selclick_params
                                }
                                
                                # 只添加非空的記錄
                                if record["fee_name"] and record["amount"]:
                                    receipts_records.append(record)
            
            print(f"✅ 解析完成，找到 {len(receipts_records)} 筆繳費記錄")
            return receipts_records
            
        except Exception as e:
            print(f"❌ 解析繳費記錄時發生錯誤: {str(e)}")
            traceback.print_exc()
            return []
    
    def _parse_go_selclick_from_onclick(self, onclick_str: str) -> Dict[str, str]:
        """
        從 onclick 字串中解析 go_selclick 參數
        
        Args:
            onclick_str: onclick 事件字串，例如: "go_selclick(113,1,3,'UT011411','14','UT01')"
            
        Returns:
            包含解析後參數的字典
        """
        params = {}
        
        try:
            # 解析 go_selclick 函數調用
            match = re.search(r'go_selclick\((.*?)\)', onclick_str)
            if match:
                args_str = match.group(1)
                
                # 解析參數（處理引號）
                # 使用正則表達式來正確解析包含引號的參數
                args = []
                current_arg = ""
                in_quotes = False
                quote_char = None
                
                i = 0
                while i < len(args_str):
                    char = args_str[i]
                    
                    if char in ["'", '"'] and not in_quotes:
                        in_quotes = True
                        quote_char = char
                    elif char == quote_char and in_quotes:
                        in_quotes = False
                        quote_char = None
                    elif char == ',' and not in_quotes:
                        args.append(current_arg.strip())
                        current_arg = ""
                        i += 1
                        continue
                    else:
                        current_arg += char
                    
                    i += 1
                
                # 添加最後一個參數
                if current_arg.strip():
                    args.append(current_arg.strip())
                
                # 清理參數（移除引號）
                cleaned_args = []
                for arg in args:
                    cleaned_arg = arg.strip().strip('\'"')
                    cleaned_args.append(cleaned_arg)
                
                # 根據正確的 go_selclick 參數順序對應到參數名稱
                # go_selclick({ls_syear},{ls_ssms},{ls_serlno},{ls_clsid},{ls_dgrid},{ls_untid})
                param_names = ['ls_syear', 'ls_ssms', 'ls_serlno', 'ls_clsid', 'ls_dgrid', 'ls_untid']
                
                for i, param_name in enumerate(param_names):
                    if i < len(cleaned_args):
                        params[param_name] = cleaned_args[i]
                
                print(f"🔧 解析 go_selclick 參數: {params}")
                
        except Exception as e:
            print(f"⚠️ 解析 go_selclick 參數時發生錯誤: {str(e)}")
        
        return params

    def _extract_go_selclick_params(self, row) -> Dict[str, str]:
        """
        從表格行中提取 go_selclick 需要的參數
        
        Args:
            row: BeautifulSoup 表格行對象
            
        Returns:
            包含 go_selclick 參數的字典
        """
        params = {}
        
        try:
            # 尋找所有 input 標籤
            inputs = row.find_all('input')
            
            for inp in inputs:
                name = inp.get('name', '')
                value = inp.get('value', '')
                
                if name and value:
                    params[name] = value
            
            # 尋找 onclick 事件中的 go_selclick 調用
            for element in row.find_all(attrs={'onclick': True}):
                onclick = element.get('onclick', '')
                
                # 解析 go_selclick 函數調用
                match = re.search(r'go_selclick\((.*?)\)', onclick)
                if match:
                    args_str = match.group(1)
                    
                    # 解析參數（去除引號）
                    args = [arg.strip().strip('\'"') for arg in args_str.split(',')]
                    
                    # 根據正確的 go_selclick 參數順序對應到參數名稱
                    # go_selclick({ls_syear},{ls_ssms},{ls_serlno},{ls_clsid},{ls_dgrid},{ls_untid})
                    param_names = ['ls_syear', 'ls_ssms', 'ls_serlno', 'ls_clsid', 'ls_dgrid', 'ls_untid']
                    
                    for i, param_name in enumerate(param_names):
                        if i < len(args):
                            params[param_name] = args[i]
            
        except Exception as e:
            print(f"⚠️ 提取 go_selclick 參數時發生錯誤: {str(e)}")
        
        return params
    
    def get_receipt_pdf_url(self, student_id: str, receipts_item: Dict[str, str]) -> Dict[str, Any]:
        """
        獲取繳費單的 PDF URL
        
        Args:
            student_id: 學生ID
            receipts_item: 繳費項目資訊，包含 go_selclick 參數
            
        Returns:
            包含是否成功、訊息和 PDF URL 的字典
        """
        try:
            print(f"📄 獲取繳費單 PDF URL: {receipts_item.get('fee_name', '未知項目')}")
            
            # 準備 go_selclick 參數
            go_selclick_params = receipts_item.get('go_selclick_params', {})
            
            if not go_selclick_params:
                return {
                    "success": False,
                    "message": "缺少必要的繳費參數"
                }
                
            print(f"📋 使用 go_selclick 參數: {go_selclick_params}")
            
            # 執行兩步驟流程
            result = self._execute_two_step_pdf_process(student_id, go_selclick_params)
            
            if not result["success"]:
                return result
                
            pdf_download_url = result["pdf_url"]
            fee_name = receipts_item.get('fee_name', '繳費單')
            
            return {
                "success": True,
                "message": "成功獲取繳費單 PDF URL",
                "pdf_url": pdf_download_url,
                "pdf_filename": result.get("pdf_filename"),
                "fee_name": fee_name
            }
            
        except Exception as e:
            print(f"❌ 獲取繳費單 PDF URL 時發生錯誤: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "message": f"獲取繳費單 PDF URL 失敗: {str(e)}"
            }

    def _execute_two_step_pdf_process(self, student_id: str, go_selclick_params: Dict[str, str]) -> Dict[str, Any]:
        """
        執行兩步驟 PDF 生成流程，返回 PDF 下載 URL
        
        Args:
            student_id: 學生ID
            go_selclick_params: go_selclick 參數字典
            
        Returns:
            包含 PDF URL 的結果字典
        """
        try:
            # 從 session_manager 獲取 session
            session_info = session_manager.get_session(student_id)
            if not session_info:
                print(f"❌ 找不到學生 {student_id} 的 session 資料")
                return {
                    "success": False,
                    "message": "請先重新登入以取得有效session"
                }
            
            print(f"✅ 找到學生 {student_id} 的 session 資料")
            print(f"🔍 Session 狀態: {session_info.get('is_active', 'unknown')}")
            
            # 獲取 session
            session_data = session_info.get('session_data', {})
            if 'main_portal' not in session_data:
                print(f"❌ Session 數據不包含 main_portal")
                return {
                    "success": False,
                    "message": "Session數據不完整"
                }
            
            # 解析 session 資料
            main_portal_data = json.loads(session_data['main_portal'])
            cookies = main_portal_data.get('cookies', {})
            headers = main_portal_data.get('headers', {})
            
            if not cookies:
                print(f"❌ Session 中沒有可用的 cookies")
                return {
                    "success": False,
                    "message": "Session cookies 不可用，請重新登入"
                }
            
            print(f"✅ 成功取得 {len(cookies)} 個 cookies")
            print(f"✅ 從 session_manager 取得 {len(headers)} 個 headers")
            
            # 創建 requests session
            session = requests.Session()
            for cookie_name, cookie_value in cookies.items():
                session.cookies.set(
                    cookie_name,
                    cookie_value,
                    domain='webap.nkust.edu.tw',
                    path='/nkust'
                )
            
            # 使用 session_manager 中保存的 headers
            # 只需要更新 Referer 為當前頁面
            if headers:
                headers = headers.copy()  # 複製一份避免修改原始資料
                headers["Referer"] = f"{self.base_url}/ay_pro/ay101_00.jsp"
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                print(f"✅ 使用 session_manager 中的 headers")
            else:
                print("⚠️ session_manager 中沒有 headers，使用預設值")
                headers = {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Referer": f"{self.base_url}/ay_pro/ay101_00.jsp"
                }
            
            # 第一步：POST 到 ay101_pdf.jsp 來觸發 PDF 生成
            # 根據頁面會自動提交表單到 PDF 路徑
            pdf_url = f"{self.base_url}/ay_pro/ay101_pdf.jsp"
            
            # 準備 POST 數據 - 根據正確的參數對應
            # chk_item 應該為空，其他參數直接使用 go_selclick_params 中的值
            post_data = {
                'chk_item': '',  # 必須為空
                'ls_untid': go_selclick_params.get('ls_untid', ''),
                'ls_dgrid': go_selclick_params.get('ls_dgrid', ''),
                'ls_clsid': go_selclick_params.get('ls_clsid', ''),
                'ls_syear': go_selclick_params.get('ls_syear', ''),
                'ls_ssms': go_selclick_params.get('ls_ssms', ''),
                'ls_serlno': go_selclick_params.get('ls_serlno', '')  # 使用實際的 serlno 值
            }
            
            print(f"第一步：POST 到 {pdf_url}")
            print(f"POST 數據: {post_data}")
            print(f"🔑 使用的 cookies: {list(cookies.keys())}")
            
            # 執行第一步請求 - 返回 POST 請求
            pdf_response = session.post(
                pdf_url, 
                data=post_data,
                headers=headers,
                verify=False,
                timeout=20,
                allow_redirects=True
            )
            
            print(f"第一步回應狀態: {pdf_response.status_code}")
            print(f"🔍 第一步回應內容長度: {len(pdf_response.text)} 字符")
            print(f"🔍 第一步回應前500字符: {pdf_response.text[:500]}")
            
            if pdf_response.status_code != 200:
                return {
                    "success": False,
                    "message": f"第一步失敗: HTTP {pdf_response.status_code}"
                }
            
            # 解析回應中的 PDF 路徑
            # 從 HTML 中提取: action='./reprint/1132UT011411_C113156108_0_sreprint.pdf'
            response_html = pdf_response.text
            pdf_path = None
            
            # 首先檢查是否是 session 過期
            if "Please Logon" in response_html or "Please Login" in response_html:
                print(f"❌ Session 已過期，需要重新登入")
                return {
                    "success": False,
                    "message": "Session 已過期，請重新登入後再試"
                }
            
            # 方法1: 尋找 action 屬性中的 PDF 路徑
            import re
            action_match = re.search(r"action='([^']*\.pdf)'", response_html)
            if action_match:
                pdf_path = action_match.group(1)
                print(f"🎯 從 action 屬性找到 PDF 路徑: {pdf_path}")
            
            # 方法2: 如果方法1失敗，直接搜尋 .pdf 檔案路徑
            if not pdf_path:
                pdf_match = re.search(r'([^"\'<>]*\.pdf)', response_html)
                if pdf_match:
                    pdf_path = pdf_match.group(1)
                    print(f"🎯 從內容中找到 PDF 路徑: {pdf_path}")
            
            if not pdf_path:
                print(f"❌ 無法從回應中找到 PDF 路徑")
                print(f"回應內容: {response_html}")
                
                # 檢查是否包含錯誤訊息
                if "alert(" in response_html:
                    error_match = re.search(r"alert\('([^']+)'\)", response_html)
                    if error_match:
                        error_msg = error_match.group(1)
                        return {
                            "success": False,
                            "message": f"伺服器錯誤: {error_msg}"
                        }
                
                return {
                    "success": False,
                    "message": "無法從回應中找到 PDF 路徑，可能是 session 問題或參數錯誤"
                }
            
            # 清理 PDF 路徑 (移除 ./ 前綴)
            if pdf_path.startswith('./'):
                pdf_path = pdf_path[2:]
            
            # 構建完整的 PDF URL
            if pdf_path.startswith('reprint/'):
                pdf_download_url = f"{self.base_url}/ay_pro/{pdf_path}"
            else:
                pdf_download_url = f"{self.base_url}/ay_pro/reprint/{pdf_path}"
            
            print(f"🎯 解析到的 PDF URL: {pdf_download_url}")
            
            # 提取檔名
            pdf_filename = pdf_path.split('/')[-1] if '/' in pdf_path else pdf_path
            print(f"📄 PDF 檔名: {pdf_filename}")

            print("等待伺服器處理...")
            import time
            time.sleep(2.0)  # 稍微等待確保 PDF 完全生成
            
            # 可選：嘗試驗證 PDF 是否存在（HEAD 請求）
            try:
                head_response = session.head(pdf_download_url, timeout=5)
                print(f"🔍 PDF 檔案檢查: HTTP {head_response.status_code}")
                if head_response.status_code != 200:
                    print(f"⚠️ PDF 檔案可能不存在或無法訪問")
                    # 但不返回失敗，因為有時候 HEAD 請求可能被拒絕
            except Exception as e:
                print(f"⚠️ 無法驗證 PDF 檔案存在性: {e}")
            
            return {
                "success": True,
                "message": "PDF 生成成功",
                "pdf_url": pdf_download_url,
                "pdf_filename": pdf_filename
            }
            
        except Exception as e:
            print(f"❌ PDF 生成流程失敗: {str(e)}")
            return {
                "success": False,
                "message": f"PDF 生成失敗: {str(e)}"
            }

    def get_receipt_summary(self, student_id: str, academic_year: str = None, semester: str = None) -> Dict[str, Any]:
        """
        獲取繳費記錄摘要，包含解析後的繳費資訊
        
        Args:
            student_id: 學生ID
            academic_year: 學年度 (預設使用 config 設定)
            semester: 學期 (預設使用 config 設定)
            
        Returns:
            包含解析後繳費資訊的結果
        """
        try:
            print(f"📊 獲取繳費摘要 for {student_id}")
            
            # 獲取原始 HTML 內容
            html_content = self.get_receipts_records(student_id, academic_year, semester)
            
            if not html_content:
                return {
                    "success": False,
                    "message": "無法獲取繳費記錄 HTML 內容"
                }
            
            # 解析繳費記錄
            receipts_items = self.parse_receipts_records(html_content)
            
            if not receipts_items:
                return {
                    "success": False,
                    "message": "未找到任何繳費記錄"
                }
            
            # 計算統計資訊
            total_items = len(receipts_items)
            unpaid_items = []
            overdue_items = []
            
            for item in receipts_items:
                # 這裡可以添加更詳細的狀態判斷邏輯
                # 目前簡化處理
                if item.get("status") and "未繳" in item.get("status", ""):
                    unpaid_items.append(item)
                
                # 可以根據 due_date 判斷是否逾期
                # 目前簡化處理
                if item.get("status") and "逾期" in item.get("status", ""):
                    overdue_items.append(item)
            
            # 生成摘要
            parsed_info = {
                "receipt_items": receipts_items,  # 修正欄位名稱
                "total_count": total_items,
                "unpaid_count": len(unpaid_items),
                "overdue_count": len(overdue_items),
                "receipts_status": "已完成繳費" if len(unpaid_items) == 0 else f"有 {len(unpaid_items)} 項未繳費用"
            }
            
            # 嘗試從第一筆記錄中獲取學期資訊
            if receipts_items:
                first_item = receipts_items[0]
                parsed_info["academic_year"] = first_item.get("academic_year", "")
                parsed_info["semester"] = first_item.get("semester", "")
            
            print(f"✅ 收據摘要生成完成：共 {total_items} 筆收據記錄")
            
            return {
                "success": True,
                "message": "成功獲取收據摘要",
                "parsed_info": parsed_info,
                "html_content": html_content,
                "query_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
        except Exception as e:
            print(f"❌ 獲取繳費摘要時發生錯誤: {str(e)}")
            traceback.print_exc()
            return {
                "success": False,
                "message": f"系統錯誤: {str(e)}"
            }

# 創建服務實例
receipts_service = ReceiptsService()