from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any
from app.services.schedule import schedule_service

router = APIRouter()

@router.get("/current/{student_id}")
async def get_current_schedule(student_id: str):
    """
    獲取當前學期課表
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📅 API: 獲取學生 {student_id} 的當前課表")
        
        # 使用課表服務獲取課表
        schedule_result = schedule_service.get_current_schedule(student_id)
        
        if not schedule_result:
            raise HTTPException(
                status_code=404, 
                detail="無法獲取課表資料，請確認已登入且session有效"
            )
        
        courses = schedule_result.get("courses", [])
        # 嘗試生成 formatted_table
        formatted_table = None
        if courses:
            # 如果有課程資料，生成 formatted_table
            from app.services.schedule import schedule_service as ss
            parsed_info = {
                "courses": courses,
                "time_slots": schedule_result.get("time_slots", [])
            }
            formatted_table = ss._generate_formatted_table(parsed_info)
        
        print(f"✅ API: 成功返回課表資料，包含 {len(courses)} 門課程")
        
        return {
            "success": True,
            "message": "成功獲取課表資料",
            "data": {
                "courses": courses,
                "formatted_table": formatted_table,  # 前端需要的格式化表格
                "semester_info": schedule_result.get("semester_info", {}),
                "total_courses": len(courses)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取當前課表時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取課表失敗: {str(e)}")

@router.get("/semester/{student_id}")
async def get_semester_schedule(
    student_id: str,
    academic_year: str = Query(default="113", description="學年度"),
    semester: str = Query(default="2", description="學期")
):
    """
    獲取指定學期課表
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📅 API: 獲取學生 {student_id} 的 {academic_year} 學年第 {semester} 學期課表")
        
        # 使用課表服務獲取指定學期課表
        schedule_result = schedule_service.get_semester_schedule(
            student_id, academic_year, semester
        )
        
        if not schedule_result or not schedule_result.get("success"):
            raise HTTPException(
                status_code=404, 
                detail=f"無法獲取 {academic_year} 學年第 {semester} 學期課表資料"
            )
        
        courses = schedule_result.get("courses", [])
        formatted_table = schedule_result.get("formatted_table")
        
        print(f"✅ API: 成功返回學期課表資料，包含 {len(courses)} 門課程")
        
        # 檢查 formatted_table 是否可用
        if formatted_table and formatted_table.get("schedule"):
            print(f"✅ formatted_table 可用，包含 {len(formatted_table['schedule'])} 個時段")
        else:
            print(f"⚠️ formatted_table 不可用或為空")
        
        return {
            "success": True,
            "message": f"成功獲取 {academic_year} 學年第 {semester} 學期課表資料",
            "data": {
                "courses": courses,
                "formatted_table": formatted_table,  # 前端需要的格式化表格
                "semester_info": schedule_result.get("semester_info", {}),
                "academic_year": academic_year,
                "semester": semester,
                "total_courses": len(courses)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取學期課表時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取學期課表失敗: {str(e)}")

@router.get("/weekly/{student_id}")
async def get_weekly_schedule(student_id: str):
    """
    獲取週課表格式的課表資料
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📅 API: 獲取學生 {student_id} 的週課表")
        
        # 先獲取當前課表
        schedule_result = schedule_service.get_current_schedule(student_id)
        
        if not schedule_result or not schedule_result.get("success"):
            raise HTTPException(
                status_code=404, 
                detail="無法獲取課表資料，請確認已登入且session有效"
            )
        
        courses = schedule_result.get("courses", [])
        
        # 轉換為週課表格式
        weekly_schedule = _convert_to_weekly_format(courses)
        
        print(f"✅ API: 成功返回週課表資料")
        
        return {
            "success": True,
            "message": "成功獲取週課表資料",
            "data": {
                "weekly_schedule": weekly_schedule,
                "total_courses": len(courses)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取週課表時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取週課表失敗: {str(e)}")

def _convert_to_weekly_format(courses: list) -> Dict[str, Dict[str, list]]:
    """
    將課程列表轉換為週課表格式
    
    返回格式:
    {
        "Monday": {
            "1": [course1, course2],
            "2": [course3],
            ...
        },
        "Tuesday": {
            ...
        },
        ...
    }
    """
    weekly_schedule = {
        "Monday": {},
        "Tuesday": {},
        "Wednesday": {},
        "Thursday": {},
        "Friday": {},
        "Saturday": {},
        "Sunday": {}
    }
    
    # 星期對應表
    day_mapping = {
        "一": "Monday",
        "二": "Tuesday", 
        "三": "Wednesday",
        "四": "Thursday",
        "五": "Friday",
        "六": "Saturday",
        "日": "Sunday"
    }
    
    for course in courses:
        # 解析課程時間，例如 "一1-2", "三3-4"
        time_str = course.get("time", "")
        if not time_str:
            continue
            
        try:
            # 假設時間格式為 "一1-2" 或 "三3-4"
            day_char = time_str[0]  # 取第一個字符作為星期
            time_periods = time_str[1:]  # 取剩餘部分作為節次
            
            if day_char in day_mapping:
                day_english = day_mapping[day_char]
                
                # 解析節次，例如 "1-2" 或 "3-4"
                if "-" in time_periods:
                    start_period, end_period = time_periods.split("-")
                    for period in range(int(start_period), int(end_period) + 1):
                        period_str = str(period)
                        if period_str not in weekly_schedule[day_english]:
                            weekly_schedule[day_english][period_str] = []
                        weekly_schedule[day_english][period_str].append(course)
                else:
                    # 單一節次
                    if time_periods not in weekly_schedule[day_english]:
                        weekly_schedule[day_english][time_periods] = []
                    weekly_schedule[day_english][time_periods].append(course)
                    
        except (ValueError, IndexError) as e:
            print(f"⚠️ 解析課程時間失敗: {time_str}, 錯誤: {e}")
            continue
    
    return weekly_schedule
