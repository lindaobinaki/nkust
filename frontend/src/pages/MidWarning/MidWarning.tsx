import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { apiService, MidWarningData, Warning } from '../../services/api';
import SemesterSelector from '../../components/SemesterSelector/SemesterSelector';
import { semesterConfig } from '../../config/semesterConfig';
import '../../styles/MidWarning.css';

const MidWarning: React.FC = () => {
  const { user } = useAuth();
  const [midWarningData, setMidWarningData] = useState<MidWarningData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });

  // 組件載入時自動獲取期中預警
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
      setError(error.message || '獲取期中預警失敗');
    } finally {
      setIsLoading(false);
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester]);

  useEffect(() => {
    if (user?.student_id) {
      fetchMidWarning();
    }
  }, [user?.student_id, selectedSemester.academicYear, selectedSemester.semester, fetchMidWarning]);

  // 學期選擇變更
  const handleSemesterChange = (academicYear: string, semester: string) => {
    setSelectedSemester({ academicYear, semester });
  };

  // 重新載入資料
  const handleRefresh = () => {
    fetchMidWarning();
  };

  const getWarningColor = (warningStatus: string): string => {
    if (warningStatus === '是') return 'warning-yes';
    if (warningStatus === '否') return 'warning-no';
    return 'warning-unknown';
  };

  const renderWarningSummary = () => {
    if (!midWarningData) return null;

    // 如果是無相關資料，不顯示摘要
    if (midWarningData.no_data || midWarningData.message === "無相關資料") {
      return null;
    }

    const warningCount = midWarningData.warnings?.length || 0;
    const hasWarnings = warningCount > 0;

    return (
      <div className="warning-summary">
        <h3>⚠️ 期中預警摘要</h3>
        <div className="summary-cards">
          <div className={`summary-card status-card ${hasWarnings ? 'has-warnings' : 'no-warnings'}`}>
            <div className="card-icon">{hasWarnings ? '⚠️' : '✅'}</div>
            <div className="card-content">
              <div className="card-label">預警狀態</div>
              <div className="card-value">{hasWarnings ? '有預警' : '無預警'}</div>
            </div>
          </div>
          
          <div className="summary-card count-card">
            <div className="card-icon">📊</div>
            <div className="card-content">
              <div className="card-label">預警課程數</div>
              <div className="card-value">{warningCount}</div>
            </div>
          </div>
          
          <div className="summary-card total-card">
            <div className="card-icon">📚</div>
            <div className="card-content">
              <div className="card-label">總課程數</div>
              <div className="card-value">{midWarningData.total_warnings || 0}</div>
            </div>
          </div>
          
          <div className="summary-card table-card">
            <div className="card-icon">📋</div>
            <div className="card-content">
              <div className="card-label">資料狀態</div>
              <div className="card-value">{midWarningData.warning_table_found ? '已載入' : '未找到'}</div>
            </div>
          </div>
        </div>
        
        {hasWarnings && (
          <div className="warning-alert">
            <div className="alert-icon">⚠️</div>
            <div className="alert-content">
              <div className="alert-title">注意：您有 {warningCount} 門課程被期中預警</div>
              <div className="alert-subtitle">請盡快與任課教師聯繫，了解預警原因並改善學習狀況</div>
            </div>
          </div>
        )}
      </div>
    );
  };

  const renderWarningTable = () => {
    // 檢查是否為無相關資料的情況
    if (midWarningData?.no_data || midWarningData?.message === "無相關資料") {
      return (
        <div className="no-warnings">
          <div className="no-warnings-icon">📋</div>
          <div className="no-warnings-text">無相關資料</div>
          <div className="no-warnings-subtitle">該學期尚無期中預警資料或您尚未入學該學期</div>
        </div>
      );
    }

    if (!midWarningData || !midWarningData.warnings?.length) {
      return (
        <div className="no-warnings">
          <div className="no-warnings-icon">✅</div>
          <div className="no-warnings-text">恭喜！本學期暫無期中預警</div>
          <div className="no-warnings-subtitle">請繼續保持良好的學習狀況</div>
        </div>
      );
    }

    return (
      <div className="warning-table-container">
        <h3>📋 期中預警課程明細</h3>
        <div className="table-responsive">
          <table className="warning-table">
            <thead>
              <tr>
                <th>課程名稱</th>
                <th>班級</th>
                <th>組別</th>
                <th>授課教師</th>
                <th>預警狀態</th>
                <th>預警原因</th>
                <th>備註</th>
              </tr>
            </thead>
            <tbody>
              {midWarningData.warnings.map((warning: Warning, index: number) => (
                <tr key={index} className="warning-row">
                  <td className="course-name">{warning.course_name}</td>
                  <td className="class-name">{warning.class_name}</td>
                  <td className="group">{warning.group}</td>
                  <td className="instructor">{warning.instructor}</td>
                  <td className={`warning-status ${getWarningColor(warning.warning_status)}`}>
                    {warning.warning_status}
                  </td>
                  <td className="warning-reason">{warning.warning_reason}</td>
                  <td className="remarks">{warning.remarks}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        
        {/* 預警提醒區域 */}
        <div className="warning-notice">
          <div className="notice-header">
            <div className="notice-icon">💡</div>
            <div className="notice-title">期中預警說明</div>
          </div>
          <div className="notice-content">
            <ul>
              <li>期中預警是為了提醒學生注意學習狀況，請勿過度緊張</li>
              <li>收到預警的同學請盡快與任課教師聯繫，了解具體原因</li>
              <li>積極配合教師建議，改善學習方法，提升學習成效</li>
              <li>期末成績以最終評量為準，期中預警不會直接影響最終成績</li>
            </ul>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="midwarning-page">
      <div className="midwarning-header">
        <h1>⚠️ 期中預警查詢</h1>
        <div className="student-info">
          <span>學生：{midWarningData?.student_name || user?.name || '未知'}</span>
          <span>學號：{user?.student_id}</span>
        </div>      </div>      {/* 學期選擇器 */}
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
          <div className="error-icon">❌</div>
          <div className="error-text">{error}</div>
          <button onClick={fetchMidWarning} className="retry-btn">重試</button>
        </div>
      )}

      {isLoading && (
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <div className="loading-text">正在載入期中預警資料...</div>
        </div>
      )}

      {!isLoading && !error && midWarningData && (
        <div className="midwarning-content">
          {renderWarningSummary()}
          {renderWarningTable()}
          <div className="midwarning-footer">
            <div className="update-time">
              <span>最後更新時間：</span>
              <span>{midWarningData.extraction_time ? new Date(midWarningData.extraction_time).toLocaleString('zh-TW') : '未知'}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default MidWarning;
