import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';
import { semesterConfig } from '../config/semesterConfig';

/**
 * Leaves 頁面邏輯
 */
export const useLeavesScript = () => {
  const { user } = useAuth();
  const [leavesData, setLeavesData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });
  const [currentDate, setCurrentDate] = useState(new Date());
  const [selectedDay, setSelectedDay] = useState<any>(null);
  const [showDetailModal, setShowDetailModal] = useState(false);

  // 載入請假資料
  const loadLeavesData = useCallback(async (academicYear?: string, semester?: string) => {
    if (!user?.student_id) {
      setError('用戶資訊不完整');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      let response: any;
      
      if (academicYear && semester) {
        response = await apiService.getSemesterLeaves(user.student_id, academicYear, semester);
      } else {
        response = await apiService.getCurrentLeaves(user.student_id);
      }

      if (response.success) {
        setLeavesData(response);
      } else {
        setError(response.message || '無法獲取請假資料');
      }
    } catch (error: any) {
      setError(error.message || '獲取請假資料失敗');
    } finally {
      setLoading(false);
    }
  }, [user?.student_id]);

  useEffect(() => {
    loadLeavesData(selectedSemester.academicYear, selectedSemester.semester);
  }, [selectedSemester.academicYear, selectedSemester.semester, loadLeavesData]);

  const handleSemesterChange = (academicYear: string, semester: string) => {
    setSelectedSemester({ academicYear, semester });
  };

  const handleRefresh = () => {
    loadLeavesData(selectedSemester.academicYear, selectedSemester.semester);
  };

  const closeDetailModal = () => {
    setShowDetailModal(false);
    setSelectedDay(null);
  };

  const navigateMonth = (direction: 'prev' | 'next') => {
    setCurrentDate(prev => {
      const newDate = new Date(prev);
      if (direction === 'prev') {
        newDate.setMonth(newDate.getMonth() - 1);
      } else {
        newDate.setMonth(newDate.getMonth() + 1);
      }
      return newDate;
    });
  };

  return {
    // State
    user,
    leavesData,
    loading,
    error,
    selectedSemester,
    currentDate,
    selectedDay,
    showDetailModal,
    
    // Handlers
    loadLeavesData,
    handleSemesterChange,
    handleRefresh,
    closeDetailModal,
    navigateMonth,
    setSelectedDay,
    setShowDetailModal,
    setCurrentDate,
  };
};
