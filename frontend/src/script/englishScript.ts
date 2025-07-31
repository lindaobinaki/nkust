import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService, EnglishScoresData } from '../services/api';

/**
 * English 頁面邏輯
 */
export const useEnglishScript = () => {
  const { user } = useAuth();
  const [englishData, setEnglishData] = useState<EnglishScoresData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 從快取載入英語成績資料
  useEffect(() => {
    const fetchCachedEnglishScores = async () => {
      if (!user?.student_id) {
        setError('請先登入系統');
        return;
      }

      setIsLoading(true);
      setError(null);

      try {
        const response = await apiService.getCachedEnglishScores(user.student_id);
        if (response.success && response.data) {
          console.log('💾 成功從快取獲取英語成績資料');
          setEnglishData(response.data);
        } else {
          console.log('💾 快取中無英語成績資料');
          setError('查無英語成績資料');
        }
      } catch (error: any) {
        console.log('💾 獲取英語成績資料失敗:', error.message);
        if (error.message.includes('412')) {
          setError('成績資料需要更新，請重新登入系統以獲取最新資料');
        } else {
          setError('查無英語成績資料');
        }
      } finally {
        setIsLoading(false);
      }
    };

    fetchCachedEnglishScores();
  }, [user?.student_id]);

  // 格式化分數顯示
  const formatScore = (score: string): string => {
    if (!score || score === '-' || score === '無' || score.trim() === '') return '無';
    return score;
  };

  // 格式化日期顯示
  const formatDate = (date: string): string => {
    if (!date || date === '-' || date.trim() === '') return '無';
    // 處理可能的日期格式
    return date.replace(/\s+/g, ' ').trim();
  };

  // 獲取CEFR等級的顏色
  const getCEFRColor = (cefr: string): string => {
    switch (cefr.toUpperCase()) {
      case 'C2': return '#8b5cf6'; // 紫色
      case 'C1': return '#6366f1'; // 靛藍色
      case 'B2': return '#3b82f6'; // 藍色
      case 'B1': return '#06b6d4'; // 青色
      case 'A2': return '#10b981'; // 綠色
      case 'A1': return '#f59e0b'; // 黃色
      default: return '#6b7280'; // 灰色
    }
  };

  return {
    // State
    englishData,
    isLoading,
    error,
    
    // Utils
    formatScore,
    formatDate,
    getCEFRColor,
  };
};
