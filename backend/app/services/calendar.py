# -*- coding: utf-8 -*-
"""
行事曆服務
提供行事曆事件解析功能
"""
from typing import List, Dict
import os
import re
from datetime import datetime, timedelta

class CalendarService:
    """
    行事曆服務 - 專門處理行事曆事件解析
    """
    def __init__(self):
        # 取得專案根目錄路徑
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.calendar_data_dir = os.path.join(self.base_dir, "data", "calendar")
        
        # 事件類別映射表
        self.category_mapping = {
            '秘': '秘書室',
            '人': '人事室', 
            '課': '教務處課務組',
            '註': '教務處註冊組',
            '輔': '教務處學習輔導組',
            '學': '學務處',
            '總': '總務處',
            '體': '體育室',
            '基': '基礎教育中心',
            '外': '外語教育中心'
        }

    def get_calendar_events(self, academic_year: str, semester: str, category: str = None) -> List[Dict]:
        """
        從文字檔讀取行事曆事件資料
        
        Args:
            academic_year: 學年度 (例如: "113")
            semester: 學期 (例如: "1" 或 "2")
            category: 類別篩選 (可選，例如: "秘", "人", "課" 等)
            
        Returns:
            行事曆事件列表
        """
        filename = f"{academic_year}-{semester}.txt"
        filepath = os.path.join(self.calendar_data_dir, filename)
        
        if not os.path.exists(filepath):
            return []
        
        events = []
        
        try:
            # 強制使用 UTF-8 編碼讀取檔案
            with open(filepath, 'r', encoding='utf-8', errors='strict') as file:
                content_text = file.read()
                
            # 確保內容是正確的 UTF-8 編碼
            if isinstance(content_text, str):
                # 重新編碼以確保正確的 UTF-8
                content_text = content_text.encode('utf-8').decode('utf-8')
                
            for line_num, line in enumerate(content_text.splitlines(), 1):
                line = line.strip()
                if not line:
                    continue
                
                # 確保每一行都是正確的 UTF-8 編碼
                line = line.encode('utf-8').decode('utf-8')
                
                # 解析格式: 代號(日期範圍)內容
                # 支援多種日期格式：
                # 1. 代號(月/日-月/日)內容 - 標準範圍
                # 2. 代號(月/日)內容 - 單日
                # 3. 代號(月/日 前)內容 - 從學期開始到該日期
                # 4. 代號(月/日 起)內容 - 從該日期開始
                # 5. 代號(月/日 以前)內容 - 到該日期結束
                # 6. 代號(月/日~月/日)內容 - 期間範圍
                match = re.match(r'([^(]+)\(([^)]+)\)(.+)', line)
                if match:
                    code, date_part, content = match.groups()
                    code = code.strip()
                    content = content.strip()
                    
                    # 確保 code 和 content 也是正確的 UTF-8 編碼
                    code = code.encode('utf-8').decode('utf-8')
                    content = content.encode('utf-8').decode('utf-8')
                    
                    # 解析日期部分
                    try:
                        start_dt = None
                        end_dt = None
                        
                        # 處理不同的日期格式
                        if ' 前' in date_part:
                                # 格式: "月/日 前" - 從學期開始到該日期
                                date_str = date_part.replace(' 前', '').strip()
                                if '/' in date_str:
                                    month, day = map(int, date_str.split('/'))
                                    # 決定年份
                                    if semester == "1":
                                        if month >= 9:
                                            year = int(academic_year) + 1911
                                        else:
                                            year = int(academic_year) + 1911 + 1
                                    else:
                                        if month >= 2 and month <= 8:
                                            year = int(academic_year) + 1911 + 1
                                        else:
                                            year = int(academic_year) + 1911
                                    
                                    end_dt = datetime(year, month, day)
                                    # 設定為學期開始日期
                                    if semester == "1":
                                        start_dt = datetime(int(academic_year) + 1911, 9, 1)  # 第一學期開始
                                    else:
                                        start_dt = datetime(int(academic_year) + 1911 + 1, 2, 1)  # 第二學期開始
                                        
                        elif ' 起' in date_part:
                                # 格式: "月/日 起" - 從該日期開始到學期結束
                                date_str = date_part.replace(' 起', '').strip()
                                if '/' in date_str:
                                    month, day = map(int, date_str.split('/'))
                                    # 決定年份
                                    if semester == "1":
                                        if month >= 9:
                                            year = int(academic_year) + 1911
                                        else:
                                            year = int(academic_year) + 1911 + 1
                                    else:
                                        if month >= 2 and month <= 8:
                                            year = int(academic_year) + 1911 + 1
                                        else:
                                            year = int(academic_year) + 1911
                                    
                                    start_dt = datetime(year, month, day)
                                    # 設定為學期結束日期
                                    if semester == "1":
                                        end_dt = datetime(year if month <= 2 else year + 1, 2, 28)  # 第一學期結束
                                    else:
                                        end_dt = datetime(year, 8, 31)  # 第二學期結束
                                        
                        elif ' 以前' in date_part:
                                # 格式: "月/日 以前" - 從學期開始到該日期
                                date_str = date_part.replace(' 以前', '').strip()
                                if '/' in date_str:
                                    month, day = map(int, date_str.split('/'))
                                    # 決定年份
                                    if semester == "1":
                                        if month >= 9:
                                            year = int(academic_year) + 1911
                                        else:
                                            year = int(academic_year) + 1911 + 1
                                    else:
                                        if month >= 2 and month <= 8:
                                            year = int(academic_year) + 1911 + 1
                                        else:
                                            year = int(academic_year) + 1911
                                    
                                    end_dt = datetime(year, month, day)
                                    # 設定為學期開始日期
                                    if semester == "1":
                                        start_dt = datetime(int(academic_year) + 1911, 9, 1)  # 第一學期開始
                                    else:
                                        start_dt = datetime(int(academic_year) + 1911 + 1, 2, 1)  # 第二學期開始
                                        
                        elif '~' in date_part:
                                # 格式: "月/日~月/日" - 期間範圍
                                start_date_str, end_date_str = date_part.split('~')
                                start_month, start_day = map(int, start_date_str.strip().split('/'))
                                end_month, end_day = map(int, end_date_str.strip().split('/'))
                                
                                # 決定開始年份
                                if semester == "1":
                                    if start_month >= 9:
                                        start_year = int(academic_year) + 1911
                                    else:
                                        start_year = int(academic_year) + 1911 + 1
                                else:
                                    if start_month >= 2 and start_month <= 8:
                                        start_year = int(academic_year) + 1911 + 1
                                    else:
                                        start_year = int(academic_year) + 1911
                                
                                # 決定結束年份
                                if semester == "1":
                                    if end_month >= 9:
                                        end_year = int(academic_year) + 1911
                                    else:
                                        end_year = int(academic_year) + 1911 + 1
                                else:
                                    if end_month >= 2 and end_month <= 8:
                                        end_year = int(academic_year) + 1911 + 1
                                    else:
                                        end_year = int(academic_year) + 1911
                                
                                start_dt = datetime(start_year, start_month, start_day)
                                end_dt = datetime(end_year, end_month, end_day)
                                
                        elif '-' in date_part:
                                # 格式: "月/日-月/日" - 標準範圍
                                start_date_str, end_date_str = date_part.split('-')
                                start_month, start_day = map(int, start_date_str.strip().split('/'))
                                end_month, end_day = map(int, end_date_str.strip().split('/'))
                                
                                # 決定開始年份
                                if semester == "1":
                                    if start_month >= 9:
                                        start_year = int(academic_year) + 1911
                                    else:
                                        start_year = int(academic_year) + 1911 + 1
                                else:
                                    if start_month >= 2 and start_month <= 8:
                                        start_year = int(academic_year) + 1911 + 1
                                    else:
                                        start_year = int(academic_year) + 1911
                                
                                # 決定結束年份
                                if semester == "1":
                                    if end_month >= 9:
                                        end_year = int(academic_year) + 1911
                                    else:
                                        end_year = int(academic_year) + 1911 + 1
                                else:
                                    if end_month >= 2 and end_month <= 8:
                                        end_year = int(academic_year) + 1911 + 1
                                    else:
                                        end_year = int(academic_year) + 1911
                                
                                start_dt = datetime(start_year, start_month, start_day)
                                end_dt = datetime(end_year, end_month, end_day)
                                
                        elif '/' in date_part:
                                # 格式: "月/日" - 單日
                                month, day = map(int, date_part.strip().split('/'))
                                # 決定年份
                                if semester == "1":
                                    if month >= 9:
                                        year = int(academic_year) + 1911
                                    else:
                                        year = int(academic_year) + 1911 + 1
                                else:
                                    if month >= 2 and month <= 8:
                                        year = int(academic_year) + 1911 + 1
                                    else:
                                        year = int(academic_year) + 1911
                                
                                start_dt = datetime(year, month, day)
                                end_dt = start_dt
                            
                        if start_dt and end_dt:
                                # 獲取事件類別名稱
                                category_name = self.category_mapping.get(code, '其他')
                                
                                # 如果指定了類別篩選，只返回符合條件的事件
                                if category and code != category:
                                    continue
                                
                                events.append({
                                    'id': f"{code}_{academic_year}_{semester}_{line_num}",
                                    'title': content,
                                    'start': start_dt.strftime('%Y-%m-%d'),
                                    'end': end_dt.strftime('%Y-%m-%d'),
                                    'code': code,
                                    'category': category_name,
                                    'academic_year': academic_year,
                                    'semester': semester,
                                    'isRange': start_dt != end_dt
                                })
                        else:
                            print(f"無法解析日期 (行 {line_num}): {line}")
                                
                    except ValueError as e:
                        print(f"日期解析錯誤 (行 {line_num}): {line}, 錯誤: {e}")
                        continue
                else:
                    print(f"格式不符合 (行 {line_num}): {line}")
                        
        except Exception as e:
            print(f"讀取行事曆檔案錯誤: {e}")
            return []
        
        return events

calendar_service = CalendarService()
