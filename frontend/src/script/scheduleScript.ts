import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';
import { semesterConfig } from '../config/semesterConfig';

/**
 * Schedule 頁面邏輯
 */
export const useScheduleScript = () => {
  const { user } = useAuth();
  const [scheduleData, setScheduleData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });

  const fetchSchedule = useCallback(async () => {
    if (!user?.student_id) {
      setError('用戶資訊不完整');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await apiService.getSemesterSchedule(
        user.student_id,
        selectedSemester.academicYear,
        selectedSemester.semester
      );

      if (response.success && response.data) {
        setScheduleData(response.data);
      } else {
        setError('無法獲取課表資料');
      }
    } catch (error: any) {
      setError(error.message || '獲取課表資料失敗');
    } finally {
      setIsLoading(false);
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester]);

  useEffect(() => {
    if (user?.student_id) {
      fetchSchedule();
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester, fetchSchedule]);

  const handleSemesterChange = (academicYear: string, semester: string) => {
    setSelectedSemester({ academicYear, semester });
  };

  const handleRefresh = () => {
    fetchSchedule();
  };

  const getPeriodColor = (index: number): string => {
    const colors = [
      '#ffebcd', '#e6f3ff', '#f0fff0', '#fff0f5', '#f5f5dc',
      '#e0ffff', '#fdf5e6', '#f0f8ff', '#fffacd', '#ffefd5'
    ];
    return colors[index % colors.length];
  };

  const timeSlots = [
    '08:10-09:00', '09:10-10:00', '10:10-11:00', '11:10-12:00',
    '12:10-13:00', '13:10-14:00', '14:10-15:00', '15:10-16:00',
    '16:10-17:00', '17:10-18:00', '18:10-19:00', '19:10-20:00',
    '20:10-21:00', '21:10-22:00'
  ];

  const weekDays = ['一', '二', '三', '四', '五', '六', '日'];

  return {
    // State
    user,
    scheduleData,
    isLoading,
    error,
    selectedSemester,
    
    // Handlers
    fetchSchedule,
    handleSemesterChange,
    handleRefresh,
    
    // Utils
    getPeriodColor,
    timeSlots,
    weekDays,
  };
};
