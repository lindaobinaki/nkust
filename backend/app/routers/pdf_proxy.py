#!/usr/bin/env python3
"""
PDF 代理端點 - 解決 iframe 跨域問題
"""

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import StreamingResponse
import requests
import io
from typing import Dict, Any

from ..services.payments import payments_service

router = APIRouter(tags=["pdf_proxy"])


@router.get("/pdf_proxy/{student_id}")
async def get_pdf_proxy(student_id: str, file_name: str):
    """
    PDF 代理端點 - 通過後端代理 PDF 內容以解決 iframe 跨域問題
    
    Args:
        student_id: 學生ID
        file_name: PDF 檔案名稱
    """
    try:
        print(f"🔗 PDF 代理請求: {student_id}, 檔案: {file_name}")
        
        # 構建 PDF URL
        pdf_url = f"https://webap.nkust.edu.tw/nkust/ay_pro/show.jsp?file={file_name}"
        
        # 從 session_manager 獲取 session
        from ..services.session_manager import session_manager
        import json
        
        session_info = session_manager.get_session(student_id)
        if not session_info:
            raise HTTPException(status_code=401, detail="Session 已過期，請重新登入")
        
        # 獲取 session cookies
        session_data = session_info.get('session_data', {})
        if 'main_portal' not in session_data:
            raise HTTPException(status_code=401, detail="Session 數據不完整")
        
        main_portal_data = json.loads(session_data['main_portal'])
        cookies = main_portal_data.get('cookies', {})
        
        # 創建 requests session
        session = requests.Session()
        for cookie_name, cookie_value in cookies.items():
            session.cookies.set(
                cookie_name,
                cookie_value,
                domain='webap.nkust.edu.tw',
                path='/nkust'
            )
        
        # 請求 PDF 內容
        print(f"📥 代理請求 PDF: {pdf_url}")
        
        pdf_response = session.get(
            pdf_url,
            verify=False,
            timeout=30,
            stream=True
        )
        
        if pdf_response.status_code == 200:
            # 檢查內容類型
            content_type = pdf_response.headers.get('Content-Type', 'application/pdf')
            
            print(f"✅ PDF 代理成功，Content-Type: {content_type}")
            
            # 設置適當的 headers 以支持 iframe
            headers = {
                "Content-Type": content_type,
                "Content-Disposition": f"inline; filename={file_name}",
                "X-Frame-Options": "SAMEORIGIN",  # 允許同源 iframe
                "Content-Security-Policy": "frame-ancestors 'self' http://localhost:3000 http://localhost:8000",
                "Access-Control-Allow-Origin": "*",
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
            
            # 創建流式回應
            def generate():
                for chunk in pdf_response.iter_content(chunk_size=8192):
                    if chunk:
                        yield chunk
            
            return StreamingResponse(
                generate(),
                status_code=200,
                headers=headers,
                media_type=content_type
            )
        else:
            print(f"❌ PDF 請求失敗: {pdf_response.status_code}")
            raise HTTPException(
                status_code=pdf_response.status_code,
                detail=f"無法獲取 PDF 內容: HTTP {pdf_response.status_code}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ PDF 代理錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"PDF 代理失敗: {str(e)}")


@router.post("/get_pdf_proxy_url")
async def get_pdf_proxy_url(request_data: Dict[str, Any]):
    """
    獲取 PDF 代理 URL
    
    Args:
        request_data: 包含 student_id 和 payment_item 的請求數據
    """
    try:
        student_id = request_data.get("student_id")
        payment_item = request_data.get("payment_item")
        
        if not student_id or not payment_item:
            raise HTTPException(status_code=400, detail="student_id 和 payment_item 不能為空")
        
        print(f"📄 生成 PDF 代理 URL for {student_id}")
        
        # 使用現有的 PDF URL 服務獲取檔案名稱
        pdf_result = payments_service.get_payment_pdf_url(student_id, payment_item)
        
        if not pdf_result.get("success"):
            raise HTTPException(status_code=404, detail=pdf_result.get("message", "無法獲取 PDF"))
        
        pdf_filename = pdf_result.get("pdf_filename")
        if not pdf_filename:
            raise HTTPException(status_code=500, detail="無法獲取 PDF 檔案名稱")
        
        # 生成代理 URL
        proxy_url = f"http://localhost:8000/api/pdf_proxy/{student_id}?file_name={pdf_filename}"
        
        return {
            "success": True,
            "message": "成功生成 PDF 代理 URL",
            "proxy_url": proxy_url,
            "original_url": pdf_result.get("pdf_url"),
            "pdf_filename": pdf_filename,
            "fee_name": pdf_result.get("fee_name")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 生成 PDF 代理 URL 失敗: {str(e)}")
        raise HTTPException(status_code=500, detail=f"生成代理 URL 失敗: {str(e)}")
