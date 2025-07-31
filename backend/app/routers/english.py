from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.services.english import english_service
from app.services.session_manager import session_manager

router = APIRouter()

class EnglishScoreRequest(BaseModel):
    student_id: str
    password: str

@router.post("/scores")
async def get_english_scores(request: EnglishScoreRequest):
    """
    獲取英語畢業門檻檢定考試成績
    """
    try:
        # 呼叫英語成績服務
        scores_data = english_service.get_english_scores(
            request.student_id, 
            request.password
        )
        
        if not scores_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="登入失敗或無法獲取英語成績"
            )
        
        return {
            "success": True,
            "data": scores_data,
            "message": "英語成績獲取成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 英語成績API錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="英語成績服務暫時不可用"
        )

@router.get("/scores/{student_id}")
async def get_english_scores_by_id(student_id: str):
    """
    透過學號獲取英語成績（優先從快取獲取）
    """
    try:
        # 先嘗試從快取獲取
        cached_data = english_service.get_cached_english_scores(student_id)
        if cached_data:
            return {
                "success": True,
                "data": cached_data,
                "message": "英語成績獲取成功",
                "cached": True
            }
        
        # 快取中沒有資料，檢查是否有有效的session
        session_data = session_manager.get_session(student_id)
        if not session_data:
            # 沒有session，回傳查無資料的統一格式
            return {
                "success": True,
                "data": {
                    "success": True,
                    "student_id": student_id,
                    "scores": [],
                    "summary": {
                        "total_count": 0,
                        "has_scores": False,
                        "highest_score": None,
                        "latest_exam": None
                    },
                    "message": "查無英語成績資料"
                },
                "message": "查無英語成績資料",
                "cached": False
            }
        
        # 使用session獲取英語成績
        scores_data = english_service.get_english_scores_with_session(student_id)
        
        if scores_data and scores_data.get("success"):
            return {
                "success": True,
                "data": scores_data,
                "message": "英語成績獲取成功",
                "cached": False
            }
        else:
            # session無效或無法獲取成績，回傳查無資料的統一格式
            return {
                "success": True,
                "data": {
                    "success": True,
                    "student_id": student_id,
                    "scores": [],
                    "summary": {
                        "total_count": 0,
                        "has_scores": False,
                        "highest_score": None,
                        "latest_exam": None
                    },
                    "message": "查無英語成績資料"
                },
                "message": "查無英語成績資料",
                "cached": False
            }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 英語成績API錯誤: {str(e)}")
        # 回傳查無資料的統一格式，避免前端崩潰
        return {
            "success": True,
            "data": {
                "success": True,
                "student_id": student_id,
                "scores": [],
                "summary": {
                    "total_count": 0,
                    "has_scores": False,
                    "highest_score": None,
                    "latest_exam": None
                },
                "message": "英語成績服務暫時不可用，請稍後再試"
            },
            "message": "英語成績服務暫時不可用，請稍後再試",
            "cached": False
        }

@router.post("/refresh")
async def refresh_english_scores(request: EnglishScoreRequest):
    """
    重新獲取並快取英語成績
    """
    try:
        # 重新獲取英語成績
        scores_data = english_service.get_english_scores(
            request.student_id, 
            request.password
        )
        
        if not scores_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="登入失敗或無法獲取英語成績"
            )
        
        return {
            "success": True,
            "data": scores_data,
            "message": "英語成績重新整理成功",
            "cached": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 英語成績重新整理API錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="英語成績重新整理服務暫時不可用"
        )
