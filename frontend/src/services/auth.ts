import { apiService } from './api';
import { LoginRequest, AuthResponse, User } from '../types/auth';

export class AuthService {
  static async login(credentials: LoginRequest): Promise<AuthResponse> {
    // 登入前先清除所有相關的快取資料，避免不同學號間的資料污染
    localStorage.removeItem('user_info');
    localStorage.removeItem('extraction_strategy');
    localStorage.removeItem('student_data');
    localStorage.removeItem('session_token');
    // 清除任何可能殘留的照片相關快取
    localStorage.removeItem('photo_cache');
    
    try {
      // 調用認證登入端點，後端自動執行學生資料爬取
      const studentData = await apiService.post<any>('/api/auth/login', credentials);
      
      // 後端返回完整的 StudentData 物件
      if (!studentData || !studentData.student_info) {
        throw new Error('登入失敗：無法獲取學生資訊');
      }

      // 轉換為 AuthResponse 格式，包含詳細資訊
      const authResponse: AuthResponse = {
        access_token: studentData.student_info.student_id, // 使用學號作為 token
        token_type: 'bearer',
        user_info: {
          student_id: studentData.student_info.student_id,
          name: studentData.student_info.name,
          department: studentData.student_info.department,
          grade: studentData.student_info.grade,
          class_name: studentData.student_info.class_name,
          academic_year: studentData.student_info.academic_year,
          semester: studentData.student_info.semester,
          detailed_info: studentData.detailed_info
        }
      };
      
      // 儲存用戶資訊和額外的元數據
      localStorage.setItem('access_token', authResponse.access_token);
      localStorage.setItem('user_info', JSON.stringify(authResponse.user_info));
      localStorage.setItem('extraction_strategy', 'auth_endpoint');
      
      // 清除密碼過期標記（如果存在）
      localStorage.removeItem('password_expired');
      
      return authResponse;
    } catch (error: any) {
      // 在任何錯誤情況下，都要清除認證狀態
      localStorage.removeItem('access_token');
      localStorage.removeItem('user_info');
      localStorage.removeItem('extraction_strategy');
      localStorage.removeItem('student_data');
      localStorage.removeItem('session_token');
      sessionStorage.removeItem('current_session_verified');
      
      // 檢查是否為密碼過期錯誤 (HTTP 403)
      if (error.response?.status === 403 && 
          (error.response?.data?.detail?.password_expired || error.response?.data?.password_expired)) {
        // 設置密碼過期標記
        localStorage.setItem('password_expired', 'true');
        
        // 優先使用詳細錯誤訊息
        const errorDetail = error.response.data.detail || error.response.data;
        const message = errorDetail.message || '🔒 密碼已過期，需要更換密碼';
        
        throw new Error(message);
      }
      
      // 檢查是否為系統驗證失敗 (HTTP 503)
      if (error.response?.status === 503 && 
          (error.response?.data?.detail?.validation_errors || error.response?.data?.validation_errors)) {
        const errorDetail = error.response.data.detail || error.response.data;
        const validationErrors = errorDetail.validation_errors;
        let errorDetails = '⚠️ 系統存取權限檢查失敗\n\n';
        
        if (!validationErrors.portal?.success) {
          errorDetails += `• Portal頁面：${validationErrors.portal.message}\n`;
        }
        
        errorDetails += '\n請聯絡系統管理員處理此問題。';
        throw new Error(errorDetails);
      }
      
      // 檢查是否為密碼過期錯誤 (舊版檢查，向後兼容)
      if (error.response?.data?.password_expired) {
        throw new Error('🔒 密碼已過期，需要更換密碼\n\n請至校務系統登入並更換密碼後再試。\n\n💡 提示：登入校務系統時，系統會自動提示您更換密碼。');
      }
      
      // 檢查是否為系統驗證失敗 (舊版檢查，向後兼容)
      if (error.response?.data?.validation_errors) {
        const validationErrors = error.response.data.validation_errors;
        let errorDetails = '⚠️ 系統存取權限檢查失敗\n\n';
        
        if (!validationErrors.portal?.success) {
          errorDetails += `• Portal頁面：${validationErrors.portal.message}\n`;
        }
        
        errorDetails += '\n請聯絡系統管理員處理此問題。';
        throw new Error(errorDetails);
      }
      
      // 提供更詳細的錯誤資訊給用戶
      let errorMessage = '登入失敗';
      if (error instanceof Error) {
        errorMessage = error.message;
        
        // 特定錯誤的處理建議
        if (errorMessage.includes('網路連接失敗')) {
          errorMessage += '\n\n建議檢查：\n• 確認網路連接正常\n• 確認伺服器IP地址正確\n• 檢查防火牆設定';
        } else if (errorMessage.includes('timeout')) {
          errorMessage += '\n\n網路連接超時，請稍後再試或檢查網路狀況';
        } else if (errorMessage.includes('401') || errorMessage.includes('密碼')) {
          errorMessage = '學號或密碼錯誤，請重新輸入';
        }
      }
      
      throw new Error(errorMessage);
    }
  }

  static async getProfile(): Promise<User> {
    return apiService.get<User>('/auth/me');
  }  static async refreshStudentInfo(student_id: string, password: string): Promise<User> {
    // 重新整理前也要清除快取避免資料污染
    localStorage.removeItem('user_info');
    localStorage.removeItem('extraction_strategy');
    localStorage.removeItem('student_data');

    // 重新獲取學生資訊
    const studentData = await apiService.post<any>('/api/auth/login', { student_id, password });
    
    // 後端返回完整的 StudentData 物件
    if (!studentData || !studentData.student_info) {
      throw new Error('重新整理資料失敗：無法獲取學生資訊');
    }

    // 轉換為 User 格式
    const userInfo: User = {
      student_id: studentData.student_info.student_id,
      name: studentData.student_info.name,
      department: studentData.student_info.department,
      grade: studentData.student_info.grade,
      class_name: studentData.student_info.class_name,
      academic_year: studentData.student_info.academic_year,
      semester: studentData.student_info.semester,
      detailed_info: studentData.detailed_info
    };

    // 更新本地儲存
    localStorage.setItem('user_info', JSON.stringify(userInfo));
    localStorage.setItem('extraction_strategy', 'auth_endpoint');
    
    return userInfo;
  }

  static async getAcademicInfo(student_id: string): Promise<any> {
    // 僅獲取學年度資訊
    return apiService.get<any>(`/student/academic-info/${student_id}`);
  }  static logout(): void {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_info');
    localStorage.removeItem('extraction_strategy');
    localStorage.removeItem('student_data');
    // 清除會話驗證標記
    sessionStorage.removeItem('current_session_verified');
  }

  static isAuthenticated(): boolean {
    return !!localStorage.getItem('access_token');
  }

  static getCurrentUser(): User | null {
    const userStr = localStorage.getItem('user_info');
    return userStr ? JSON.parse(userStr) : null;
  }

  static setAuthenticated(authenticated: boolean, user?: User): void {
    if (authenticated && user) {
      localStorage.setItem('access_token', user.student_id);
      localStorage.setItem('user_info', JSON.stringify(user));
    } else {
      this.logout();
    }
  }
}
