from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional, Dict, Any, List
from app.services.receipts import receipts_service
import asyncio
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/current/{student_id}")
async def get_current_receipts(student_id: str):
    """
    獲取當前學期收據記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"🧾 API: 獲取學生 {student_id} 的當前收據記錄")
        
        # 使用收據服務獲取收據記錄
        receipt_result = receipts_service.get_receipt_summary(student_id)
        
        if not receipt_result or not receipt_result.get("success"):
            print(f"⚠️ 無法獲取學生 {student_id} 的收據記錄")
            raise HTTPException(
                status_code=404,
                detail="無法獲取收據記錄，請確認已登入且session有效"
            )
        
        parsed_info = receipt_result.get("parsed_info", {})
        receipt_items = parsed_info.get("receipt_items", [])
        
        print(f"🔍 DEBUG: parsed_info keys: {list(parsed_info.keys())}")
        print(f"🔍 DEBUG: receipt_items type: {type(receipt_items)}, length: {len(receipt_items)}")
        if receipt_items:
            print(f"🔍 DEBUG: first receipt_item keys: {list(receipt_items[0].keys()) if receipt_items else 'N/A'}")
        
        print(f"✅ API: 成功返回收據記錄，包含 {len(receipt_items)} 筆收據")
        
        return {
            "success": True,
            "message": "成功獲取收據記錄",
            "data": {
                "student_id": student_id,
                "student_name": parsed_info.get("student_name", ""),
                "semester_info": {
                    "academic_year": parsed_info.get("academic_year", ""),
                    "semester": parsed_info.get("semester", ""),
                    "student_name": parsed_info.get("student_name", "")
                },
                "receipt_items": receipt_items,  # 改為前端期望的欄位名
                "receipt_items_count": parsed_info.get("total_count", 0),
                "total_paid_amount": parsed_info.get("total_paid_amount", 0),
                "receipt_table_found": parsed_info.get("receipt_table_found", False),
                "receipt_table_html": parsed_info.get("receipt_table_html", ""),
                "query_date": receipt_result.get("query_time", ""),
                "extraction_time": receipt_result.get("extraction_time", ""),
                "last_updated": receipt_result.get("extraction_time", "")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取當前收據時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取收據失敗: {str(e)}")

@router.get("/semester/{student_id}")
async def get_semester_receipts(
    student_id: str,
    academic_year: str = "114",
    semester: str = "1"
):
    """
    獲取指定學期收據記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"🧾 API: 獲取學生 {student_id} 的 {academic_year}-{semester} 學期收據記錄")
        
        # 使用收據服務獲取指定學期收據記錄
        receipt_result = receipts_service.get_receipt_summary(student_id, academic_year, semester)
        
        if not receipt_result or not receipt_result.get("success"):
            print(f"⚠️ 無法獲取學生 {student_id} 的 {academic_year}-{semester} 學期收據記錄")
            raise HTTPException(
                status_code=404,
                detail=f"無法獲取 {academic_year}-{semester} 學期收據記錄"
            )
        
        parsed_info = receipt_result.get("parsed_info", {})
        receipt_items = parsed_info.get("receipt_items", [])
        
        print(f"✅ API: 成功返回 {academic_year}-{semester} 學期收據記錄，包含 {len(receipt_items)} 筆收據")
        
        return {
            "success": True,
            "message": f"成功獲取 {academic_year}-{semester} 學期收據記錄",
            "data": {
                "receipts": receipt_items,
                "receipts_count": parsed_info.get("total_count", 0),
                "paid_count": parsed_info.get("paid_count", 0),
                "receipt_status": parsed_info.get("receipt_status", ""),
                "academic_year": academic_year,
                "semester": semester,
                "extraction_time": receipt_result.get("extraction_time", ""),
                "last_updated": receipt_result.get("extraction_time", "")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取學期收據時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取收據失敗: {str(e)}")

@router.get("/summary/{student_id}")
async def get_receipts_summary(student_id: str):
    """
    獲取收據摘要統計
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"🧾 API: 獲取學生 {student_id} 的收據摘要")
        
        # 獲取收據摘要
        receipt_summary = receipts_service.get_receipt_summary(student_id)
        
        if not receipt_summary or not receipt_summary.get("success"):
            raise HTTPException(
                status_code=404,
                detail="無法獲取收據摘要"
            )
        
        parsed_info = receipt_summary.get("parsed_info", {})
        
        return {
            "success": True,
            "message": "成功獲取收據摘要",
            "data": parsed_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"獲取收據摘要失敗: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取收據摘要失敗: {str(e)}")

@router.post("/get_url")
async def get_receipt_pdf_url(receipt_request: Dict[str, Any]):
    """
    獲取收據 PDF URL
    
    Args:
        receipt_request: 包含學生ID和收據項目資訊的請求
    """
    try:
        student_id = receipt_request.get("student_id")
        receipt_item = receipt_request.get("receipt_item")
        
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        if not receipt_item:
            raise HTTPException(status_code=400, detail="收據項目資訊不能為空")
        
        print(f"📄 API: 獲取收據 PDF URL for {student_id}")
        print(f"   收據項目: {receipt_item.get('receipt_name', '未知')}")
        
        # 使用收據服務獲取 PDF URL
        result = receipts_service.get_receipt_pdf_url(student_id, receipt_item)
        
        if not result["success"]:
            raise HTTPException(
                status_code=404,
                detail=result["message"]
            )
        
        print(f"✅ API: 成功獲取收據 PDF URL")
        
        return {
            "success": True,
            "message": result["message"],
            "data": {
                "pdf_url": result["pdf_url"],
                "pdf_filename": result.get("pdf_filename"),
                "receipt_name": result.get("receipt_name")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取收據 PDF URL 時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取收據 PDF URL 失敗: {str(e)}")

@router.post("/view")
async def view_receipt_pdf(receipt_request: Dict[str, Any]):
    """
    在新分頁中查看收據 PDF（類似 payments 的方式）
    
    Args:
        receipt_request: 包含學生ID和收據項目資訊的請求
    """
    try:
        student_id = receipt_request.get("student_id")
        receipt_item = receipt_request.get("receipt_item")
        
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        if not receipt_item:
            raise HTTPException(status_code=400, detail="收據項目資訊不能為空")
        
        print(f"👁️ API: 查看收據 PDF for {student_id}")
        print(f"   收據項目: {receipt_item.get('fee_name', '未知')}")
        
        # 獲取 PDF URL
        url_result = receipts_service.get_receipt_pdf_url(student_id, receipt_item)
        
        if not url_result["success"]:
            raise HTTPException(
                status_code=404,
                detail=url_result["message"]
            )
        
        pdf_url = url_result["pdf_url"]
        print(f"📄 PDF URL: {pdf_url}")
        
        # 返回可在新分頁開啟的 PDF URL
        return {
            "success": True,
            "message": "收據 PDF URL 已準備完成",
            "pdf_url": pdf_url,
            "pdf_filename": url_result.get("pdf_filename"),
            "title": f"收據 - {receipt_item.get('fee_name', '未知項目')}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 查看收據 PDF 時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查看收據 PDF 失敗: {str(e)}")

@router.post("/download")
async def download_receipt_pdf(receipt_request: Dict[str, Any]):
    """
    獲取收據 PDF URL（簡化版本，避免 session 問題）
    
    Args:
        receipt_request: 包含學生ID和收據項目資訊的請求
    """
    try:
        student_id = receipt_request.get("student_id")
        receipt_item = receipt_request.get("receipt_item")
        
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        if not receipt_item:
            raise HTTPException(status_code=400, detail="收據項目資訊不能為空")
        
        print(f"📥 API: 獲取收據 PDF URL for {student_id}")
        print(f"   收據項目: {receipt_item.get('fee_name', '未知')}")
        
        # 只獲取 PDF URL，不進行代理下載（避免重複 session 調用）
        url_result = receipts_service.get_receipt_pdf_url(student_id, receipt_item)
        
        if not url_result["success"]:
            raise HTTPException(
                status_code=404,
                detail=url_result["message"]
            )
        
        pdf_url = url_result["pdf_url"]
        print(f"📄 PDF URL: {pdf_url}")
        
        # 直接返回 PDF URL，讓前端處理下載
        return {
            "success": True,
            "message": "收據 PDF URL 已準備完成",
            "receipt_url": pdf_url,
            "pdf_filename": url_result.get("pdf_filename"),
            "title": f"收據 - {receipt_item.get('fee_name', '未知項目')}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取收據 PDF URL 時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"獲取收據 PDF URL 失敗: {str(e)}")
