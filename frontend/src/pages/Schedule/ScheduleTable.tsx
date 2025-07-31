import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { apiService } from '../../services/api';
import SemesterSelector from '../../components/SemesterSelector/SemesterSelector';
import { semesterConfig } from '../../config/semesterConfig';
import '../../styles/ScheduleTable.css';

interface TimeSlot {
  period: string;
  start_time: string;
  end_time: string;
  display: string;
}

interface WeekDay {
  key: string;
  chinese: string;
  english: string;
}

const ScheduleTable: React.FC = () => {
  const { user } = useAuth();
  const [scheduleData, setScheduleData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });

  // 組件載入時自動獲取課表
  useEffect(() => {
    if (user?.student_id) {
      fetchSchedule();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester]);  const fetchSchedule = async () => {
    if (!user?.student_id) {
      setError('用戶資訊不完整');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const result = await apiService.getSemesterSchedule(
        user.student_id, 
        selectedSemester.academicYear, 
        selectedSemester.semester
      );
      
      // 後端返回格式: { success: true, data: {...} }
      const scheduleData = result.data || result;
      console.log('📅 課表數據:', scheduleData);
      console.log('📊 formatted_table:', scheduleData.formatted_table);
      
      setScheduleData(scheduleData);
    } catch (error: any) {
      setError(error.message || '獲取課表失敗');
    } finally {
      setIsLoading(false);
    }
  };

  // 學期選擇變更
  const handleSemesterChange = (academicYear: string, semester: string) => {
    setSelectedSemester({ academicYear, semester });
  };

  // 重新載入資料
  const handleRefresh = () => {
    fetchSchedule();
  };
  const renderCourseCell = (course: any) => {
    if (!course || !course.course_name) {
      return <div className="empty-cell"></div>;
    }

    return (
      <div className="course-cell">
        <div className="course-name">{course.course_name}</div>
        <div className="course-instructor">{course.instructor || ''}</div>
        <div className="course-classroom">{course.classroom || ''}</div>
      </div>
    );
  };
  const renderScheduleTable = () => {
    if (!scheduleData?.formatted_table) {
      return null;
    }

    const { weekdays, time_slots, schedule } = scheduleData.formatted_table;

    // 只顯示週一到週五
    const workDays = weekdays?.filter((day: WeekDay) => 
      ['monday', 'tuesday', 'wednesday', 'thursday', 'friday'].includes(day.key)
    ) || [];

    return (
      <div className="schedule-table-container">
        <h2>
          我的課表 - {scheduleData.semester_info?.academic_year || selectedSemester.academicYear} 學年第 {scheduleData.semester_info?.semester || selectedSemester.semester} 學期
        </h2>
        
        <table className="schedule-table">
          <thead>
            <tr>
              <th className="time-header">時間</th>
              {workDays.map((day: WeekDay) => (
                <th key={day.key} className="day-header">
                  星期{day.chinese}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {time_slots?.map((timeSlot: TimeSlot) => (
              <tr key={timeSlot.period} className="time-row">
                <td className="time-cell">
                  <div className="period-label">第{timeSlot.period}節</div>
                  <div className="time-range">
                    {timeSlot.start_time}
                    <br />
                    {timeSlot.end_time}
                  </div>
                </td>
                {workDays.map((day: WeekDay) => {
                  // 後端格式: schedule[day_period] = course_info
                  const courseKey = `${day.key}_${timeSlot.period}`;
                  const course = schedule?.[courseKey];
                  
                  return (
                    <td key={`${timeSlot.period}-${day.key}`} className="course-td">
                      {course ? renderCourseCell(course) : <div className="empty-cell"></div>}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>

        <div className="schedule-summary">
          <p>總課程數: {scheduleData.formatted_table.summary?.courses_count || 0}</p>
          <p>最後更新: {scheduleData.last_updated ? new Date(scheduleData.last_updated).toLocaleString('zh-TW') : 'N/A'}</p>
        </div>
      </div>
    );
  };return (
    <div className="schedule-page">
      <div className="schedule-header">
        <h1>我的課表</h1>
        
        {/* 學生資訊 */}
        <div className="student-info">
          <span>學生：{user?.name || '未知'}</span>
          <span>學號：{user?.student_id}</span>
        </div>
      </div>      {/* 學期選擇器 */}
      <SemesterSelector
        academicYear={selectedSemester.academicYear}
        semester={selectedSemester.semester}
        onSemesterChange={handleSemesterChange}
        disabled={isLoading}
        showRefreshButton={true}
        onRefresh={handleRefresh}
        refreshDisabled={isLoading}
        refreshText={isLoading ? '載入中...' : '🔄 重新整理'}
      />

      {error && (
        <div className="error-message">
          ❌ {error}
        </div>
      )}

      {isLoading && (
        <div className="loading-message">
          正在載入課表...
        </div>
      )}

      {scheduleData && renderScheduleTable()}

      {scheduleData && !scheduleData.formatted_table && (
        <div className="no-table-message">
          課表數據已獲取，但格式化表格不可用。請檢查後端配置。
        </div>
      )}
    </div>
  );
};

export default ScheduleTable;
