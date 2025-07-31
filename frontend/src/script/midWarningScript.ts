import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';
import { semesterConfig } from '../config/semesterConfig';

/**
 * MidWarning 頁面邏輯
 */
export const useMidWarningScript = () => {
  const { user } = useAuth();
  const [midWarningData, setMidWarningData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });

  const fetchMidWarning = useCallback(async () => {
    if (!user?.student_id) {
      setError('用戶資訊不完整');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await apiService.getSemesterMidWarning(
        user.student_id,
        selectedSemester.academicYear,
        selectedSemester.semester
      );

      if (response.success && response.data) {
        setMidWarningData(response.data);
      } else {
        setError('無法獲取期中預警資料');
      }
    } catch (error: any) {
      setError(error.message || '獲取期中預警資料失敗');
    } finally {
      setIsLoading(false);
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester]);

  useEffect(() => {
    if (user?.student_id) {
      fetchMidWarning();
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester, fetchMidWarning]);

  const handleSemesterChange = (academicYear: string, semester: string) => {
    setSelectedSemester({ academicYear, semester });
  };

  const handleRefresh = () => {
    fetchMidWarning();
  };

  const getWarningLevelColor = (level: string): string => {
    switch (level) {
      case '嚴重': return '#ff4444';
      case '中等': return '#ff8800';
      case '輕微': return '#ffbb00';
      default: return '#666666';
    }
  };

  const getWarningLevelIcon = (level: string): string => {
    switch (level) {
      case '嚴重': return '🚨';
      case '中等': return '⚠️';
      case '輕微': return '⚡';
      default: return '📋';
    }
  };

  return {
    // State
    user,
    midWarningData,
    isLoading,
    error,
    selectedSemester,
    
    // Handlers
    fetchMidWarning,
    handleSemesterChange,
    handleRefresh,
    
    // Utils
    getWarningLevelColor,
    getWarningLevelIcon,
  };
};
