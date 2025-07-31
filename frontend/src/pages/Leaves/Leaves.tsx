import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { apiService, LeavesResponse, LeaveRecord } from '../../services/api';
import SemesterSelector from '../../components/SemesterSelector/SemesterSelector';
import { semesterConfig } from '../../config/semesterConfig';
import '../../styles/Leaves.css';

interface CalendarDay {
  date: Date;
  dateString: string;
  isCurrentMonth: boolean;
  hasLeave: boolean;
  leaveRecords: LeaveRecord[];
}

interface LeaveDetail {
  date: string;
  records: LeaveRecord[];
}

const Leaves: React.FC = () => {
  const { user } = useAuth();
  const [leavesData, setLeavesData] = useState<LeavesResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });
  const [currentDate, setCurrentDate] = useState(new Date());
  const [selectedDay, setSelectedDay] = useState<LeaveDetail | null>(null);
  const [showDetailModal, setShowDetailModal] = useState(false);  // 載入請假資料
  const loadLeavesData = useCallback(async (academicYear?: string, semester?: string) => {
    if (!user?.student_id) {
      setError('用戶資訊不完整');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      let response: LeavesResponse;
      
      if (academicYear && semester) {
        response = await apiService.getSemesterLeaves(user.student_id, academicYear, semester);
      } else {
        response = await apiService.getCurrentLeaves(user.student_id);
      }

      if (response.success) {
        setLeavesData(response);
        console.log('✅ 請假資料載入成功:', response.data);
      } else {
        setError(response.message || '載入請假資料失敗');
      }
    } catch (err) {
      console.error('❌ 載入請假資料失敗:', err);
      setError(err instanceof Error ? err.message : '載入請假資料失敗');
    } finally {
      setLoading(false);
    }
  }, [user?.student_id]);

  // 組件載入時自動獲取當前學期資料
  useEffect(() => {
    if (user?.student_id) {
      loadLeavesData();
    }
  }, [user?.student_id, loadLeavesData]);

  // 檢查當前月份是否在學期範圍內
  const isMonthInSemester = useCallback((year: number, month: number): boolean => {
    const academicYear = parseInt(selectedSemester.academicYear);
    
    if (selectedSemester.semester === '1') {
      // 第一學期跨年：9-12月是學年度+1911年，1月是學年度+1911+1年
      const baseYear = academicYear + 1911; // 例如: 113 + 1911 = 2024
      
      if (month >= 8 && month <= 11) { // 9-12月
        return year === baseYear;
      } else if (month === 0) { // 1月
        return year === baseYear + 1;
      } else {
        return false; // 其他月份不允許
      }
    } else {
      // 第二學期：2-6月都是學年度+1911+1年
      const targetYear = academicYear + 1911 + 1; // 例如: 113 + 1911 + 1 = 2025
      
      if (month >= 1 && month <= 5) { // 2-6月
        return year === targetYear;
      } else {
        return false; // 其他月份不允許
      }
    }
  }, [selectedSemester.academicYear, selectedSemester.semester]);

  // 初始化日曆月份根據預設學期
  useEffect(() => {
    const academicYear = parseInt(selectedSemester.academicYear);
    const baseYear = academicYear + 1911; // 民國年轉西元年
    
    if (selectedSemester.semester === '1') {
      // 第一學期從9月開始 (例如: 113學年度 = 2024年9月)
      setCurrentDate(new Date(baseYear, 8, 1)); // 9月
    } else {
      // 第二學期從2月開始 (例如: 113學年度 = 2025年2月)
      setCurrentDate(new Date(baseYear + 1, 1, 1)); // 2月
    }
  }, [selectedSemester.academicYear, selectedSemester.semester]); // 依據學期變更而更新

  // 額外保護：確保當前日期始終在學期範圍內
  useEffect(() => {
    const currentYear = currentDate.getFullYear();
    const currentMonth = currentDate.getMonth();
    
    // 使用 isMonthInSemester 函數檢查
    if (!isMonthInSemester(currentYear, currentMonth)) {
      // 如果當前月份不在學期範圍內，跳轉到學期的第一個月
      const academicYear = parseInt(selectedSemester.academicYear);
      const baseYear = academicYear + 1911; // 民國年轉西元年
      
      if (selectedSemester.semester === '1') {
        setCurrentDate(new Date(baseYear, 8, 1)); // 9月
      } else {
        setCurrentDate(new Date(baseYear + 1, 1, 1)); // 2月
      }
    }
  }, [currentDate, selectedSemester, isMonthInSemester]);

  // 學期選擇變更
  const handleSemesterChange = (academicYear: string, semester: string) => {
    const newSemester = { academicYear, semester };
    setSelectedSemester(newSemester);
    
    // 設置日曆到該學期的第一個月
    const academicYearNum = parseInt(academicYear);
    const baseYear = academicYearNum + 1911; // 民國年轉西元年
    
    if (semester === '1') {
      // 第一學期從9月開始
      setCurrentDate(new Date(baseYear, 8, 1)); // 9月
    } else {
      // 第二學期從2月開始
      setCurrentDate(new Date(baseYear + 1, 1, 1)); // 2月
    }
    
    loadLeavesData(academicYear, semester);
  };

  // 重新載入資料
  const handleRefresh = () => {
    loadLeavesData(selectedSemester.academicYear, selectedSemester.semester);
  };

  // 解析日期字符串（處理 "2025/02/27 (四)" 格式）
  const parseDate = (dateStr: string): Date | null => {
    try {
      // 提取日期部分 "2025/02/27"
      const datePart = dateStr.split(' ')[0];
      const [year, month, day] = datePart.split('/').map(Number);
      return new Date(year, month - 1, day); // month - 1 因為 JavaScript 月份從0開始
    } catch {
      return null;
    }
  };

  // 生成日曆天數
  const generateCalendarDays = (): CalendarDay[] => {
    const year = currentDate.getFullYear();
    const month = currentDate.getMonth();
    
    // 首先檢查當前月份是否在學期範圍內
    if (!isMonthInSemester(year, month)) {
      return []; // 如果不在範圍內，返回空陣列
    }
    
    // 獲取當月第一天和最後一天
    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);
    
    // 獲取第一天是星期幾 (0=Sunday, 1=Monday, ...)
    const firstDayOfWeek = firstDay.getDay();
    
    const days: CalendarDay[] = [];
    
    // 添加上個月的天數來填充第一週
    const prevMonthDays = firstDayOfWeek;
    for (let i = prevMonthDays - 1; i >= 0; i--) {
      const date = new Date(year, month, -i);
      const dateString = formatDateString(date);
      
      days.push({
        date,
        dateString,
        isCurrentMonth: false,
        hasLeave: false,
        leaveRecords: []
      });
    }
    
    // 添加當月的所有天數
    for (let day = 1; day <= lastDay.getDate(); day++) {
      const date = new Date(year, month, day);
      const dateString = formatDateString(date);
      
      // 檢查這一天是否有請假記錄
      const dayLeaveRecords = leavesData?.data.leaves?.filter(leave => {
        const leaveDate = parseDate(leave['日期']);
        return leaveDate && 
               leaveDate.getFullYear() === date.getFullYear() &&
               leaveDate.getMonth() === date.getMonth() &&
               leaveDate.getDate() === date.getDate();
      }) || [];
      
      days.push({
        date,
        dateString,
        isCurrentMonth: true,
        hasLeave: dayLeaveRecords.length > 0,
        leaveRecords: dayLeaveRecords
      });
    }
    
    // 添加下個月的天數來填充最後一週
    const remainingDays = 42 - days.length; // 6週 * 7天 = 42天
    for (let day = 1; day <= remainingDays; day++) {
      const date = new Date(year, month + 1, day);
      const dateString = formatDateString(date);
      
      days.push({
        date,
        dateString,
        isCurrentMonth: false,
        hasLeave: false,
        leaveRecords: []
      });
    }
    
    return days;
  };

  // 格式化日期字符串
  const formatDateString = (date: Date): string => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}/${month}/${day}`;
  };

  // 處理日曆上一個月
  const handlePrevMonth = () => {
    setCurrentDate(prev => {
      const newDate = new Date(prev.getFullYear(), prev.getMonth() - 1, 1);
      // 檢查新月份是否在學期範圍內
      if (isMonthInSemester(newDate.getFullYear(), newDate.getMonth())) {
        return newDate;
      }
      return prev; // 如果超出範圍，保持當前月份
    });
  };

  // 處理日曆下一個月
  const handleNextMonth = () => {
    setCurrentDate(prev => {
      const newDate = new Date(prev.getFullYear(), prev.getMonth() + 1, 1);
      // 檢查新月份是否在學期範圍內
      if (isMonthInSemester(newDate.getFullYear(), newDate.getMonth())) {
        return newDate;
      }
      return prev; // 如果超出範圍，保持當前月份
    });
  };

  // 檢查是否可以導航到上一個月
  const canNavigatePrev = (): boolean => {
    const prevMonth = new Date(currentDate.getFullYear(), currentDate.getMonth() - 1, 1);
    return isMonthInSemester(prevMonth.getFullYear(), prevMonth.getMonth());
  };

  // 檢查是否可以導航到下一個月
  const canNavigateNext = (): boolean => {
    const nextMonth = new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 1);
    return isMonthInSemester(nextMonth.getFullYear(), nextMonth.getMonth());
  };

  // 處理日期點擊
  const handleDayClick = (day: CalendarDay) => {
    if (day.hasLeave && day.leaveRecords.length > 0) {
      setSelectedDay({
        date: day.dateString,
        records: day.leaveRecords
      });
      setShowDetailModal(true);
    }
  };

  // 關閉詳細信息彈窗
  const closeDetailModal = () => {
    setShowDetailModal(false);
    setSelectedDay(null);
  };  // 渲染日曆視圖
  const renderCalendar = () => {
    const days = generateCalendarDays();
    const weekDays = ['日', '一', '二', '三', '四', '五', '六'];
    
    return (
      <div className="calendar-container">
        {/* 日曆標題 */}
        <div className="calendar-header">
          <button 
            className="nav-btn" 
            onClick={handlePrevMonth}
            disabled={loading || !canNavigatePrev()}
          >
            ◀
          </button>
          <h3 className="calendar-title">
            {currentDate.getFullYear()}年 {currentDate.getMonth() + 1}月
          </h3>
          <button 
            className="nav-btn" 
            onClick={handleNextMonth}
            disabled={loading || !canNavigateNext()}
          >
            ▶
          </button>
        </div>
        
        {/* 星期標題 */}
        <div className="calendar-weekdays">
          {weekDays.map(day => (
            <div key={day} className="weekday-header">
              {day}
            </div>
          ))}
        </div>
        
        {/* 日曆日期 */}
        <div className="calendar-days">
          {days.map((day, index) => (
            <div
              key={index}
              className={`calendar-day ${
                !day.isCurrentMonth ? 'other-month' : ''
              } ${
                day.hasLeave ? 'has-leave' : ''
              } ${
                day.hasLeave ? 'clickable' : ''
              }`}
              onClick={() => handleDayClick(day)}
              title={day.hasLeave ? `${day.date.getDate()}日有請假記錄` : ''}
            >
              <span className="day-number">{day.date.getDate()}</span>
              {day.hasLeave && (
                <div className="leave-indicator">
                  <span className="leave-dot"></span>
                  <span className="leave-count">{day.leaveRecords.length}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    );
  };

  // 渲染詳細信息彈窗
  const renderDetailModal = () => {
    if (!showDetailModal || !selectedDay) return null;

    return (
      <div className="modal-overlay" onClick={closeDetailModal}>
        <div className="modal-content" onClick={(e) => e.stopPropagation()}>
          <div className="modal-header">
            <h3>請假詳細資訊</h3>
            <button className="close-btn" onClick={closeDetailModal}>
              ✕
            </button>
          </div>
          
          <div className="modal-body">
            <div className="detail-date">
              <strong>日期：{selectedDay.date}</strong>
            </div>
            
            {selectedDay.records.map((record, index) => (
              <div key={index} className="leave-detail-item">
                <div className="detail-row">
                  <span className="detail-label">假單編號：</span>
                  <span className="detail-value">{record['假單編號']}</span>
                </div>
                
                <div className="detail-row">
                  <span className="detail-label">主要假別：</span>
                  <span className={`detail-value leave-type ${
                    record['主要假別'] === '事' ? 'personal' : 
                    record['主要假別'] === '病' ? 'sick' : 'other'
                  }`}>
                    {record['主要假別']}
                  </span>
                </div>
                
                <div className="detail-row">
                  <span className="detail-label">請假節數：</span>
                  <span className="detail-value">{record['請假節數']}節</span>
                </div>
                
                <div className="detail-row periods-detail">
                  <span className="detail-label">請假節次：</span>
                  <div className="periods-info">
                    {record['請假節次'] && typeof record['請假節次'] === 'string' ? (
                      record['請假節次'].split(', ').map((period, i) => (
                        <span key={i} className="period-tag">
                          {period}
                        </span>
                      ))
                    ) : (
                      <span>無資料</span>
                    )}
                  </div>
                </div>
                
                {record['假別統計'] && typeof record['假別統計'] === 'object' && (
                  <div className="detail-row">
                    <span className="detail-label">假別統計：</span>
                    <div className="leave-stats">
                      {Object.entries(record['假別統計'] as Record<string, number>).map(([type, count], i) => (
                        <span key={i} className="stat-item">
                          {type}: {count}節
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                
                {index < selectedDay.records.length - 1 && <hr className="detail-separator" />}
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="leaves-container">
      <div className="leaves-header">
        <h2>請假記錄查詢</h2>        
        <div className="leaves-controls">
          {/* 學期選擇器 */}
          <SemesterSelector
            academicYear={selectedSemester.academicYear}
            semester={selectedSemester.semester}
            onSemesterChange={handleSemesterChange}
            disabled={loading}
            showRefreshButton={true}
            onRefresh={handleRefresh}
            refreshDisabled={loading}
            refreshText={loading ? '載入中...' : '🔄 重新整理'}
          />
        </div>
      </div>

      {/* 載入狀態 */}
      {loading && (
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <p>正在載入請假記錄...</p>
        </div>
      )}

      {/* 錯誤狀態 */}
      {error && (
        <div className="error-container">
          <div className="error-icon">⚠️</div>
          <p>{error}</p>
          <button onClick={handleRefresh} className="retry-btn">
            重試
          </button>
        </div>
      )}

      {/* 請假資料顯示 */}
      {!loading && !error && leavesData && (
        <div className="leaves-content">          {/* 統計資訊 */}
          <div className="leaves-summary">
            <div className="summary-item">
              <span className="summary-label">總請假次數:</span>
              <span className="summary-value">
                {leavesData.data.leaves.reduce((total, leave) => {
                  const leavePeriods = parseInt(leave['請假節數'] || '0', 10);
                  return total + leavePeriods;
                }, 0)} 節
              </span>
            </div>
            
            {leavesData.data.academic_year && leavesData.data.semester && (
              <div className="summary-item">
                <span className="summary-label">學期:</span>
                <span className="summary-value">
                  {leavesData.data.academic_year} 學年度第 {leavesData.data.semester} 學期
                </span>
              </div>
            )}            <div className="summary-item">
              <span className="summary-label">最後更新:</span>
              <span className="summary-value">
                {leavesData.data.last_updated ? new Date(leavesData.data.last_updated).toLocaleString('zh-TW') : '未知'}
              </span>
            </div>
          </div>

          {/* 說明文字 */}
          <div className="calendar-info">
            <p>🟢 綠色日期表示有請假記錄，點擊查看詳細資訊</p>
            <p>📅 日曆顯示範圍：
              {selectedSemester.semester === '1' 
                ? `第一學期 (${parseInt(selectedSemester.academicYear) + 1911}年9月 - ${parseInt(selectedSemester.academicYear) + 1911 + 1}年1月)`
                : `第二學期 (${parseInt(selectedSemester.academicYear) + 1911 + 1}年2月 - ${parseInt(selectedSemester.academicYear) + 1911 + 1}年6月)`
              }
            </p>
          </div>

          {/* 日曆視圖 */}
          {leavesData.data.leaves && leavesData.data.leaves.length > 0 ? (
            renderCalendar()
          ) : (
            <div className="no-data">
              <div className="no-data-icon">📅</div>
              <p>目前沒有請假記錄</p>
            </div>
          )}
        </div>
      )}

      {/* 詳細信息彈窗 */}
      {renderDetailModal()}
    </div>
  );
};

export default Leaves;
