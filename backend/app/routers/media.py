from fastapi import APIRouter, HTTPException, status, Response
from fastapi.responses import StreamingResponse
import requests
import io
from app.services.session_manager import session_manager
from app.services.student_info_crawler import student_info_crawler

router = APIRouter()

@router.get("/photo/{student_id}")
async def get_student_photo(student_id: str):
    """
    照片代理服務 - 解決跨域和認證問題
    後端代為獲取校務系統的照片並返回給前端
    """
    try:
        # 檢查是否有有效的session
        session_data = session_manager.get_session_data(student_id)
        if not session_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="需要先登入才能獲取照片"
            )
        
        # 從快取或重新爬取獲取照片URL
        photo_url = await _get_photo_url(student_id)
        if not photo_url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到個人照片"
            )
        
        # 使用session代為請求照片
        photo_response = await _fetch_photo_with_session(photo_url, session_data)
        if not photo_response:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="照片載入失敗"
            )
        
        # 返回圖片流
        return StreamingResponse(
            io.BytesIO(photo_response.content),
            media_type=photo_response.headers.get("content-type", "image/jpeg"),
            headers={
                "Cache-Control": "max-age=3600",  # 快取1小時
                "Student-ID": student_id  # 添加學號標識
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 照片代理服務錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="照片服務暫時不可用"
        )

async def _get_photo_url(student_id: str) -> str:
    """獲取照片URL"""
    try:
        # 先嘗試從Redis快取獲取
        from app.core.database import redis_client
        import json
        
        photo_cache_key = f"photo_url:{student_id}"
        cached_url = redis_client.get(photo_cache_key)
        
        if cached_url:
            photo_url = json.loads(cached_url)
            print(f"✅ 從快取獲取照片URL: {photo_url}")
            return photo_url
        
        # 如果快取中沒有，返回None（需要重新爬取）
        print(f"⚠️ 學號 {student_id} 的照片URL不在快取中")
        return None
        
    except Exception as e:
        print(f"❌ 獲取照片URL錯誤: {e}")
        return None

async def _fetch_photo_with_session(photo_url: str, session_data: dict) -> requests.Response:
    """使用session獲取照片"""
    try:
        session = requests.Session()
        
        # 設置認證cookies和headers
        if "main_portal" in session_data:
            # 如果有主系統的session數據
            main_session = session_data["main_portal"]
            if isinstance(main_session, dict) and "cookies" in main_session:
                session.cookies.update(main_session["cookies"])
        
        # 設置適當的headers避免防盜鏈
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://stdsys.nkust.edu.tw/",
            "Accept": "image/webp,image/apng,image/*,*/*;q=0.8"
        }
        
        response = session.get(photo_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # 驗證回應是否為圖片
        content_type = response.headers.get("content-type", "")
        if not content_type.startswith("image/"):
            print(f"⚠️ 回應不是圖片格式: {content_type}")
            return None
        
        print(f"✅ 成功獲取照片，大小: {len(response.content)} bytes")
        return response
        
    except Exception as e:
        print(f"❌ 獲取照片失敗: {e}")
        return None

@router.post("/refresh-photo/{student_id}")
async def refresh_student_photo(student_id: str, password: str):
    """
    重新爬取並快取照片URL
    """
    try:
        # 使用爬蟲重新獲取學生資訊（包含照片URL）
        student_info_result = student_info_crawler.get_student_info(student_id, password)
        
        if not student_info_result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="無法獲取學生資訊"
            )
        
        basic_info = student_info_result.get('basic_info', {})
        photo_url = basic_info.get('個人照片')
        
        if not photo_url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到個人照片"
            )
        
        # 快取照片URL
        from app.core.database import redis_client
        from app.core.config import settings
        import json
        
        photo_cache_key = f"photo_url:{student_id}"
        redis_client.set(photo_cache_key, json.dumps(photo_url), ex=settings.session_timeout)
        
        return {
            "message": "照片URL已更新",
            "photo_url": photo_url,
            "proxy_url": f"/api/media/photo/{student_id}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 重新整理照片錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="照片重新整理服務暫時不可用"
        )
