#!/usr/bin/env python3
"""
繳費查詢路由 - 完全基於 receipts.py 重寫
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import json
import traceback
from datetime import datetime

from ..services.payments import payments_service
from ..services.session_manager import session_manager

router = APIRouter()

@router.get("/current/{student_id}")
async def get_current_payments(student_id: str):
    """
    獲取當前學期繳費記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"💳 API: 獲取學生 {student_id} 的當前繳費記錄")
        
        # 使用繳費服務獲取繳費記錄
        payment_result = payments_service.get_payment_summary(student_id)
        
        if not payment_result or not payment_result.get("success"):
            print(f"⚠️ 無法獲取學生 {student_id} 的繳費記錄")
            raise HTTPException(
                status_code=404,
                detail="無法獲取繳費記錄，請確認已登入且session有效"
            )
        
        parsed_info = payment_result.get("parsed_info", {})
        payment_items = parsed_info.get("payment_items", [])
        
        print(f"🔍 DEBUG: parsed_info keys: {list(parsed_info.keys())}")
        print(f"🔍 DEBUG: payment_items type: {type(payment_items)}, length: {len(payment_items)}")
        if payment_items:
            print(f"🔍 DEBUG: first payment_item keys: {list(payment_items[0].keys()) if payment_items else 'N/A'}")
        
        print(f"✅ API: 成功返回繳費記錄，包含 {len(payment_items)} 筆繳費")
        
        return {
            "success": True,
            "message": "成功獲取繳費記錄",
            "data": {
                "student_id": student_id,
                "student_name": parsed_info.get("student_name", ""),
                "semester_info": {
                    "academic_year": parsed_info.get("academic_year", ""),
                    "semester": parsed_info.get("semester", ""),
                    "student_name": parsed_info.get("student_name", "")
                },
                "payment_items": payment_items,
                "payment_items_count": len(payment_items),
                "total_amount": parsed_info.get("total_amount", 0),
                "paid_amount": parsed_info.get("paid_amount", 0),
                "unpaid_amount": parsed_info.get("unpaid_amount", 0),
                "payment_status": parsed_info.get("payment_status", ""),
                "payment_table_found": len(payment_items) > 0,
                "extraction_time": payment_result.get("query_time", ""),
                "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取當前繳費記錄時發生錯誤: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"系統錯誤: {str(e)}")

@router.get("/semester/{student_id}")
async def get_semester_payments(
    student_id: str,
    academic_year: Optional[str] = None,
    semester: Optional[str] = None
):
    """
    獲取指定學期繳費記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"💳 API: 獲取學生 {student_id} 的學期繳費記錄 (學年: {academic_year}, 學期: {semester})")
        
        # 使用繳費服務獲取繳費記錄
        payment_result = payments_service.get_payment_summary(
            student_id=student_id,
            academic_year=academic_year,
            semester=semester
        )
        
        if not payment_result or not payment_result.get("success"):
            print(f"⚠️ 無法獲取學生 {student_id} 的學期繳費記錄")
            raise HTTPException(
                status_code=404,
                detail="無法獲取學期繳費記錄，請確認已登入且session有效"
            )
        
        parsed_info = payment_result.get("parsed_info", {})
        payment_items = parsed_info.get("payment_items", [])
        
        print(f"✅ API: 成功返回學期繳費記錄，包含 {len(payment_items)} 筆繳費")
        
        return {
            "success": True,
            "message": "成功獲取學期繳費記錄",
            "data": {
                "student_id": student_id,
                "student_name": parsed_info.get("student_name", ""),
                "semester_info": {
                    "academic_year": academic_year or parsed_info.get("academic_year", ""),
                    "semester": semester or parsed_info.get("semester", ""),
                    "student_name": parsed_info.get("student_name", "")
                },
                "payment_items": payment_items,
                "payment_items_count": len(payment_items),
                "total_amount": parsed_info.get("total_amount", 0),
                "paid_amount": parsed_info.get("paid_amount", 0),
                "unpaid_amount": parsed_info.get("unpaid_amount", 0),
                "payment_status": parsed_info.get("payment_status", ""),
                "payment_table_found": len(payment_items) > 0,
                "extraction_time": payment_result.get("query_time", ""),
                "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取學期繳費記錄時發生錯誤: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"系統錯誤: {str(e)}")

@router.get("/summary/{student_id}")
async def get_payment_summary(student_id: str):
    """
    獲取繳費摘要
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"� API: 獲取學生 {student_id} 的繳費摘要")
        
        # 使用繳費服務獲取繳費摘要
        payment_result = payments_service.get_payment_summary(student_id)
        
        if not payment_result or not payment_result.get("success"):
            print(f"⚠️ 無法獲取學生 {student_id} 的繳費摘要")
            raise HTTPException(
                status_code=404,
                detail="無法獲取繳費摘要，請確認已登入且session有效"
            )
        
        parsed_info = payment_result.get("parsed_info", {})
        payment_items = parsed_info.get("payment_items", [])
        
        # 計算摘要統計
        total_count = len(payment_items)
        unpaid_count = len([item for item in payment_items if item.get("status") and "未繳" in item.get("status", "")])
        paid_count = total_count - unpaid_count
        total_paid_amount = parsed_info.get("paid_amount", 0)
        
        print(f"✅ API: 成功返回繳費摘要，共 {total_count} 筆繳費記錄")
        
        return {
            "success": True,
            "message": "成功獲取繳費摘要",
            "data": {
                "total_count": total_count,
                "paid_count": paid_count,
                "unpaid_count": unpaid_count,
                "total_paid_amount": total_paid_amount,
                "payment_status": parsed_info.get("payment_status", ""),
                "academic_year": parsed_info.get("academic_year", ""),
                "semester": parsed_info.get("semester", ""),
                "extraction_time": payment_result.get("query_time", ""),
                "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取繳費摘要時發生錯誤: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"系統錯誤: {str(e)}")

@router.post("/get_url")
async def get_payment_url(request: dict):
    """
    獲取繳費 PDF URL
    """
    try:
        student_id = request.get("student_id")
        payment_item = request.get("payment_item")
        
        if not student_id:
            raise HTTPException(status_code=400, detail="缺少學生ID")
        
        if not payment_item:
            raise HTTPException(status_code=400, detail="缺少繳費項目資訊")
        
        print(f"💳 API: 獲取繳費 PDF URL - 學生: {student_id}")
        print(f"💳 繳費項目: {payment_item.get('fee_name', '未知')}")
        
        # 使用繳費服務獲取 PDF URL
        result = payments_service.get_payment_pdf_url(
            student_id=student_id,
            payment_item=payment_item
        )
        
        if not result.get("success"):
            print(f"❌ 獲取繳費 PDF URL 失敗: {result.get('message')}")
            return {
                "success": False,
                "message": result.get("message", "獲取繳費 PDF URL 失敗")
            }
        
        print(f"✅ API: 成功獲取繳費 PDF URL")
        
        return {
            "success": True,
            "message": result.get("message", "成功獲取繳費 PDF URL"),
            "pdf_url": result.get("pdf_url"),
            "pdf_filename": result.get("pdf_filename"),
            "fee_name": result.get("fee_name", payment_item.get('fee_name', '繳費單'))
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取繳費 PDF URL 時發生錯誤: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"系統錯誤: {str(e)}")

@router.post("/view")
async def view_payment_pdf(request: dict):
    """
    查看繳費 PDF
    """
    try:
        student_id = request.get("student_id")
        payment_item = request.get("payment_item")
        
        if not student_id:
            raise HTTPException(status_code=400, detail="缺少學生ID")
        
        if not payment_item:
            raise HTTPException(status_code=400, detail="缺少繳費項目資訊")
        
        print(f"💳 API: 查看繳費 PDF - 學生: {student_id}")
        print(f"💳 繳費項目: {payment_item.get('fee_name', '未知')}")
        
        # 使用繳費服務獲取 PDF URL
        result = payments_service.get_payment_pdf_url(
            student_id=student_id,
            payment_item=payment_item
        )
        
        if not result.get("success"):
            print(f"❌ 查看繳費 PDF 失敗: {result.get('message')}")
            return {
                "success": False,
                "message": result.get("message", "查看繳費 PDF 失敗")
            }
        
        print(f"✅ API: 成功獲取繳費 PDF 查看 URL")
        
        return {
            "success": True,
            "message": result.get("message", "成功獲取繳費 PDF"),
            "pdf_url": result.get("pdf_url"),
            "pdf_filename": result.get("pdf_filename"),
            "title": result.get("fee_name", payment_item.get('fee_name', '繳費單'))
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 查看繳費 PDF 時發生錯誤: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"系統錯誤: {str(e)}")

@router.post("/download")
async def download_payment_pdf(request: dict):
    """
    下載繳費 PDF
    """
    try:
        student_id = request.get("student_id")
        payment_item = request.get("payment_item")
        
        if not student_id:
            raise HTTPException(status_code=400, detail="缺少學生ID")
        
        if not payment_item:
            raise HTTPException(status_code=400, detail="缺少繳費項目資訊")
        
        print(f"💳 API: 下載繳費 PDF - 學生: {student_id}")
        print(f"💳 繳費項目: {payment_item.get('fee_name', '未知')}")
        
        # 使用繳費服務獲取 PDF URL
        result = payments_service.get_payment_pdf_url(
            student_id=student_id,
            payment_item=payment_item
        )
        
        if not result.get("success"):
            print(f"❌ 下載繳費 PDF 失敗: {result.get('message')}")
            return {
                "success": False,
                "message": result.get("message", "下載繳費 PDF 失敗")
            }
        
        print(f"✅ API: 成功獲取繳費 PDF 下載 URL")
        
        return {
            "success": True,
            "message": result.get("message", "成功獲取繳費 PDF 下載連結"),
            "download_url": result.get("pdf_url"),
            "pdf_filename": result.get("pdf_filename"),
            "fee_name": result.get("fee_name", payment_item.get('fee_name', '繳費單'))
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 下載繳費 PDF 時發生錯誤: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"系統錯誤: {str(e)}")
