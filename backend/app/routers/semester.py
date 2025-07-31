from fastapi import APIRouter
from datetime import datetime, date, timedelta
from app.core.config import settings
import math

router = APIRouter()

@router.get("/semester-progress")
async def get_semester_progress():
    """獲取學期進度資訊"""
    try:
        # 解析學期開始和結束日期
        start_date = datetime.strptime(settings.semester_start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(settings.semester_end_date, "%Y-%m-%d").date()
        today = date.today()
        
        # 計算學期總天數
        total_days = (end_date - start_date).days + 1
        
        # 計算已過天數
        if today < start_date:
            # 學期還未開始
            elapsed_days = 0
            progress_percentage = 0
        elif today > end_date:
            # 學期已結束
            elapsed_days = total_days
            progress_percentage = 100
        else:
            # 學期進行中
            elapsed_days = (today - start_date).days + 1
            progress_percentage = min(round((elapsed_days / total_days) * 100, 1), 100)
          # 計算第幾週（以每週一為新週開始）
        # 找到學期開始日期所在週的週一
        start_weekday = start_date.weekday()  # 0=Monday, 6=Sunday
        semester_monday = start_date - timedelta(days=start_weekday)
        
        # 找到今天所在週的週一
        today_weekday = today.weekday()
        current_monday = today - timedelta(days=today_weekday)
        
        # 計算週數差
        week_diff = (current_monday - semester_monday).days // 7
        current_week = max(1, week_diff + 1)
        
        # 如果今天超過學期結束日期，則週數為最後一週
        if today > end_date:
            end_weekday = end_date.weekday()
            end_monday = end_date - timedelta(days=end_weekday)
            total_weeks = (end_monday - semester_monday).days // 7 + 1
            current_week = total_weeks
        
        return {
            "today": today.strftime("%Y-%m-%d"),
            "today_chinese": today.strftime("%m月%d日"),
            "current_week": current_week,
            "progress_percentage": progress_percentage,
            "semester_start": settings.semester_start_date,
            "semester_end": settings.semester_end_date,
            "academic_year": settings.current_academic_year,
            "semester": settings.current_semester,
            "total_days": total_days,
            "elapsed_days": elapsed_days
        }
        
    except Exception as e:
        print(f"❌ 獲取學期進度錯誤: {str(e)}")
        # 返回預設值避免前端錯誤
        return {
            "today": date.today().strftime("%Y-%m-%d"),
            "today_chinese": date.today().strftime("%m月%d日"),
            "current_week": 1,
            "progress_percentage": 0,
            "semester_start": "2025-02-17",
            "semester_end": "2025-06-22",
            "academic_year": "113",
            "semester": "下學期",
            "total_days": 0,
            "elapsed_days": 0
        }
