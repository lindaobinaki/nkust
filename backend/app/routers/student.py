from fastapi import APIRouter, HTTPException, status
from app.models.student import StudentInfo, Schedule
from app.services.student import student_service
from app.services.schedule import schedule_service

router = APIRouter()

@router.get("/info/{student_id}", response_model=StudentInfo)
async def get_student_info(student_id: str):
    """取得學生基本資料"""
    try:
        print(f"🔍 開始獲取學生 {student_id} 的基本資料...")
        student_info = await student_service.get_student_info(student_id)
        
        if not student_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到學生資料或session已過期"
            )
        
        return student_info
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 獲取學生基本資料時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="學生資料服務暫時不可用"
        )

@router.get("/schedule/{student_id}", response_model=Schedule)
async def get_schedule(student_id: str):
    """取得學生課表 (自動執行課表爬取)"""
    try:
        print(f"📅 開始獲取學生 {student_id} 的課表...")
        
        # 先嘗試從原有服務獲取
        schedule = await student_service.get_schedule(student_id)
        
        if not schedule:
            # 如果原有服務無法獲取，嘗試使用 schedule_service
            try:
                print(f"🔄 使用課表爬取服務獲取課表...")
                schedule_result = schedule_service.get_current_schedule(student_id)
                
                if schedule_result:
                    # 清理和轉換課程數據以符合 Course 模型
                    cleaned_courses = []
                    raw_courses = schedule_result.get('courses', [])
                    
                    for course in raw_courses:
                        if isinstance(course, dict):
                            # 轉換 time_slot 為字串格式
                            time_slot = course.get('time_slot')
                            if isinstance(time_slot, (int, float)):
                                # 結合星期和節次信息
                                day_chinese = course.get('day_chinese', '')
                                time_info = course.get('time_info', {})
                                period = time_info.get('period', str(time_slot))
                                time_slot = f"{day_chinese} 第{period}節" if day_chinese else f"第{period}節"
                            elif time_slot is None:
                                time_slot = "待更新"
                              # 處理 classroom 字段
                            classroom = course.get('classroom')
                            if classroom is None:
                                classroom = ""  # 當 classroom 為 None 時設為空字串
                            elif classroom == "無教室":
                                classroom = ""  # 當明確標記無教室時也設為空字串
                            elif not classroom or classroom.strip() == "":
                                classroom = ""  # 當教室為空或只有空白字符時設為空字串
                            # 如果 classroom 有實際內容則保持原樣
                            
                            # 處理 instructor 字段
                            instructor = course.get('instructor')
                            if instructor is None:
                                instructor = "待更新"
                            
                            # 處理 course_code 字段
                            course_code = course.get('course_code')
                            if course_code is None:
                                course_code = f"COURSE_{len(cleaned_courses)+1:03d}"
                            
                            cleaned_course = {
                                "course_code": course_code,
                                "course_name": course.get('course_name', '未知課程'),
                                "credits": course.get('credits', 0),
                                "instructor": instructor,
                                "time": time_slot,  # 使用 'time' 字段以符合格式化表格函數的期望
                                "classroom": classroom
                            }
                            cleaned_courses.append(cleaned_course)
                    
                    # 轉換格式以符合現有的 Schedule 模型，並加入格式化課表
                    try:
                        print(f"🔧 開始建立格式化課表表格...")
                        formatted_schedule_table = _create_formatted_schedule_table(cleaned_courses, schedule_result.get('time_slots', []))
                        print(f"✅ 格式化課表表格建立成功")
                    except Exception as e:
                        print(f"❌ 建立格式化課表表格時發生錯誤: {e}")
                        import traceback
                        traceback.print_exc()
                        formatted_schedule_table = None
                    
                    schedule = {
                        "student_id": student_id,
                        "courses": cleaned_courses,
                        "semester": schedule_result.get('semester_info', {}),
                        "last_updated": schedule_result.get('extraction_time')
                    }
                    
                    # 只有在格式化表格成功建立時才添加
                    if formatted_schedule_table:
                        schedule["formatted_table"] = formatted_schedule_table
                        print(f"✅ 已添加格式化課表表格到響應中")
                    
                    print(f"✅ 課表爬取成功，包含 {len(cleaned_courses)} 門課程")
                else:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="無法獲取課表資料"
                    )
                    
            except Exception as e:
                print(f"❌ 課表爬取失敗: {e}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="找不到課表資料或session已過期"
                )
        
        return schedule
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 獲取課表時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="課表服務暫時不可用"
        )


@router.get("/academic-info/{student_id}")
async def get_academic_info(student_id: str):
    """取得學生學期資訊 (學年度、學期等)"""
    try:
        print(f"📚 開始獲取學生 {student_id} 的學期資訊...")
        extra_info = student_service.get_extra_info(student_id)
        
        if not extra_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到學期資料或session已過期"
            )
        
        return extra_info
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 獲取學期資訊時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="學期資訊服務暫時不可用"
        )

def _create_formatted_schedule_table(courses, time_slots):
    """
    創建格式化的課表表格數據，適合前端顯示
    
    Args:
        courses: 課程列表
        time_slots: 時間段列表
        
    Returns:
        格式化的課表表格字典
    """
    import re
    
    # 定義完整的時間段結構（根據NKUST實際時間表）
    standard_time_slots = [
        {"period": "M", "start_time": "07:10", "end_time": "08:00", "display": "第 M 節 (07:10–08:00)"},
        {"period": "1", "start_time": "08:10", "end_time": "09:00", "display": "第 1 節 (08:10–09:00)"},
        {"period": "2", "start_time": "09:10", "end_time": "10:00", "display": "第 2 節 (09:10–10:00)"},
        {"period": "3", "start_time": "10:10", "end_time": "11:00", "display": "第 3 節 (10:10–11:00)"},
        {"period": "4", "start_time": "11:10", "end_time": "12:00", "display": "第 4 節 (11:10–12:00)"},
        {"period": "A", "start_time": "12:10", "end_time": "13:00", "display": "第 A 節 (12:10–13:00)"},
        {"period": "5", "start_time": "13:30", "end_time": "14:20", "display": "第 5 節 (13:30–14:20)"},
        {"period": "6", "start_time": "14:30", "end_time": "15:20", "display": "第 6 節 (14:30–15:20)"},
        {"period": "7", "start_time": "15:30", "end_time": "16:20", "display": "第 7 節 (15:30–16:20)"},
        {"period": "8", "start_time": "16:30", "end_time": "17:20", "display": "第 8 節 (16:30–17:20)"},
        {"period": "9", "start_time": "17:30", "end_time": "18:20", "display": "第 9 節 (17:30–18:20)"},
        {"period": "10", "start_time": "18:30", "end_time": "19:20", "display": "第 10 節 (18:30–19:20)"},
        {"period": "11", "start_time": "19:25", "end_time": "20:15", "display": "第 11 節 (19:25–20:15)"},
        {"period": "12", "start_time": "20:20", "end_time": "21:10", "display": "第 12 節 (20:20–21:10)"},
        {"period": "13", "start_time": "21:15", "end_time": "22:05", "display": "第 13 節 (21:15–22:05)"}
    ]
    
    # 定義星期結構
    weekdays = [
        {"key": "monday", "chinese": "一", "english": "Monday"},
        {"key": "tuesday", "chinese": "二", "english": "Tuesday"},
        {"key": "wednesday", "chinese": "三", "english": "Wednesday"},
        {"key": "thursday", "chinese": "四", "english": "Thursday"},
        {"key": "friday", "chinese": "五", "english": "Friday"},
        {"key": "saturday", "chinese": "六", "english": "Saturday"},
        {"key": "sunday", "chinese": "日", "english": "Sunday"}
    ]
    
    # 初始化課表表格
    schedule_table = {}
    for time_slot in standard_time_slots:
        period = time_slot["period"]
        schedule_table[period] = {
            "period": period,
            "display": time_slot["display"],
            "start_time": time_slot["start_time"],
            "end_time": time_slot["end_time"],
            "courses": {}
        }
        
        # 為每個時間段初始化每一天
        for day in weekdays:
            schedule_table[period]["courses"][day["key"]] = {
                "day_chinese": day["chinese"],
                "day_english": day["english"],
                "course": None  # 預設無課程
            }
    
    # 填入實際課程數據
    print(f"🔧 開始填入 {len(courses)} 門課程到格式化表格中...")
    
    for course in courses:
        time_slot = course.get('time', '')  # 使用正確的字段名稱
        
        # 從 time_slot 中提取星期和節次，格式如 "四 第1節"
        day_chinese = ''
        period = ''
        
        if isinstance(time_slot, str) and time_slot.strip():
            # 匹配 "星期 第節次節" 格式
            match = re.match(r'([一二三四五六日])\s*第(\w+)節', time_slot)
            if match:
                day_chinese = match.group(1)
                period = match.group(2)
                print(f"🔍 解析成功: {time_slot} -> 星期{day_chinese}, 第{period}節")
            else:
                # 如果不匹配，嘗試其他格式
                print(f"⚠️ 無法解析時間格式: '{time_slot}'")
                continue
        else:
            print(f"⚠️ 時間資訊為空或格式不正確: '{time_slot}'")
            continue
        
        # 根據中文星期對應到英文key
        day_mapping = {
            "一": "monday", "二": "tuesday", "三": "wednesday", 
            "四": "thursday", "五": "friday", "六": "saturday", "日": "sunday"
        }
        day_key = day_mapping.get(day_chinese)
        
        if period in schedule_table and day_key:
            # 格式化課程顯示資訊
            classroom = course.get('classroom', '')
            classroom_display = f" / {classroom}" if classroom and classroom != "待更新" else ""
            if classroom == "線上課程":
                classroom_display = " / 線上"
            elif not classroom or classroom == "無教室":
                classroom_display = ""
            
            course_display = {
                "course_name": course.get('course_name', ''),
                "instructor": course.get('instructor', ''),
                "classroom": course.get('classroom', ''),
                "course_code": course.get('course_code', ''),
                "credits": course.get('credits', 0),
                "formatted_text": f"{course.get('course_name', '')}<br>{course.get('instructor', '')}{classroom_display}"
            }
            
            schedule_table[period]["courses"][day_key]["course"] = course_display
            print(f"✅ 成功添加課程: {course.get('course_name', 'Unknown')} -> {day_chinese} 第{period}節")
        else:
            print(f"❌ 無法映射課程到表格: period='{period}', day_key='{day_key}'")
    
    # 計算實際映射的課程數量
    mapped_courses = sum(1 for period in schedule_table.values() 
                        for day in period["courses"].values() 
                        if day["course"] is not None)
    
    print(f"📊 課程映射完成: {mapped_courses}/{len(courses)} 門課程成功映射到表格中")
    
    # 組織最終返回格式
    formatted_table = {
        "weekdays": weekdays,
        "time_slots": standard_time_slots,
        "schedule": schedule_table,  # 使用 'schedule' 而不是 'schedule_data' 以符合預期
        "summary": {
            "total_periods": len(standard_time_slots),
            "total_weekdays": len(weekdays),
            "courses_count": len(courses),
            "mapped_courses": mapped_courses
        }
    }
    
    return formatted_table
