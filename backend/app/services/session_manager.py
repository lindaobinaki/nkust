import json
import time
import threading
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from app.core.database import redis_client
from app.core.config import settings

class SessionManager:
    """Session管理器 - 負責管理和維護用戶session的持久性"""
    
    def __init__(self):
        self.session_prefix = "nkust_session"
        self.session_metadata_prefix = "nkust_session_meta"
        self.lock = threading.RLock()
        self.refresh_interval = 1800  # 30分鐘檢查一次session有效性（減少頻率）
        self.session_timeout = settings.session_timeout or 3600  # 預設1小時
        self.max_refresh_attempts = 3
        
        # 暫時停用背景維護任務以進行測試
        self._start_session_maintenance()
    
    def store_session(self, student_id: str, session_data: Dict[str, Any], session_type: str = "dual") -> bool:
        """
        存儲session數據（會先清除舊的session資料）
        
        Args:
            student_id: 學號
            session_data: session數據 (包含cookies, headers等)
            session_type: session類型 ("main", "mobile", "dual")
        """
        try:
            with self.lock:
                session_key = f"{self.session_prefix}:{student_id}"
                metadata_key = f"{self.session_metadata_prefix}:{student_id}"
                
                # 🔄 檢查並清除舊的 session 資料
                existing_session = redis_client.get(session_key)
                if existing_session:
                    print(f"🗑️ 發現舊的 session，正在清除: {student_id}")
                    try:
                        old_session_info = json.loads(existing_session)
                        old_created_at = old_session_info.get('created_at', 'N/A')
                        print(f"   舊 session 建立時間: {old_created_at}")
                        
                        # 清除舊的 session 和 metadata
                        redis_client.delete(session_key)
                        redis_client.delete(metadata_key)
                        print(f"✅ 已清除舊的 session 資料: {student_id}")
                    except Exception as cleanup_error:
                        print(f"⚠️ 清除舊 session 時發生錯誤: {cleanup_error}")
                        # 即使清除失敗，仍繼續存儲新 session
                
                # 準備新的 session 數據
                session_info = {
                    "student_id": student_id,
                    "session_data": session_data,
                    "session_type": session_type,
                    "created_at": datetime.now().isoformat(),
                    "last_validated": datetime.now().isoformat(),
                    "validation_count": 0,
                    "refresh_attempts": 0,
                    "is_active": True
                }
                
                # 存儲到Redis
                session_json = json.dumps(session_info, ensure_ascii=False)
                redis_client.set(session_key, session_json, ex=self.session_timeout)
                
                # 存儲metadata用於管理
                metadata = {
                    "student_id": student_id,
                    "created_at": datetime.now().isoformat(),
                    "expires_at": (datetime.now() + timedelta(seconds=self.session_timeout)).isoformat(),
                    "session_type": session_type,
                    "last_activity": datetime.now().isoformat()
                }
                redis_client.set(metadata_key, json.dumps(metadata), ex=self.session_timeout + 60)
                
                print(f"✅ 新 Session 已存儲: {student_id} (類型: {session_type})")
                print(f"   建立時間: {session_info['created_at']}")
                return True
                
        except Exception as e:
            print(f"❌ 存儲session失敗: {str(e)}")
            return False
    
    def get_session(self, student_id: str) -> Optional[Dict[str, Any]]:
        """取得session數據"""
        try:
            session_key = f"{self.session_prefix}:{student_id}"
            session_json = redis_client.get(session_key)
            
            if not session_json:
                return None
            
            session_info = json.loads(session_json)
            
            # 更新最後活動時間
            self._update_last_activity(student_id)
            
            return session_info
            
        except Exception as e:
            print(f"❌ 取得session失敗: {str(e)}")
            return None
    
    def get_session_data(self, student_id: str) -> Optional[Dict[str, Any]]:
        """取得純session數據（用於requests）"""
        session_info = self.get_session(student_id)
        if session_info and session_info.get("is_active"):
            return session_info.get("session_data")
        return None
    def validate_and_refresh_session(self, student_id: str) -> bool:
        """驗證並刷新session"""
        try:
            session_info = self.get_session(student_id)
            if not session_info:
                print(f"❌ 未找到學生 {student_id} 的 session")
                return False
            
            session_data = session_info.get("session_data")
            if not session_data:
                print(f"❌ Session 中沒有 session_data")
                return False
            
            # 檢查session類型並驗證
            session_type = session_info.get("session_type", "dual")
            validation_results = {}            # 針對 main portal (校務系統) 的驗證
            if session_type in ["main", "dual"]:
                from app.services.nkust_portal import nkust_portal_service
                try:
                    # 處理兩種session格式：舊格式 {"cookies": ...} 和新格式 {"main_portal": "..."}
                    if "cookies" in session_data:
                        # 舊格式：直接使用session_data
                        session_token = json.dumps(session_data, ensure_ascii=False)
                        validation_results["main_portal"] = nkust_portal_service.validate_session(session_token)
                    elif "main_portal" in session_data:
                        # 新格式：使用main_portal字段
                        validation_results["main_portal"] = nkust_portal_service.validate_session(session_data["main_portal"])
                    else:
                        print(f"❌ Session數據中缺少cookies或main_portal字段")
                        validation_results["main_portal"] = False
                    
                    print(f"🔍 Main portal 驗證結果: {validation_results['main_portal']}")
                except (TypeError, ValueError) as e:
                    print(f"❌ JSON 序列化失敗: {e}")
                    print(f"   session_data 類型: {type(session_data)}")
                    print(f"   session_data 內容: {session_data}")
                    validation_results["main_portal"] = False
            
            # 針對 mobile portal 的驗證（如果存在的話）
            if session_type in ["mobile", "dual"] and "mobile_portal" in session_data:
                from app.services.nkust_mobile import nkust_mobile_service
                validation_results["mobile_portal"] = nkust_mobile_service.validate_session(
                    session_data["mobile_portal"]
                )
                print(f"🔍 Mobile portal 驗證結果: {validation_results['mobile_portal']}")
            
            # 更新驗證結果
            is_valid = any(validation_results.values()) if validation_results else False            
            if is_valid:
                # 更新session信息
                session_info["last_validated"] = datetime.now().isoformat()
                session_info["validation_count"] += 1
                session_info["refresh_attempts"] = 0  # 重置刷新嘗試次數
                
                # 延長session過期時間
                session_key = f"{self.session_prefix}:{student_id}"
                session_json = json.dumps(session_info, ensure_ascii=False)
                redis_client.set(session_key, session_json, ex=self.session_timeout)
                
                print(f"✅ Session驗證成功並已刷新: {student_id}")
                return True
            else:
                # Session無效，標記為非活躍
                session_info["is_active"] = False
                session_info["refresh_attempts"] += 1
                
                session_key = f"{self.session_prefix}:{student_id}"
                session_json = json.dumps(session_info, ensure_ascii=False)
                redis_client.set(session_key, session_json, ex=300)  # 短期保留用於調試
                
                print(f"❌ Session驗證失敗: {student_id} - 驗證結果: {validation_results}")
                return False
                
        except Exception as e:
            print(f"❌ 驗證session時發生錯誤: {str(e)}")
            return False
    
    def remove_session(self, student_id: str) -> bool:
        """移除session - 強化版，同時清除相關快取"""
        try:
            session_key = f"{self.session_prefix}:{student_id}"
            metadata_key = f"{self.session_metadata_prefix}:{student_id}"
            
            # **重要**: 同時清除可能的照片和資料快取，避免跨學號污染
            cache_key = f"student_data:{student_id}"
            extra_info_key = f"extra_info:{student_id}"
            photo_cache_key = f"photo_cache:{student_id}"
            
            # 批量刪除
            keys_to_delete = [session_key, metadata_key, cache_key, extra_info_key, photo_cache_key]
            redis_client.delete(*keys_to_delete)
            
            print(f"✅ Session 及相關快取已移除: {student_id}")
            return True
            
        except Exception as e:
            print(f"❌ 移除session失敗: {str(e)}")
            return False
    
    def get_all_active_sessions(self) -> Dict[str, Dict[str, Any]]:
        """取得所有活躍的session"""
        try:
            pattern = f"{self.session_metadata_prefix}:*"
            keys = redis_client.client.keys(pattern)
            
            active_sessions = {}
            for key in keys:
                try:
                    metadata_json = redis_client.get(key)
                    if metadata_json:
                        metadata = json.loads(metadata_json)
                        student_id = metadata.get("student_id")
                        if student_id:
                            active_sessions[student_id] = metadata
                except:
                    continue
            
            return active_sessions
            
        except Exception as e:
            print(f"❌ 取得活躍session列表失敗: {str(e)}")
            return {}
    
    def _update_last_activity(self, student_id: str):
        """更新最後活動時間"""
        try:
            metadata_key = f"{self.session_metadata_prefix}:{student_id}"
            metadata_json = redis_client.get(metadata_key)
            
            if metadata_json:
                metadata = json.loads(metadata_json)
                metadata["last_activity"] = datetime.now().isoformat()
                redis_client.set(metadata_key, json.dumps(metadata), ex=self.session_timeout + 60)
                
        except Exception as e:
            print(f"❌ 更新活動時間失敗: {str(e)}")
    
    def _start_session_maintenance(self):
        """啟動session維護背景任務"""
        def maintenance_worker():
            while True:
                try:
                    time.sleep(self.refresh_interval)
                    self._maintain_sessions()
                except Exception as e:
                    print(f"❌ Session維護任務錯誤: {str(e)}")
                    time.sleep(60)  # 錯誤時等待1分鐘再重試
        
        maintenance_thread = threading.Thread(target=maintenance_worker, daemon=True)
        maintenance_thread.start()
        print("🔧 Session維護背景任務已啟動")
    
    def _maintain_sessions(self):
        """維護所有session - 僅更新活動時間，不進行驗證"""
        try:
            active_sessions = self.get_all_active_sessions()
            
            for student_id, metadata in active_sessions.items():
                try:
                    # 檢查session是否需要刷新
                    last_activity = datetime.fromisoformat(metadata.get("last_activity", datetime.now().isoformat()))
                    time_since_activity = datetime.now() - last_activity
                    
                    # 暫時禁用自動驗證，避免誤刪有效 session
                    # 只更新活動時間，不進行任何驗證
                    self._update_last_activity(student_id)
                    print(f"🔄 更新session活動時間: {student_id} (活動間隔: {time_since_activity.total_seconds():.0f}秒)")
                        
                except Exception as e:
                    print(f"❌ 維護session {student_id} 時發生錯誤: {str(e)}")
                    continue
                    
        except Exception as e:
            print(f"❌ Session維護過程發生錯誤: {str(e)}")
    
    def get_session_stats(self) -> Dict[str, Any]:
        """取得session統計資訊"""
        try:
            active_sessions = self.get_all_active_sessions()
            
            stats = {
                "total_active_sessions": len(active_sessions),
                "session_types": {},
                "oldest_session": None,
                "newest_session": None
            }
            
            oldest_time = None
            newest_time = None
            
            for student_id, metadata in active_sessions.items():
                session_type = metadata.get("session_type", "unknown")
                stats["session_types"][session_type] = stats["session_types"].get(session_type, 0) + 1
                
                created_at = datetime.fromisoformat(metadata.get("created_at", datetime.now().isoformat()))
                
                if oldest_time is None or created_at < oldest_time:
                    oldest_time = created_at
                    stats["oldest_session"] = student_id
                
                if newest_time is None or created_at > newest_time:
                    newest_time = created_at
                    stats["newest_session"] = student_id
            
            return stats
            
        except Exception as e:
            print(f"❌ 取得session統計時發生錯誤: {str(e)}")
            return {"error": str(e)}
    
    def invalidate_session(self, student_id: str) -> bool:
        """標記session為無效"""
        try:
            session_info = self.get_session(student_id)
            if not session_info:
                return False
            
            # 標記session為非活躍
            session_info["is_active"] = False
            session_info["invalidated_at"] = datetime.now().isoformat()
            
            session_key = f"{self.session_prefix}:{student_id}"
            session_json = json.dumps(session_info, ensure_ascii=False)
            redis_client.set(session_key, session_json, ex=300)  # 短期保留用於調試
            
            print(f"⚠️ Session已標記為無效: {student_id}")
            return True
            
        except Exception as e:
            print(f"❌ 標記session無效失敗: {str(e)}")
            return False
    
    def update_last_validated(self, student_id: str) -> bool:
        """更新session的最後驗證時間"""
        try:
            session_info = self.get_session(student_id)
            if not session_info:
                return False
            
            # 更新最後驗證時間
            session_info["last_validated"] = datetime.now().isoformat()
            session_info["validation_count"] = session_info.get("validation_count", 0) + 1
            
            session_key = f"{self.session_prefix}:{student_id}"
            session_json = json.dumps(session_info, ensure_ascii=False)
            redis_client.set(session_key, session_json, ex=self.session_timeout)
            
            print(f"✅ Session驗證時間已更新: {student_id}")
            return True
            
        except Exception as e:
            print(f"❌ 更新session驗證時間失敗: {str(e)}")
            return False

# 全局session管理器實例
session_manager = SessionManager()
