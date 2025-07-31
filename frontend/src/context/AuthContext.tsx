import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { User } from '../types/auth';
import { AuthService } from '../services/auth';
import { StudentData } from '../services/api';

interface AuthContextType {
  user: User | null;
  login: (student_id: string, password: string) => Promise<StudentData>;
  logout: () => void;
  refreshUserData: (password: string) => Promise<void>;
  isLoading: boolean;
  isRefreshing: boolean;
  sessionVerified: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [sessionVerified, setSessionVerified] = useState(false);

  useEffect(() => {
    const initAuth = async () => {
      try {
        // 檢查是否有當前會話標記
        const currentSession = sessionStorage.getItem('current_session_verified');
        
        if (currentSession && AuthService.isAuthenticated()) {
          const currentUser = AuthService.getCurrentUser();
          if (currentUser) {
            setUser(currentUser);
            setSessionVerified(true);
          }
        } else {
          // 清除所有認證相關資料，強制重新登入
          AuthService.logout();
          setSessionVerified(false);
        }
      } catch (error) {
        console.error('初始化認證失敗:', error);
        AuthService.logout();
        setSessionVerified(false);
      } finally {
        setIsLoading(false);
      }
    };

    initAuth();
  }, []);  const login = async (student_id: string, password: string): Promise<StudentData> => {
    try {
      // 使用 AuthService.login() 而不是 apiService.login()
      // 這樣會正確設定 access_token 為學號
      const authResponse = await AuthService.login({ student_id, password });
      
      // 從 AuthResponse 中提取 StudentData
      const response: StudentData = {
        student_info: {
          student_id: authResponse.user_info.student_id,
          name: authResponse.user_info.name || '',
          department: authResponse.user_info.department || '',
          grade: authResponse.user_info.grade || '',
          class_name: authResponse.user_info.class_name || '',
          academic_year: authResponse.user_info.academic_year,
          semester: authResponse.user_info.semester
        },
        detailed_info: authResponse.user_info.detailed_info
      };
      
      // 轉換 StudentData 為 User 格式，包含完整的詳細資訊
      const userInfo: User = {
        student_id: authResponse.user_info.student_id,
        name: authResponse.user_info.name || '',
        department: authResponse.user_info.department || '',
        grade: authResponse.user_info.grade || '',
        class_name: authResponse.user_info.class_name || '',
        academic_year: authResponse.user_info.academic_year,
        semester: authResponse.user_info.semester,
        extraction_source: authResponse.user_info.detailed_info?.extraction_source,
        detailed_info: authResponse.user_info.detailed_info
      };
      
      setUser(userInfo);
      setSessionVerified(true);
      
      // 儲存登入狀態和會話標記
      AuthService.setAuthenticated(true, userInfo);
      sessionStorage.setItem('current_session_verified', 'true');
      
      return response;
    } catch (error) {
      throw error;
    }
  };

  const refreshUserData = async (password: string) => {
    if (!user?.student_id) {
      throw new Error('無法刷新：缺少學號資訊');
    }

    setIsRefreshing(true);
    try {
      const refreshedUser = await AuthService.refreshStudentInfo(user.student_id, password);
      setUser(refreshedUser);
    } catch (error) {
      throw error;
    } finally {
      setIsRefreshing(false);
    }
  };
  const logout = () => {
    setUser(null);
    setSessionVerified(false);
    AuthService.logout();
    // 清除會話標記
    sessionStorage.removeItem('current_session_verified');
  };  const value: AuthContextType = {
    user,
    login,
    logout,
    refreshUserData,
    isLoading,
    isRefreshing,
    sessionVerified
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
