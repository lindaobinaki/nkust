import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService, GradesData } from '../services/api';
import { semesterConfig } from '../config/semesterConfig';

/**
 * Grades 頁面邏輯
 */
export const useGradesScript = () => {
  const { user } = useAuth();
  const [gradesData, setGradesData] = useState<GradesData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });

  // 組件載入時自動獲取成績
  const fetchGrades = useCallback(async () => {
    if (!user?.student_id) {
      setError('用戶資訊不完整');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await apiService.getSemesterGrades(
        user.student_id, 
        selectedSemester.academicYear, 
        selectedSemester.semester
      );
      
      if (response.success && response.data) {
        setGradesData(response.data);
      } else {
        setError('無法獲取成績資料');
      }
    } catch (error: any) {
      setError(error.message || '獲取成績失敗');
    } finally {
      setIsLoading(false);
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester]);

  useEffect(() => {
    if (user?.student_id) {
      fetchGrades();
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester, fetchGrades]);

  // 學期選擇變更
  const handleSemesterChange = (academicYear: string, semester: string) => {
    setSelectedSemester({ academicYear, semester });
  };

  // 重新載入資料
  const handleRefresh = () => {
    fetchGrades();
  };

  const getGradeColor = (score: string): string => {
    if (!score || score === '未評分' || score === '未開放' || score === '' || score === 'N/A') return 'grade-pending';
    
    // 處理非數字成績
    if (score === '合格') return 'grade-a'; // 合格顯示綠色
    if (score === '不合格') return 'grade-f'; // 不合格顯示紅色
    
    try {
      const numericScore = parseFloat(score);
      if (isNaN(numericScore)) return 'grade-pending';
      
      // A+, A, A- (優秀)
      if (numericScore >= 80) return 'grade-a';
      // B+, B, B- (良好)
      if (numericScore >= 70) return 'grade-b';
      // C+, C, C- (普通)
      if (numericScore >= 60) return 'grade-c';
      // D (及格)
      if (numericScore >= 50) return 'grade-d';
      // E, 無 (不及格)
      return 'grade-f';
    } catch {
      return 'grade-other';
    }
  };

  const getGradeLetter = (score: string): string => {
    if (!score || score === '未評分' || score === '未開放' || score === '' || score === 'N/A' || score === '問卷未填寫') return '待評';
    
    // 處理非數字成績
    if (score === '合格') return '合格';
    if (score === '不合格') return '不合格';
    
    try {
      const numericScore = parseFloat(score);
      if (isNaN(numericScore)) return '待評';
      
      if (numericScore >= 90) return 'A+';
      if (numericScore >= 85) return 'A';
      if (numericScore >= 80) return 'A-';
      if (numericScore >= 77) return 'B+';
      if (numericScore >= 73) return 'B';
      if (numericScore >= 70) return 'B-';
      if (numericScore >= 67) return 'C+';
      if (numericScore >= 63) return 'C';
      if (numericScore >= 60) return 'C-';
      if (numericScore >= 50) return 'D';
      if (numericScore >= 1) return 'E';
      return '無';
    } catch {
      return '待評';
    }
  };

  const renderGradesSummary = () => {
    if (!gradesData) return null;

    // 如果是無相關資料，不顯示摘要
    if (gradesData.no_data || gradesData.message === "無相關資料") {
      return null;
    }

    const summary = gradesData.semester_summary;
    return { gradesData, summary };
  };

  const renderGradesTable = () => {
    // 檢查是否為無相關資料的情況
    if (gradesData?.no_data || gradesData?.message === "無相關資料") {
      return { type: 'no-data', message: '該學期尚無成績資料或您尚未入學該學期' };
    }

    if (!gradesData || !gradesData.grades?.length) {
      return { type: 'no-grades', message: '本學期暫無成績資料' };
    }

    return { type: 'table', data: gradesData };
  };

  return {
    // State
    user,
    gradesData,
    isLoading,
    error,
    selectedSemester,
    
    // Handlers
    fetchGrades,
    handleSemesterChange,
    handleRefresh,
    
    // Utils
    getGradeColor,
    getGradeLetter,
    renderGradesSummary,
    renderGradesTable,
  };
};
