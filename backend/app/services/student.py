import json
from typing import Optional, Dict, Any
from app.models.student import StudentData, StudentInfo, Schedule, Transcript
from app.services.school_portal import school_portal_service
from app.services.session_manager import session_manager
from app.core.database import redis_client
from app.core.config import settings

class StudentService:
    def __init__(self):
        self.cache_prefix = "student_data"
        self.session_prefix = "session"
    
    async def authenticate_and_get_data(self, student_id: str, password: str) -> Optional[StudentData]:
        """驗證學生並取得所有資料"""
        try:
            # **重要修正**: 登入前先清除該學號的所有快取，避免資料污染
            print(f"🔄 登入前清除學號 {student_id} 的所有快取資料...")
            self._clear_cached_data(student_id)
            
            # 檢查是否有有效的session
            existing_session = session_manager.get_session_data(student_id)
            if existing_session:
                print(f"✅ 找到現有有效session: {student_id}")
                # 驗證並刷新session
                if session_manager.validate_and_refresh_session(student_id):
                    # 檢查快取
                    cached_data = self._get_cached_data(student_id)
                    if cached_data:
                        return cached_data
                else:
                    print(f"⚠️ 現有session已失效，將重新登入: {student_id}")
                    session_manager.remove_session(student_id)
            
            # 登入校務系統 (兩個系統都嘗試登入)
            session_tokens = await school_portal_service.login(student_id, password)
            if not session_tokens:
                return None
                
            # 使用新的session管理器儲存session
            if isinstance(session_tokens, str):
                # 解析JSON格式的session tokens
                try:
                    session_data = json.loads(session_tokens)
                    session_manager.store_session(student_id, session_data, "dual")
                except json.JSONDecodeError:
                    # 舊格式，作為主系統session處理
                    session_data = {"main_portal": session_tokens}
                    session_manager.store_session(student_id, session_data, "main")
            else:        
                # 已經是字典格式
                session_manager.store_session(student_id, session_tokens, "dual")

            # 嘗試從 stdsys 系統提取真實的用戶資訊
            try:
                from app.services.student_info_crawler import student_info_crawler
                # 注意：原始的 student_info_crawler.get_student_info 是同步函數
                # 如果您的爬蟲是異步的，這裡需要相應調整 (例如使用 await)
                student_info_result = student_info_crawler.get_student_info(student_id, password)
                
                from app.models.student import StudentInfo # 確保 StudentInfo 已匯入
                if student_info_result and isinstance(student_info_result, dict):
                    basic_info = student_info_result.get('basic_info', {})
                    student_info = StudentInfo(
                        student_id=student_id,
                        name=basic_info.get('姓名', '待更新'),
                        department=basic_info.get('科系', '待更新'),
                        grade=basic_info.get('grade', '待更新'), # 確保 grade 欄位存在
                        class_name=basic_info.get('班級', '待更新')
                    )
                    # 快取額外的用戶資訊 (例如學期資訊)
                    self._cache_extra_info(student_id, student_info_result) 
                else:
                    print(f"ℹ️ 未能從爬蟲獲取詳細學生資訊，或資訊格式不符。使用預設值。")
                    student_info = StudentInfo(
                        student_id=student_id, name="學生", department="待取得", grade="待取得", class_name="待取得"
                    )
            except ImportError:
                print(f"⚠️ Student Info Crawler 模組 (student_info_crawler.py) 未找到或無法匯入。將使用基本資訊。")
                student_info = StudentInfo(student_id=student_id, name="學生", department="待取得", grade="待取得", class_name="待取得")
            except Exception as e_crawl:
                print(f"爬取學生詳細資訊時發生錯誤: {e_crawl}。將使用基本資訊。")
                student_info = StudentInfo(student_id=student_id, name="學生", department="待取得", grade="待取得", class_name="待取得")
            
            student_data = StudentData(
                student_info=student_info,
                schedule=None,
                transcript=None
            )
                  # 快取資料
            self._cache_student_data(student_id, student_data)
            return student_data
            
        except Exception as e:
            print(f"建立學生資料錯誤: {e}")
            return None
    
    async def get_student_info(self, student_id: str) -> Optional[StudentInfo]:
        """取得學生基本資料"""
        try:
            # 先檢查快取中是否有資料
            cached_data = self._get_cached_data(student_id)
            if cached_data and cached_data.student_info:
                print(f"✅ 從快取獲取學生 {student_id} 的基本資料")
                return cached_data.student_info
            
            # 檢查session是否存在
            session_data = session_manager.get_session_data(student_id)
            if not session_data:
                print(f"❌ 學生 {student_id} 的session不存在")
                return None
            
            # 驗證session有效性
            if not session_manager.validate_and_refresh_session(student_id):
                print(f"❌ 學生 {student_id} 的session已過期")
                return None
            
            # 嘗試從課表中提取學生姓名（因為課表API能正常工作）
            try:
                from app.services.schedule import schedule_service
                schedule_summary = schedule_service.get_schedule_summary(student_id)
                
                if schedule_summary and schedule_summary.get('parsed_info', {}).get('student_name'):
                    student_name = schedule_summary['parsed_info']['student_name']
                    print(f"✅ 從課表中獲取到學生姓名: {student_name}")
                    
                    # 創建基本的學生資料
                    student_info = StudentInfo(
                        student_id=student_id,
                        name=student_name,
                        department="待獲取",
                        grade="待獲取", 
                        class_name="待獲取"
                    )
                    
                    # 嘗試獲取額外資訊
                    extra_info = self.get_extra_info(student_id)
                    if extra_info:
                        print(f"✅ 獲取到額外學期資訊")
                        # 可以在這裡設置更多資訊，如果需要的話
                    
                    return student_info
                    
            except Exception as e:
                print(f"⚠️ 從課表提取學生資訊失敗: {e}")
            
            # 如果從課表獲取失敗，返回基本資料
            print(f"⚠️ 無法獲取詳細學生資料，返回基本資訊")
            return StudentInfo(
                student_id=student_id,
                name="學生",
                department="待獲取",
                grade="待獲取",
                class_name="待獲取"
            )
            
        except Exception as e:
            print(f"❌ 獲取學生基本資料錯誤: {e}")
            return None
    
    async def get_schedule(self, student_id: str) -> Optional[Schedule]:
        """取得課表"""
        session_data = session_manager.get_session_data(student_id)
        if not session_data:
            return None
        
        # 驗證session有效性
        if not session_manager.validate_and_refresh_session(student_id):
            return None
        
        return await school_portal_service.get_schedule(session_data)
    
    async def get_transcript(self, student_id: str) -> Optional[Transcript]:
        """取得成績單"""
        session_data = session_manager.get_session_data(student_id)
        if not session_data:
            return None
        
        # 驗證session有效性
        if not session_manager.validate_and_refresh_session(student_id):
            return None
        
        return await school_portal_service.get_transcript(session_data)
    
    def logout(self, student_id: str):
        """登出學生"""
        try:
            # 清除session
            session_manager.remove_session(student_id)
            
            # 清除快取
            self._clear_cached_data(student_id)
            
            print(f"✅ 學生 {student_id} 登出成功")
        except Exception as e:
            print(f"❌ 登出錯誤: {str(e)}")
    
    def get_session_status(self, student_id: str) -> Dict[str, Any]:
        """獲取session狀態"""
        try:
            session_data = session_manager.get_session_data(student_id)
            
            if not session_data:
                return {"status": "not_found", "message": "未找到登入狀態"}
            
            is_valid = session_manager.validate_and_refresh_session(student_id)
            
            if is_valid:
                return {
                    "status": "active",
                    "message": "登入狀態有效",
                    "session_type": session_data.get("session_type", "unknown"),
                    "last_refresh": session_data.get("last_refresh")
                }
            else:
                return {"status": "inactive", "message": "登入狀態已過期"}
        except Exception as e:
            print(f"❌ 獲取session狀態錯誤: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    def refresh_session(self, student_id: str) -> bool:
        """手動刷新session"""
        try:
            return session_manager.validate_and_refresh_session(student_id)
        except Exception as e:
            print(f"❌ 刷新session錯誤: {str(e)}")
            return False
    
    def get_session_stats(self) -> Dict[str, Any]:
        """獲取session統計資訊"""
        try:
            all_keys = redis_client.keys(f"{session_manager.session_prefix}:*")
            total_sessions = len(all_keys)
            
            active_sessions = []
            for key in all_keys:
                try:
                    session_data = json.loads(redis_client.get(key))
                    if session_data:
                        active_sessions.append(key.split(":")[-1])
                except Exception:
                    continue
            
            return {
                "total_sessions": total_sessions,
                "active_sessions": len(active_sessions),
                "session_keys": active_sessions[:10]  # 只返回前10個
            }
        except Exception as e:
            print(f"❌ 獲取session統計錯誤: {str(e)}")
            return {"error": str(e)}
    
    def cleanup_expired_sessions(self) -> Dict[str, Any]:
        """清理過期的session和快取"""
        try:
            # 獲取所有session keys
            session_keys = redis_client.keys(f"{session_manager.session_prefix}:*")
            cache_keys = redis_client.keys(f"{self.cache_prefix}:*")
            
            active_sessions = []
            cache_cleaned_count = 0
            
            # 檢查並清理過期的session
            for key in session_keys:
                try:
                    session_data = json.loads(redis_client.get(key))
                    if session_data:
                        active_sessions.append(key)
                except Exception:
                    continue
            
            # 清理不對應的快取
            for cache_key in cache_keys:
                try:
                    student_id = cache_key.split(":")[-1]
                    session_key = f"{session_manager.session_prefix}:{student_id}"
                    
                    if session_key not in [key.decode() if isinstance(key, bytes) else key for key in active_sessions]:
                        redis_client.delete(cache_key)
                        cache_cleaned_count += 1
                except Exception:
                    continue
            
            return {
                "active_sessions": len(active_sessions),
                "cache_cleaned": cache_cleaned_count
            }
              
        except Exception as e:
            print(f"❌ 清理過期session時發生錯誤: {str(e)}")
            return {"error": str(e)}

    def get_extra_info(self, student_id: str) -> Optional[Dict[str, Any]]:
        """獲取額外的學期資訊"""
        try:
            extra_info_key = f"extra_info:{student_id}"
            extra_json = redis_client.get(extra_info_key)
            if extra_json:
                return json.loads(extra_json)
        except Exception as e:
            print(f"讀取額外資訊錯誤: {e}")
        return None

    def _get_cached_data(self, student_id: str) -> Optional[StudentData]:
        """從快取獲取學生資料"""
        try:
            cache_key = f"{self.cache_prefix}:{student_id}"
            cached_json = redis_client.get(cache_key)
            if cached_json:
                cached_data = json.loads(cached_json)
                return StudentData(**cached_data)
        except Exception as e:
            print(f"讀取快取錯誤: {e}")
        return None
    
    def _cache_student_data(self, student_id: str, student_data: StudentData):
        """快取學生資料"""
        try:
            cache_key = f"{self.cache_prefix}:{student_id}"
            data_dict = student_data.dict()
            data_json = json.dumps(data_dict)
            redis_client.set(cache_key, data_json, ex=settings.session_timeout)
            print(f"✅ 已快取學生 {student_id} 的資料")
        except Exception as e:
            print(f"快取資料錯誤: {e}")
    
    def _clear_cached_data(self, student_id: str):
        """清除快取的學生資料 - 強化版，確保清除所有相關快取"""
        try:
            # 清除主要的學生資料快取
            cache_key = f"{self.cache_prefix}:{student_id}"
            extra_info_key = f"extra_info:{student_id}"
            
            # 清除可能的照片相關快取
            photo_cache_key = f"photo_cache:{student_id}"
            session_cache_key = f"session_cache:{student_id}"
            
            # 批量刪除所有相關的快取鍵
            keys_to_delete = [cache_key, extra_info_key, photo_cache_key, session_cache_key]
            redis_client.delete(*keys_to_delete)
            
            print(f"✅ 已清除學生 {student_id} 的所有快取資料 (包含照片快取)")
        except Exception as e:
            print(f"清除快取錯誤: {e}")

    def _cache_extra_info(self, student_id: str, student_info_result: Dict[str, Any]):
        """快取額外的學期資訊"""
        try:
            extra_info_key = f"extra_info:{student_id}"
            extra_data = {
                "academic_year": student_info_result.get('academic_year'),
                "semester_number": student_info_result.get('semester_number'),
                "full_semester_year": student_info_result.get('full_semester_year'),
                "semester": student_info_result.get('semester'),
                "extraction_source": student_info_result.get('extraction_source', 'unknown_crawler')
            }
            extra_json = json.dumps(extra_data)
            redis_client.set(extra_info_key, extra_json, ex=settings.session_timeout)
            print(f"✅ 已快取學生 {student_id} 的額外學期資訊")
        except Exception as e:
            print(f"快取額外資訊錯誤: {e}")


student_service = StudentService()
