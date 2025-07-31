from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from typing import Optional, Dict, Any
import requests
import io
from app.services.prove import prove_service
from app.services.session_manager import session_manager
import json

router = APIRouter()

@router.get("/pdf/{student_id}")
async def get_prove_pdf(student_id: str, pdf_path: str = Query(..., description="PDF 檔案路徑")):
    """
    代理獲取證明文件 PDF
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        if not pdf_path:
            raise HTTPException(status_code=400, detail="PDF 路徑不能為空")
        
        print(f"📄 API: 代理獲取學生 {student_id} 的 PDF: {pdf_path}")
        
        # 從 session 管理器獲取 session 資料
        session_info = session_manager.get_session(student_id)
        if not session_info:
            raise HTTPException(status_code=401, detail="未找到有效的 session，請重新登入")
        
        # 檢查 session 是否活躍
        if not session_info.get('is_active', True):
            raise HTTPException(status_code=401, detail="Session 已過期，請重新登入")
        
        # 獲取 session 資料中的 cookies
        session_data = session_info.get('session_data', {})
        cookies = {}
        
        if 'main_portal' in session_data:
            try:
                main_portal_data = json.loads(session_data['main_portal'])
                cookies = main_portal_data.get('cookies', {})
            except (json.JSONDecodeError, TypeError) as e:
                print(f"❌ 解析 main_portal 數據失敗: {e}")
                raise HTTPException(status_code=500, detail="Session 數據解析失敗")
        
        if not cookies:
            raise HTTPException(status_code=401, detail="無效的 session cookies")
        
        # 構建完整的 PDF URL
        # 如果 pdf_path 已經包含 ag_pro，則直接使用；否則添加 ag_pro 前綴
        if pdf_path.startswith('ag_pro/'):
            pdf_url = f"https://webap.nkust.edu.tw/nkust/{pdf_path}"
        else:
            pdf_url = f"https://webap.nkust.edu.tw/nkust/ag_pro/{pdf_path}"
        
        # 創建 requests session 並設置 cookies
        session = requests.Session()
        for cookie_name, cookie_value in cookies.items():
            session.cookies.set(
                cookie_name,
                cookie_value,
                domain='webap.nkust.edu.tw',
                path='/nkust'
            )
        
        # 設置真實瀏覽器 headers
        headers = {
            "Host": "webap.nkust.edu.tw",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.93 Safari/537.36",
            "Accept": "application/pdf,application/octet-stream,*/*",
            "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": "https://webap.nkust.edu.tw/nkust/ag_pro/ag225.jsp",
            "Connection": "keep-alive"
        }
        
        # 獲取 PDF 檔案
        print(f"   正在獲取 PDF: {pdf_url}")
        response = session.get(pdf_url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        
        if response.status_code == 200:
            print(f"✅ 成功獲取 PDF，大小: {len(response.content)} bytes")
            
            # 返回 PDF 檔案流
            return StreamingResponse(
                io.BytesIO(response.content),
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f"inline; filename=prove_{student_id}.pdf",
                    "Cache-Control": "no-cache",
                    "X-Frame-Options": "ALLOWALL"
                }
            )
        else:
            raise HTTPException(status_code=response.status_code, detail="無法獲取 PDF 檔案")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 網路請求錯誤: {str(e)}")
        raise HTTPException(status_code=502, detail=f"無法連接到學校伺服器: {str(e)}")
    except Exception as e:
        print(f"❌ 代理 PDF 時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"伺服器錯誤: {str(e)}")

@router.get("/current/{student_id}")
async def get_current_proves(student_id: str):
    """
    獲取當前學期證明文件申請記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📋 API: 獲取學生 {student_id} 的當前證明文件申請記錄")
        
        # 使用證明文件服務獲取申請記錄
        prove_result = prove_service.get_current_proves(student_id)
        
        if not prove_result:
            raise HTTPException(
                status_code=404, 
                detail="無法獲取證明文件申請記錄，請確認已登入且session有效"
            )
        
        applications = prove_result.get("applications", [])
        
        print(f"✅ API: 成功返回證明文件申請記錄，包含 {len(applications)} 筆申請")
        
        return {
            "success": True,
            "message": "成功獲取證明文件申請記錄",
            "data": {
                "applications": applications,
                "applications_count": prove_result.get("applications_count", 0),
                "available_types": prove_result.get("available_types", []),
                "semester_info": prove_result.get("semester_info", {}),
                "table_found": prove_result.get("table_found", False),
                "pdf_url": prove_result.get("pdf_url"),
                "extraction_time": prove_result.get("extraction_time"),
                "last_updated": prove_result.get("extraction_time")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取證明文件申請記錄時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服務器錯誤: {str(e)}")

@router.get("/semester/{student_id}")
async def get_semester_proves(
    student_id: str,
    academic_year: str = Query("113", description="學年度"),
    semester: str = Query("2", description="學期")
):
    """
    獲取指定學期證明文件申請記錄
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📋 API: 獲取學生 {student_id} 的 {academic_year} 學年第 {semester} 學期證明文件申請記錄")
        
        # 使用證明文件服務獲取申請記錄
        prove_result = prove_service.get_semester_proves(student_id, academic_year, semester)
        
        if not prove_result:
            raise HTTPException(
                status_code=404, 
                detail=f"無法獲取 {academic_year} 學年第 {semester} 學期證明文件申請記錄"
            )
        
        applications = prove_result.get("applications", [])
        
        print(f"✅ API: 成功返回 {academic_year} 學年第 {semester} 學期證明文件申請記錄，包含 {len(applications)} 筆申請")
        
        return {
            "success": True,
            "message": f"成功獲取 {academic_year} 學年第 {semester} 學期證明文件申請記錄",
            "data": {
                "applications": applications,
                "applications_count": prove_result.get("applications_count", 0),
                "available_types": prove_result.get("available_types", []),
                "semester_info": prove_result.get("semester_info", {}),
                "extraction_time": prove_result.get("extraction_time"),
                "last_updated": prove_result.get("last_updated")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取學期證明文件申請記錄時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服務器錯誤: {str(e)}")

@router.get("/summary/{student_id}")
async def get_prove_summary(
    student_id: str,
    academic_year: str = Query("113", description="學年度"),
    semester: str = Query("2", description="學期")
):
    """
    獲取證明文件申請記錄摘要
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📋 API: 獲取學生 {student_id} 的證明文件申請記錄摘要")
        
        # 使用證明文件服務獲取摘要
        summary_result = prove_service.get_prove_summary(student_id, academic_year, semester)
        
        if not summary_result["success"]:
            raise HTTPException(
                status_code=404, 
                detail="無法獲取證明文件申請記錄摘要"
            )
        
        parsed_info = summary_result.get("parsed_info", {})
        
        print(f"✅ API: 成功返回證明文件申請記錄摘要")
        
        return {
            "success": True,
            "message": "成功獲取證明文件申請記錄摘要",
            "data": {
                "student_info": {
                    "student_id": parsed_info.get("student_id"),
                    "student_name": parsed_info.get("student_name")
                },
                "applications_count": parsed_info.get("applications_count", 0),
                "available_types": parsed_info.get("available_types", []),
                "table_found": parsed_info.get("table_found", False),
                "query_time": summary_result.get("query_time"),
                "raw_html_length": len(summary_result.get("raw_html", ""))
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取證明文件申請記錄摘要時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服務器錯誤: {str(e)}")

@router.get("/types/{student_id}")
async def get_available_prove_types(student_id: str):
    """
    獲取可申請的證明文件類型
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📋 API: 獲取學生 {student_id} 的可申請證明文件類型")
        
        # 使用證明文件服務獲取可用類型
        prove_result = prove_service.get_current_proves(student_id)
        
        if not prove_result:
            raise HTTPException(
                status_code=404, 
                detail="無法獲取證明文件類型資訊"
            )
        
        available_types = prove_result.get("available_types", [])
        
        print(f"✅ API: 成功返回 {len(available_types)} 種可申請證明文件類型")
        
        return {
            "success": True,
            "message": "成功獲取可申請證明文件類型",
            "data": {
                "available_types": available_types,
                "types_count": len(available_types),
                "student_info": prove_result.get("semester_info", {})
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取證明文件類型時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服務器錯誤: {str(e)}")

@router.get("/applications/{student_id}")
async def get_prove_applications(
    student_id: str,
    status_filter: Optional[str] = Query(None, description="狀態篩選"),
    type_filter: Optional[str] = Query(None, description="類型篩選")
):
    """
    獲取證明文件申請記錄（支援篩選）
    """
    try:
        if not student_id:
            raise HTTPException(status_code=400, detail="學生ID不能為空")
        
        print(f"📋 API: 獲取學生 {student_id} 的證明文件申請記錄（篩選條件: 狀態={status_filter}, 類型={type_filter}）")
        
        # 使用證明文件服務獲取申請記錄
        prove_result = prove_service.get_current_proves(student_id)
        
        if not prove_result:
            raise HTTPException(
                status_code=404, 
                detail="無法獲取證明文件申請記錄"
            )
        
        applications = prove_result.get("applications", [])
        
        # 應用篩選條件
        filtered_applications = applications
        
        if status_filter:
            filtered_applications = [
                app for app in filtered_applications 
                if app.get("status", "").lower() == status_filter.lower()
            ]
        
        if type_filter:
            filtered_applications = [
                app for app in filtered_applications 
                if type_filter.lower() in app.get("prove_type", "").lower()
            ]
        
        print(f"✅ API: 成功返回證明文件申請記錄，篩選後包含 {len(filtered_applications)} 筆申請")
        
        return {
            "success": True,
            "message": "成功獲取證明文件申請記錄",
            "data": {
                "applications": filtered_applications,
                "filtered_count": len(filtered_applications),
                "total_count": len(applications),
                "filters": {
                    "status": status_filter,
                    "type": type_filter
                },
                "available_types": prove_result.get("available_types", []),
                "extraction_time": prove_result.get("extraction_time")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ API: 獲取證明文件申請記錄時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服務器錯誤: {str(e)}")
