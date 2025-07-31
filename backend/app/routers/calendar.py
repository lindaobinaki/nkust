from fastapi import APIRouter
from app.services.calendar import calendar_service

router = APIRouter()

@router.get("/events")
def get_calendar_events(academic_year: str, semester: str, category: str = None):
    """
    取得指定學期的行事曆事件資料
    
    Args:
        academic_year: 學年度 (例如: "113")
        semester: 學期 (例如: "1" 或 "2")
        category: 類別篩選 (可選，例如: "秘", "人", "課" 等)
    """
    try:
        events = calendar_service.get_calendar_events(academic_year, semester, category)
        return {
            "success": True,
            "events": events,
            "academic_year": academic_year,
            "semester": semester,
            "category": category,
            "total": len(events)
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"獲取行事曆事件失敗: {str(e)}",
            "academic_year": academic_year,
            "semester": semester,
            "category": category
        }

@router.get("/categories")
def get_calendar_categories():
    """
    取得所有可用的行事曆事件類別
    """
    try:
        return {
            "success": True,
            "categories": calendar_service.category_mapping
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"獲取類別失敗: {str(e)}"
        }
