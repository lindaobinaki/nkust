from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional, Dict, Any, List
from app.services.grades import grades_service
import asyncio
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/current/{student_id}")
async def get_current_grades(student_id: str):
    """
    獲取當前學期成績
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📊 API: 獲取學生 {student_id} 的當前成績")
        
        # 使用成績服務獲取成績
        grades_data = grades_service.get_current_grades(student_id)
        
        if not grades_data:
            print(f"⚠️ 無法獲取學生 {student_id} 的成績資料")
            raise HTTPException(
                status_code=404,
                detail="無法獲取成績資料，請確認已登入且session有效"
            )
        
        print(f"✅ API: 成功返回成績資料，包含 {grades_data.get('course_count', 0)} 門課程")
        
        return {
            "success": True,
            "message": "成功獲取成績資料",
            "data": grades_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取當前成績時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取成績失敗: {str(e)}")

@router.get("/semester/{student_id}")
async def get_semester_grades(
    student_id: str,
    academic_year: str = "113",
    semester: str = "2"
):
    """
    獲取指定學期成績
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📊 API: 獲取學生 {student_id} 的 {academic_year}-{semester} 學期成績")
        
        # 使用成績服務獲取指定學期成績
        grades_result = grades_service.get_semester_grades(student_id, academic_year, semester)
        
        if not grades_result or not grades_result.get("success"):
            print(f"⚠️ 無法獲取學生 {student_id} 的 {academic_year}-{semester} 學期成績")
            raise HTTPException(
                status_code=404,
                detail=f"無法獲取 {academic_year}-{semester} 學期成績資料"
            )
        
        # 提取 parsed_info 作為主要數據
        grades_data = grades_result.get("parsed_info", {})
        
        print(f"✅ API: 成功返回 {academic_year}-{semester} 學期成績資料")
        
        return {
            "success": True,
            "message": f"成功獲取 {academic_year}-{semester} 學期成績資料",
            "data": grades_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取學期成績時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取成績失敗: {str(e)}")

@router.get("/summary/{student_id}")
async def get_grades_summary_api(student_id: str):
    """
    獲取成績摘要統計
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📊 API: 獲取學生 {student_id} 的成績摘要")
          # 獲取當前學期成績
        grades_summary = grades_service.get_current_grades(student_id)
        
        if not grades_summary or not grades_summary.get("success"):
            raise HTTPException(
                status_code=404, 
                detail="無法獲取成績資料"
            )
        
        grades_data = grades_summary.get("parsed_info", {})
        
        # 提取摘要資訊
        summary = {
            "student_info": {
                "student_id": grades_data.get("student_id"),
                "student_name": grades_data.get("student_name"),
                "academic_year": grades_data.get("academic_year"),
                "semester": grades_data.get("semester")
            },
            "academic_performance": {
                "gpa": grades_data.get("gpa", 0.0),
                "total_credits": grades_data.get("total_credits", 0),
                "earned_credits": grades_data.get("earned_credits", 0),
                "total_courses": len(grades_data.get("grades", [])),
                "credit_completion_rate": grades_data.get("semester_summary", {}).get("credit_completion_rate", 0)
            },
            "grade_distribution": _calculate_grade_distribution(grades_data.get("grades", [])),
            "extraction_time": grades_data.get("extraction_time")
        }
        
        print(f"✅ API: 成功返回成績摘要")
        
        return {
            "success": True,
            "message": "成功獲取成績摘要",
            "data": summary
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取成績摘要時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取成績摘要失敗: {str(e)}")

def _calculate_grade_distribution(grades: list) -> Dict[str, Any]:
    """
    計算成績分布統計
    """
    distribution = {
        "A": 0,    # 90-100
        "B": 0,    # 80-89
        "C": 0,    # 70-79
        "D": 0,    # 60-69
        "F": 0,    # <60
        "Other": 0  # 非數字成績
    }
    
    total_grades = len(grades)
    
    for grade in grades:
        score = grade.get("score", "")
        try:
            numeric_score = float(score)
            if numeric_score >= 90:
                distribution["A"] += 1
            elif numeric_score >= 80:
                distribution["B"] += 1
            elif numeric_score >= 70:
                distribution["C"] += 1
            elif numeric_score >= 60:
                distribution["D"] += 1
            else:
                distribution["F"] += 1
        except (ValueError, TypeError):
            distribution["Other"] += 1
    
    # 計算百分比
    percentages = {}
    for grade_level, count in distribution.items():
        percentages[f"{grade_level}_percentage"] = round(count / total_grades * 100, 1) if total_grades > 0 else 0
    
    return {
        "counts": distribution,
        "percentages": percentages,
        "total_courses": total_grades
    }

@router.get("/optimized/{student_id}")
async def get_optimized_grades(
    student_id: str,
    academic_year: str = "113",
    semester: str = "2",
    use_cache: bool = True
):
    """
    使用優化服務獲取成績（異步+快取）
    """
    try:
        logger.info(f"📊 優化成績查詢: {student_id} ({academic_year}-{semester})")
          # 動態導入簡化版優化服務
        try:
            from app.services.simple_optimized_grades import get_simple_optimized_grades_service
            service = await get_simple_optimized_grades_service()
            
            # 異步獲取成績
            grades_data = await service.get_grades_async(
                student_id=student_id,
                academic_year=academic_year,
                semester=semester,
                use_cache=use_cache
            )
            
            if not grades_data:
                raise HTTPException(
                    status_code=404,
                    detail="無法獲取成績資料，請確認已登入且session有效"
                )
            
            # 獲取服務統計
            stats = service.get_stats()
            
            return {
                "success": True,
                "message": "成功獲取成績資料（優化版）",
                "data": grades_data,
                "performance": {
                    "cache_hit_rate": f"{stats['cache_hit_rate']:.1f}%",
                    "avg_response_time": f"{stats['avg_response_time']:.3f}s",
                    "total_requests": stats['total_requests']
                }
            }
            
        except ImportError as e:
            logger.warning(f"優化服務不可用，回退到標準服務: {e}")
            # 回退到標準服務
            grades_summary = grades_service.get_semester_grades(
                student_id, academic_year, semester
            )
            
            if not grades_summary or not grades_summary.get("success"):
                raise HTTPException(
                    status_code=404,
                    detail="無法獲取成績資料"
                )
            
            return {
                "success": True,
                "message": "成功獲取成績資料（標準版）",
                "data": grades_summary.get("parsed_info", {})
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 優化成績查詢錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取成績失敗: {str(e)}")

@router.post("/batch")
async def batch_get_grades(requests: List[Dict[str, str]], max_concurrent: int = 5):
    """
    批量獲取多個學生的成績
    
    Body example:
    [
        {"student_id": "C113156108", "academic_year": "113", "semester": "2"},
        {"student_id": "C113156109", "academic_year": "113", "semester": "1"}
    ]
    """
    try:
        if not requests or len(requests) > 20:  # 限制批量請求數量
            raise HTTPException(
                status_code=400,
                detail="批量請求數量必須在1-20之間"
            )
        
        logger.info(f"🚀 批量成績查詢: {len(requests)} 個請求")
        
        try:
            from app.services.simple_optimized_grades import get_simple_optimized_grades_service
            service = await get_simple_optimized_grades_service()
            
            # 批量異步查詢
            results = await service.batch_get_grades(requests, max_concurrent)
            
            # 統計結果
            successful_count = sum(1 for r in results if r is not None)
            stats = service.get_stats()
            
            return {
                "success": True,
                "message": f"批量查詢完成: {successful_count}/{len(requests)} 成功",
                "data": results,
                "performance": {
                    "successful_requests": successful_count,
                    "total_requests": len(requests),
                    "cache_hit_rate": f"{stats['cache_hit_rate']:.1f}%",
                    "avg_response_time": f"{stats['avg_response_time']:.3f}s"
                }
            }
            
        except ImportError:
            # 回退到逐個查詢
            logger.warning("優化服務不可用，使用標準服務逐個查詢")
            results = []
            
            for req in requests:
                try:
                    grade_result = grades_service.get_semester_grades(
                        req.get("student_id"),
                        req.get("academic_year", "113"),
                        req.get("semester", "2")
                    )
                    results.append(grade_result.get("parsed_info") if grade_result else None)
                except Exception as e:
                    logger.error(f"單個查詢失敗: {e}")
                    results.append(None)
            
            successful_count = sum(1 for r in results if r is not None)
            return {
                "success": True,
                "message": f"批量查詢完成（標準版）: {successful_count}/{len(requests)} 成功",
                "data": results
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 批量成績查詢錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"批量查詢失敗: {str(e)}")

@router.get("/stats")
async def get_grades_service_stats():
    """獲取成績服務統計信息"""
    try:
        stats = {"standard_service": "active"}
        
        try:
            from app.services.simple_optimized_grades import get_simple_optimized_grades_service
            service = await get_simple_optimized_grades_service()
            optimized_stats = service.get_stats()
            stats["optimized_service"] = optimized_stats
        except ImportError:
            stats["optimized_service"] = "unavailable"
        
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"❌ 獲取統計錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取統計失敗: {str(e)}")

@router.delete("/cache/{student_id}")
async def clear_grades_cache(student_id: str):
    """清除特定學生的成績快取"""
    try:
        try:
            from app.services.simple_optimized_grades import get_simple_optimized_grades_service
            service = await get_simple_optimized_grades_service()
            service.clear_cache(student_id)
            
            return {
                "success": True,
                "message": f"已清除 {student_id} 的成績快取"
            }
        except ImportError:
            return {
                "success": True,
                "message": "標準服務無需清除快取"
            }
            
    except Exception as e:
        logger.error(f"❌ 清除快取錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"清除快取失敗: {str(e)}")
