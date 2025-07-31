import React, { useEffect } from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

const ProtectedRoute: React.FC = () => {
  const { user, isLoading, sessionVerified, logout } = useAuth();

  // 檢查是否有密碼過期的標記
  useEffect(() => {
    const checkPasswordExpired = () => {
      // 檢查 localStorage 中是否有密碼過期標記
      const passwordExpiredFlag = localStorage.getItem('password_expired');
      if (passwordExpiredFlag === 'true') {
        console.log('🔒 檢測到密碼過期標記，清除登入狀態');
        logout();
        localStorage.removeItem('password_expired');
      }
    };

    checkPasswordExpired();
  }, [logout]);

  if (isLoading) {
    return <div className="loading">載入中...</div>;
  }

  // 如果沒有用戶或會話未驗證，導向登入頁面
  return (user && sessionVerified) ? <Outlet /> : <Navigate to="/login" />;
};

export default ProtectedRoute;
