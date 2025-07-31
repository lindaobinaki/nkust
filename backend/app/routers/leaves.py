from fastapi import APIRouter, HTTPException
from typing import Optional, Dict, Any
from app.services.leaves import leaves_service

router = APIRouter()

@router.get("/current/{student_id}")
async def get_current_leaves(student_id: str):
    """
    獲取當前學期請假記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📝 API: 獲取學生 {student_id} 的當前請假記錄")
        
        # 使用請假服務獲取請假記錄
        leaves_result = leaves_service.get_current_leaves(student_id)        
        if not leaves_result or not leaves_result.get("success"):
            error_message = leaves_result.get("message", "無法獲取請假記錄")
            raise HTTPException(
                status_code=404, 
                detail=f"無法獲取請假記錄：{error_message}"
            )
        
        data = leaves_result.get("data", {})
        leaves = data.get("leaves", [])
        print(f"✅ API: 成功返回請假記錄，包含 {len(leaves)} 筆記錄")
        
        return {
            "success": True,
            "message": "成功獲取請假記錄",
            "data": {
                "leaves": leaves,
                "total_count": len(leaves),
                "last_updated": data.get("last_updated")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取當前請假記錄時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取請假記錄失敗: {str(e)}")

@router.get("/semester/{student_id}")
async def get_semester_leaves(
    student_id: str,
    academic_year: str = "113",
    semester: str = "2"
):
    """
    獲取指定學期請假記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📝 API: 獲取學生 {student_id} 的 {academic_year}-{semester} 學期請假記錄")
          # 使用請假服務獲取指定學期請假記錄
        leaves_result = leaves_service.get_semester_leaves(
            student_id, academic_year, semester
        )
        
        if not leaves_result["success"]:
            raise HTTPException(
                status_code=404, 
                detail=f"無法獲取 {academic_year}-{semester} 學期請假記錄"
            )
        
        data = leaves_result.get("data", {})
        leaves = data.get("leaves", [])
        print(f"✅ API: 成功返回 {academic_year}-{semester} 學期請假記錄，包含 {len(leaves)} 筆記錄")
        
        return {
            "success": True,
            "message": f"成功獲取 {academic_year}-{semester} 學期請假記錄",
            "data": {
                "leaves": leaves,
                "total_count": len(leaves),
                "academic_year": academic_year,
                "semester": semester,
                "last_updated": data.get("last_updated")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取學期請假記錄時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取請假記錄失敗: {str(e)}")

@router.get("/statistics/{student_id}")
async def get_leaves_statistics(student_id: str):
    """
    獲取請假記錄統計
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📝 API: 獲取學生 {student_id} 的請假統計")
        
        # 獲取當前學期請假記錄
        leaves_result = leaves_service.get_current_leaves(student_id)
        
        if not leaves_result or not leaves_result.get("success"):
            raise HTTPException(
                status_code=404, 
                detail="無法獲取請假記錄"
            )
        
        leaves_data = leaves_result.get("data", {})
        leaves = leaves_data.get("leaves", [])
        
        # 計算統計資訊
        statistics = _calculate_leaves_statistics(leaves)
        
        print(f"✅ API: 成功返回請假統計")
        
        return {
            "success": True,
            "message": "成功獲取請假統計",
            "data": {
                "statistics": statistics,
                "total_records": len(leaves),
                "last_updated": leaves_data.get("last_updated")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取請假統計時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取請假統計失敗: {str(e)}")

@router.get("/calendar/{student_id}")
async def get_leaves_calendar(student_id: str, year: Optional[int] = None, month: Optional[int] = None):
    """
    獲取請假日曆資料（按日期分組的請假記錄）
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📝 API: 獲取學生 {student_id} 的請假日曆資料")
        
        # 獲取當前學期請假記錄
        leaves_result = leaves_service.get_current_leaves(student_id)
        
        if not leaves_result or not leaves_result.get("success"):
            raise HTTPException(
                status_code=404, 
                detail="無法獲取請假記錄"
            )
        
        leaves_data = leaves_result.get("data", {})
        leaves = leaves_data.get("leaves", [])
        
        # 處理日曆格式
        calendar_data = _format_leaves_for_calendar(leaves, year, month)
        
        print(f"✅ API: 成功返回請假日曆資料")
        
        return {
            "success": True,
            "message": "成功獲取請假日曆資料",
            "data": {
                "calendar": calendar_data,
                "total_leave_days": len(calendar_data),
                "year": year,
                "month": month,
                "last_updated": leaves_data.get("last_updated")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取請假日曆時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取請假日曆失敗: {str(e)}")

@router.post("/preload/{student_id}")
async def preload_leaves_cache(student_id: str, academic_year: str = "113", semester: str = "2"):
    """
    預載請假記錄快取（非同步）
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"🚀 API: 預載學生 {student_id} 的請假記錄快取")
        
        # 觸發非同步預載
        leaves_service.preload_cache_async(student_id, academic_year, semester)
        
        return {
            "success": True,
            "message": f"已開始預載學生 {student_id} 的請假記錄快取",
            "data": {
                "student_id": student_id,
                "academic_year": academic_year,
                "semester": semester
            }
        }
        
    except Exception as e:
        print(f"❌ API: 預載快取時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"預載快取失敗: {str(e)}")

def _calculate_leaves_statistics(leaves: list) -> Dict[str, Any]:
    """
    計算請假統計資訊
    """
    if not leaves:
        return {
            "leave_types": {},
            "total_days": 0,
            "total_hours": 0,
            "most_common_reason": "無",
            "leave_frequency": {}
        }
    
    # 統計假別
    leave_types = {}
    total_days = 0
    total_hours = 0
    reasons = {}
    
    for leave in leaves:
        # 假別統計
        leave_type = leave.get("假別", leave.get("請假類別", "未知"))
        leave_types[leave_type] = leave_types.get(leave_type, 0) + 1
        
        # 請假天數/時數統計（嘗試從各種可能的欄位提取）
        duration_fields = ["天數", "時數", "請假天數", "請假時數", "節次"]
        for field in duration_fields:
            if field in leave:
                try:
                    value = float(leave[field])
                    if "天" in field:
                        total_days += value
                    elif "時" in field or "節" in field:
                        total_hours += value
                except (ValueError, TypeError):
                    pass
        
        # 請假原因統計
        reason = leave.get("請假原因", leave.get("原因", "其他"))
        if reason and reason.strip():
            reasons[reason] = reasons.get(reason, 0) + 1
    
    # 找出最常見的請假原因
    most_common_reason = "無"
    if reasons:
        most_common_reason = max(reasons.keys(), key=lambda k: reasons[k])
    
    return {
        "leave_types": leave_types,
        "total_days": total_days,
        "total_hours": total_hours,
        "most_common_reason": most_common_reason,
        "leave_frequency": {
            "total_requests": len(leaves),
            "average_per_month": round(len(leaves) / 12, 2) if len(leaves) > 0 else 0
        },
        "reasons_breakdown": reasons
    }

def _format_leaves_for_calendar(leaves: list, year: Optional[int] = None, month: Optional[int] = None) -> Dict[str, list]:
    """
    將請假記錄格式化為日曆格式（按日期分組）
    """
    calendar_data = {}
    
    if not leaves:
        return calendar_data
    
    import re
    from datetime import datetime
    
    for leave in leaves:
        # 嘗試從各種可能的欄位提取日期
        date_fields = ["請假日期", "日期", "開始日期", "起始日期"]
        leave_date = None
        
        for field in date_fields:
            if field in leave and leave[field]:
                date_str = leave[field].strip()
                
                # 嘗試解析各種日期格式
                date_patterns = [
                    r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})',  # 2024-01-01 或 2024/01/01
                    r'(\d{3})[/-](\d{1,2})[/-](\d{1,2})',  # 113-01-01 (民國年)
                    r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})',  # 01-01-2024
                ]
                
                for pattern in date_patterns:
                    match = re.search(pattern, date_str)
                    if match:
                        try:
                            year_part = int(match.group(1))
                            month_part = int(match.group(2))
                            day_part = int(match.group(3))
                            
                            # 處理民國年
                            if year_part < 1000:
                                year_part += 1911
                            
                            # 如果指定了年月篩選
                            if year and year != year_part:
                                continue
                            if month and month != month_part:
                                continue
                            
                            leave_date = f"{year_part:04d}-{month_part:02d}-{day_part:02d}"
                            break
                        except ValueError:
                            continue
                
                if leave_date:
                    break
        
        # 如果成功解析到日期，加入日曆資料
        if leave_date:
            if leave_date not in calendar_data:
                calendar_data[leave_date] = []
            
            calendar_data[leave_date].append({
                "leave_type": leave.get("假別", leave.get("請假類別", "未知")),
                "reason": leave.get("請假原因", leave.get("原因", "未提供")),
                "duration": leave.get("天數", leave.get("時數", leave.get("節次", "未知"))),
                "status": leave.get("狀態", leave.get("審核狀態", "未知")),
                "raw_data": leave
            })
    
    return calendar_data
