from fastapi import APIRouter, HTTPException, status
from app.models.student import LoginRequest, StudentData, StudentInfo
from app.services.student import student_service
# 使用學生資訊爬取服務
from app.services.student_info_crawler import student_info_crawler
from app.services.session_manager import session_manager
# 導入優化的認證服務
from app.services.optimized_auth import optimized_auth_service
from typing import Dict, Any
import json
import time

router = APIRouter()

@router.post("/login", response_model=StudentData)
async def login(login_request: LoginRequest):
    """主要登入端點 - 使用優化的快速認證服務"""
    start_time = time.time()
    try:
        print(f"🔥 [API] 收到登入請求: {login_request.student_id}")
        print(f"🔥 [API] 請求時間: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⚡ 開始快速登入: {login_request.student_id}")
        
        # 清除現有session
        print(f"🔄 登入前清除學號 {login_request.student_id} 的session和快取...")
        session_manager.remove_session(login_request.student_id)
        
        # 使用優化的雙系統異步認證服務
        session_results = await optimized_auth_service.dual_portal_login_async(
            login_request.student_id, 
            login_request.password
        )
        
        # 無論登入成功或失敗，都要檢查密碼過期狀態
        print(f"🔍 檢查密碼過期狀態...")
        from app.services.nkust_portal import nkust_portal_service
        
        try:
            portal_result = nkust_portal_service.login(
                login_request.student_id, 
                login_request.password
            )
            
            # 如果 portal 服務有返回結果，檢查密碼過期
            if portal_result:
                # 檢查密碼過期 - 這是最高優先級的檢查
                if portal_result.get("password_expired"):
                    auth_time = time.time() - start_time
                    print(f"🔒 檢測到密碼過期，立即阻止登入: {auth_time:.2f}秒")
                    
                    # 即使雙系統登入成功，也要清除session
                    if session_results:
                        session_manager.remove_session(login_request.student_id)
                        print(f"🗑️ 已清除密碼過期用戶的session: {login_request.student_id}")
                    
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail={
                            "message": f"密碼已過期，請至校務系統更換密碼。檢測到的過期訊息: {portal_result.get('message', '密碼已逾期')}",
                            "password_expired": True,
                            "requires_password_change": True,
                            "error_type": "password_expired",
                            "portal_message": portal_result.get('message', ''),
                            "detected_snippet": "配合本校資安政策，使用者每90天應更換一次通行碼"
                        }
                    )
                    
                # 檢查系統驗證失敗
                if portal_result.get("validation_errors"):
                    auth_time = time.time() - start_time
                    print(f"⚠️ 系統驗證失敗: {auth_time:.2f}秒")
                    
                    # 清除可能的session
                    if session_results:
                        session_manager.remove_session(login_request.student_id)
                        print(f"🗑️ 已清除系統驗證失敗用戶的session: {login_request.student_id}")
                    
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail={
                            "message": "系統存取權限檢查失敗，請聯絡系統管理員",
                            "validation_errors": portal_result.get("validation_errors"),
                            "error_type": "system_validation_failed"
                        }
                    )
                    
        except HTTPException:
            # 重新拋出 HTTP 異常
            raise
        except Exception as portal_error:
            print(f"❌ Portal 密碼檢查異常: {portal_error}")
            # 如果 portal 檢查失敗，但雙系統登入成功，則繼續
            if not session_results:
                print(f"❌ 雙系統登入也失敗，返回登入錯誤")
        
        # 如果雙系統登入失敗且沒有特殊錯誤，返回一般錯誤
        if not session_results:
            auth_time = time.time() - start_time
            print(f"❌ 認證失敗 (帳號密碼錯誤): {auth_time:.2f}秒")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "message": "學號或密碼錯誤",
                    "error_type": "invalid_credentials"
                }
            )
        
        auth_time = time.time() - start_time
        print(f"✅ 雙系統認證成功: {auth_time:.2f}秒")
        
        # 將session存儲到session manager
        session_data = session_results
        
        # 根據成功登入的系統數量決定session類型
        if len(session_results) >= 2:
            session_type = "dual"
        elif "mobile_portal" in session_results:
            session_type = "mobile"
        else:
            session_type = "main"
        
        session_manager.store_session(
            login_request.student_id,
            session_data,
            session_type=session_type
        )
        
        # 觸發各種資料預載快取
        try:
            from app.services.leaves import leaves_service
            leaves_service.preload_cache_async(login_request.student_id)
            print(f"🚀 已觸發請假記錄預載快取: {login_request.student_id}")
        except Exception as e:
            print(f"⚠️ 觸發請假記錄預載快取失敗: {e}")
        
        # 觸發英語成績預載快取
        try:
            from app.services.english import english_service
            english_service.preload_cache_async(login_request.student_id, login_request.password)
            print(f"🚀 已觸發英語成績預載快取: {login_request.student_id}")
        except Exception as e:
            print(f"⚠️ 觸發英語成績預載快取失敗: {e}")
        
        # 嘗試獲取基本學生資料
        try:
            print(f"🔍 獲取學生基本資料...")
            student_info_result = student_info_crawler.get_student_info(
                login_request.student_id,
                login_request.password
            )
            
            print(f"🔍 [DEBUG] student_info_result: {type(student_info_result)}")
            
            # 構建返回資料
            if student_info_result and student_info_result.get('basic_info'):
                print(f"🔍 [DEBUG] 有 basic_info 資料")
                formatted_data = student_info_result['basic_info']
                
                try:
                    student_info = StudentInfo(
                        student_id=login_request.student_id,
                        name=formatted_data.get('姓名', ''),
                        department=formatted_data.get('科系', ''),
                        grade=formatted_data.get('學制', ''),
                        class_name=formatted_data.get('班級', '')
                    )
                    print(f"🔍 [DEBUG] StudentInfo 創建成功")
                    
                    student_data = StudentData(
                        student_info=student_info,
                        detailed_info={
                            'extraction_source': student_info_result.get('extraction_source', 'fast_crawler'),
                            'extraction_time': student_info_result.get('extraction_time'),
                            'basic_info': formatted_data,
                            'photo': student_info_result.get('photo')  # 新增照片資料
                        }
                    )
                    print(f"🔍 [DEBUG] StudentData 創建成功")
                    
                    total_time = time.time() - start_time
                    print(f"⚡ 登入完成: {total_time:.2f}秒")
                    print(f"🔍 [DEBUG] 即將返回成功的 student_data: {type(student_data)}")
                    
                    return student_data
                    
                except Exception as model_error:
                    print(f"❌ [DEBUG] 創建詳細 StudentData 時出錯: {model_error}")
                    raise model_error
            else:
                print("⚠️ 無法獲取詳細學生資料，使用基本資料")
                
                student_info = StudentInfo(
                    student_id=login_request.student_id,
                    name="",
                    department="",
                    grade="",
                    class_name=""
                )
                print(f"🔍 [DEBUG] 基本 StudentInfo 創建成功")
                
                student_data = StudentData(
                    student_info=student_info,
                    detailed_info={
                        'extraction_source': 'fast_login',
                        'extraction_time': time.time(),
                        'basic_info': {}
                    }
                )
                print(f"🔍 [DEBUG] 基本 StudentData 創建成功")
                
                total_time = time.time() - start_time
                print(f"⚡ 登入完成: {total_time:.2f}秒")
                return student_data
                
        except Exception as info_error:
            print(f"⚠️ 獲取學生資料失敗: {info_error}")
            total_time = time.time() - start_time
            
            student_info = StudentInfo(
                student_id=login_request.student_id,
                name="",
                department="",
                grade="",
                class_name=""
            )
            
            student_data = StudentData(
                student_info=student_info,
                detailed_info={
                    'extraction_source': 'fast_login_minimal',
                    'extraction_time': time.time(),
                    'basic_info': {},
                    'warning': f'獲取詳細資料失敗: {str(info_error)}'
                }
            )
            
            return student_data
            
    except HTTPException:
        raise
    except Exception as e:
        total_time = time.time() - start_time
        print(f"❌ 登入過程發生錯誤: {str(e)} ({total_time:.2f}秒)")
        
        # 返回基本的 StudentData 物件而不拋出異常
        student_info = StudentInfo(
            student_id=login_request.student_id,
            name="",
            department="",
            grade="",
            class_name=""
        )
        
        return StudentData(
            student_info=student_info,
            detailed_info={
                'extraction_source': 'login_error',
                'extraction_time': time.time(),
                'basic_info': {},
                'error': f'登入發生錯誤: {str(e)}',
                'processing_time': total_time
            }
        )
'''
@router.post("/login/legacy", response_model=StudentData)
async def legacy_login(login_request: LoginRequest):
    """舊版登入端點 - 保留作為備用方案，使用雙系統登入"""
    try:
        # **重要**: 登入前先清除該學號的session和快取，確保資料隔離
        print(f"🔄 登入前清除學號 {login_request.student_id} 的session和快取...")
        session_manager.remove_session(login_request.student_id)
        
        # 先執行原有的登入邏輯
        student_data = await student_service.authenticate_and_get_data(
            login_request.student_id, 
            login_request.password
        )
        
        if not student_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="學號或密碼錯誤，或兩個系統都無法登入"            )
          # 登入成功後，自動執行學生資料爬取
        try:
            print(f"🔍 登入成功，開始自動獲取學生詳細資料...")
            student_info_result = student_info_crawler.get_student_info(
                login_request.student_id,
                login_request.password
            )
            
            if student_info_result and student_info_result.get('basic_info'):
                # 將獲取到的詳細資訊更新到 student_data 中
                formatted_data = student_info_result['basic_info']
                
                # 更新基本資訊
                if hasattr(student_data, 'name') and formatted_data.get('姓名'):
                    student_data.name = formatted_data['姓名']
                if hasattr(student_data, 'department') and formatted_data.get('科系'):
                    student_data.department = formatted_data['科系']
                if hasattr(student_data, 'class_name') and formatted_data.get('班級'):
                    student_data.class_name = formatted_data['班級']                # 添加詳細資訊
                student_data.detailed_info = {
                    'extraction_source': student_info_result.get('extraction_source', 'stdsys_crawler'),
                    'extraction_time': student_info_result.get('extraction_time'),
                    'academic_system': formatted_data.get('學制', ''),
                    'enrollment_status': formatted_data.get('在學狀態', ''),
                    'student_number': formatted_data.get('學號', login_request.student_id),
                    'gender': formatted_data.get('性別', ''),
                    'email': formatted_data.get('電子信箱', '')
                }
                
                print(f"✅ 學生詳細資料獲取成功")
            else:
                print(f"⚠️ 學生詳細資料獲取失敗，使用基本登入資訊")
                
        except Exception as e:
            print(f"⚠️ 獲取學生詳細資料時發生錯誤: {e}")
            # 不影響主要登入流程，繼續返回基本資料
        
        return student_data
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"登入過程發生錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="登入服務暫時不可用"
        )
'''
@router.post("/logout")
async def logout(student_id: str):
    """學生登出 (清除所有系統的session)"""
    try:
        student_service.logout(student_id)
        return {"message": "登出成功，已清除所有系統的登入狀態"}
    except Exception as e:
        print(f"登出過程發生錯誤: {str(e)}")
        return {"message": "登出完成"}

@router.get("/validate")
async def validate_session(student_id: str):
    """驗證登入狀態"""
    try:
        # 使用新的session管理器檢查session狀態
        session_status = student_service.get_session_status(student_id)
        
        if session_status["status"] == "not_found":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="未找到登入狀態"
            )
        
        if session_status["status"] == "inactive":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="登入狀態已過期"
            )
        
        # 嘗試刷新session以確保其有效性
        if student_service.refresh_session(student_id):
            return {
                "valid": True,
                "message": "登入狀態有效",
                "session_info": session_status
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="登入狀態驗證失敗，請重新登入"
            )
                
    except HTTPException:
        raise
    except Exception as e:
        print(f"驗證登入狀態錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="驗證服務暫時不可用"
        )

@router.get("/session/status")
async def get_session_status(student_id: str):
    """取得session狀態資訊"""
    try:
        session_status = student_service.get_session_status(student_id)
        return session_status
    except Exception as e:
        print(f"取得session狀態錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="無法取得session狀態"
        )

@router.post("/session/refresh")
async def refresh_session(student_id: str):
    """手動刷新session"""
    try:
        success = student_service.refresh_session(student_id)
        if success:
            return {"message": "Session刷新成功", "status": "active"}
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session刷新失敗，請重新登入"
            )
    except HTTPException:
        raise
    except Exception as e:
        print(f"刷新session錯誤: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="刷新session服務暫時不可用"
        )
