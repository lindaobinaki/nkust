from fastapi import APIRouter, HTTPException
from typing import Optional, Dict, Any
from app.services.midwarning import midwarning_service

router = APIRouter()

@router.get("/current/{student_id}")
async def get_current_midwarning(student_id: str):
    """
    獲取當前學期期中預警
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"⚠️ API: 獲取學生 {student_id} 的當前期中預警")
        
        # 使用期中預警服務獲取預警
        midwarning_summary = midwarning_service.get_current_midwarning(student_id)
        
        if not midwarning_summary or not midwarning_summary.get("success"):
            raise HTTPException(
                status_code=404, 
                detail="無法獲取期中預警資料，請確認已登入且session有效"
            )
        
        parsed_info = midwarning_summary.get("parsed_info", {})
        print(f"✅ API: 成功返回期中預警資料，包含 {len(parsed_info.get('warnings', []))} 門預警課程")
        
        return {
            "success": True,
            "message": "成功獲取期中預警資料",
            "data": parsed_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取當前期中預警時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取期中預警失敗: {str(e)}")

@router.get("/semester/{student_id}")
async def get_semester_midwarning(
    student_id: str,
    academic_year: str = "113",
    semester: str = "2"
):
    """
    獲取指定學期期中預警
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"⚠️ API: 獲取學生 {student_id} 的 {academic_year}-{semester} 學期期中預警")
        
        # 使用期中預警服務獲取指定學期預警
        midwarning_summary = midwarning_service.get_midwarning_summary(student_id, academic_year, semester)
        
        if not midwarning_summary["success"]:
            raise HTTPException(
                status_code=404, 
                detail=f"無法獲取 {academic_year}-{semester} 學期期中預警資料"
            )
        
        print(f"✅ API: 成功返回 {academic_year}-{semester} 學期期中預警資料")
        
        return {
            "success": True,
            "message": f"成功獲取 {academic_year}-{semester} 學期期中預警資料",
            "data": midwarning_summary.get("parsed_info", {})
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取學期期中預警時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取期中預警失敗: {str(e)}")

@router.get("/summary/{student_id}")
async def get_midwarning_summary_api(student_id: str):
    """
    獲取期中預警摘要統計
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"⚠️ API: 獲取學生 {student_id} 的期中預警摘要")
        
        # 獲取當前學期期中預警
        midwarning_summary = midwarning_service.get_current_midwarning(student_id)
        
        if not midwarning_summary or not midwarning_summary.get("success"):
            raise HTTPException(
                status_code=404, 
                detail="無法獲取期中預警資料"
            )
        
        midwarning_data = midwarning_summary.get("parsed_info", {})
        
        # 提取摘要資訊
        summary = {
            "student_info": {
                "student_id": midwarning_data.get("student_id"),
                "student_name": midwarning_data.get("student_name"),
                "academic_year": midwarning_data.get("academic_year"),
                "semester": midwarning_data.get("semester")
            },
            "warning_statistics": {
                "total_warnings": midwarning_data.get("total_warnings", 0),
                "warning_courses": len(midwarning_data.get("warnings", [])),
                "has_warnings": len(midwarning_data.get("warnings", [])) > 0,
                "warning_table_found": midwarning_data.get("warning_table_found", False)
            },
            "warning_details": midwarning_data.get("warnings", []),
            "extraction_time": midwarning_data.get("extraction_time")
        }
        
        print(f"✅ API: 成功返回期中預警摘要")
        
        return {
            "success": True,
            "message": "成功獲取期中預警摘要",
            "data": summary
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取期中預警摘要時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取期中預警摘要失敗: {str(e)}")

@router.get("/{student_id}")
async def get_midwarning(
    student_id: str,
    academic_year: str = "113",
    semester: str = "2"
):
    """
    獲取期中預警資料（通用端點）
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"⚠️ API: 獲取學生 {student_id} 的期中預警資料 ({academic_year}-{semester})")
        
        # 使用期中預警服務獲取預警
        midwarning_summary = midwarning_service.get_midwarning_summary(student_id, academic_year, semester)
        
        if not midwarning_summary["success"]:
            raise HTTPException(
                status_code=404, 
                detail=f"無法獲取 {academic_year}-{semester} 學期期中預警資料"
            )
        
        parsed_info = midwarning_summary.get("parsed_info", {})
        
        # 返回與成績查詢相同的格式
        return {
            "success": True,
            "message": f"成功獲取 {academic_year}-{semester} 學期期中預警資料",
            "data": parsed_info,
            "query_info": {
                "academic_year": academic_year,
                "semester": semester,
                "student_id": student_id,
                "query_time": midwarning_summary.get("query_time")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取期中預警時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取期中預警失敗: {str(e)}")
