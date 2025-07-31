import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';

/**
 * Profile 頁面邏輯
 */
export const useProfileScript = () => {
  const { user, logout } = useAuth();
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);

  const handleLogout = () => {
    setShowLogoutConfirm(true);
  };

  const confirmLogout = async () => {
    await logout();
    setShowLogoutConfirm(false);
  };

  const cancelLogout = () => {
    setShowLogoutConfirm(false);
  };

  const formatDate = (dateString: string | undefined): string => {
    if (!dateString) return '未知';
    try {
      return new Date(dateString).toLocaleDateString('zh-TW');
    } catch {
      return '未知';
    }
  };

  return {
    // State
    user,
    showLogoutConfirm,
    
    // Handlers
    handleLogout,
    confirmLogout,
    cancelLogout,
    
    // Utils
    formatDate,
  };
};
