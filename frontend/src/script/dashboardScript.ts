import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { apiService, SemesterProgress } from '../services/api';

/**
 * Dashboard 頁面邏輯
 */
export const useDashboardScript = () => {
  const { user, refreshUserData, isRefreshing } = useAuth();
  const navigate = useNavigate();
  const [showQuickRefresh, setShowQuickRefresh] = useState(false);
  const [refreshPassword, setRefreshPassword] = useState('');
  const [semesterProgress, setSemesterProgress] = useState<SemesterProgress | null>(null);
  const [progressLoading, setProgressLoading] = useState(true);
  const [isMobile, setIsMobile] = useState(false);

  // 檢測螢幕尺寸
  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth <= 768);
    };
    
    checkMobile();
    window.addEventListener('resize', checkMobile);
    
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // 獲取學期進度資訊
  useEffect(() => {
    const fetchSemesterProgress = async () => {
      try {
        const progress = await apiService.getSemesterProgress();
        setSemesterProgress(progress);
      } catch (error) {
        console.error('獲取學期進度失敗:', error);
      } finally {
        setProgressLoading(false);
      }
    };

    fetchSemesterProgress();
  }, []);

  const handleQuickRefresh = async () => {
    if (!refreshPassword) return;

    try {
      await refreshUserData(refreshPassword);
      setRefreshPassword('');
      setShowQuickRefresh(false);
      alert('✅ 資料已更新！');
    } catch (error) {
      alert(`❌ 更新失敗: ${error instanceof Error ? error.message : '未知錯誤'}`);
    }
  };

  const handleCancelRefresh = () => {
    setShowQuickRefresh(false);
    setRefreshPassword('');
  };

  const handlePasswordChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setRefreshPassword(e.target.value);
  };

  return {
    // State
    user,
    isRefreshing,
    showQuickRefresh,
    refreshPassword,
    semesterProgress,
    progressLoading,
    isMobile,
    
    // Handlers
    handleQuickRefresh,
    handleCancelRefresh,
    handlePasswordChange,
    navigate,
  };
};
