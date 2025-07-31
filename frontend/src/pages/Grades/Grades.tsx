import React from 'react';
import { useGradesScript } from '../../script/gradesScript';
import { Grade } from '../../services/api';
import SemesterSelector from '../../components/SemesterSelector/SemesterSelector';
import '../../styles/Grades.css';

const Grades: React.FC = () => {
  const {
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
  } = useGradesScript();

  // 渲染成績摘要
  const renderSummaryComponent = () => {
    const summaryData = renderGradesSummary();
    if (!summaryData) return null;

    const { gradesData, summary } = summaryData;

    return (
      <div className="grades-summary">
        <h3>📊 學期成績摘要</h3>
        <div className="summary-cards">
          <div className="summary-card gpa-card">
            <div className="card-icon">🎯</div>
            <div className="card-content">
              <div className="card-label">GPA</div>
              <div className="card-value">{gradesData.gpa?.toFixed(2) || '0.00'}</div>
            </div>
          </div>
          
          <div className="summary-card credits-card">
            <div className="card-icon">📚</div>
            <div className="card-content">
              <div className="card-label">總學分</div>
              <div className="card-value">{gradesData.total_credits || 0}</div>
            </div>
          </div>
          
          <div className="summary-card earned-card">
            <div className="card-icon">✅</div>
            <div className="card-content">
              <div className="card-label">已修學分</div>
              <div className="card-value">{gradesData.earned_credits || 0}</div>
            </div>
          </div>
          
          <div className="summary-card courses-card">
            <div className="card-icon">📖</div>
            <div className="card-content">
              <div className="card-label">課程數</div>
              <div className="card-value">{gradesData.grades?.length || 0}</div>
            </div>
          </div>
        </div>        
        
        <div className="completion-rate">
          <div className="rate-label">學分完成率</div>
          <div className="rate-bar">
            <div 
              className="rate-fill" 
              style={{ width: `${summary?.credit_completion_rate || 0}%` }}
            ></div>
          </div>
          <div className="rate-text">{summary?.credit_completion_rate || 0}%</div>
        </div>
      </div>
    );
  };

  // 渲染成績表格
  const renderTableComponent = () => {
    const tableData = renderGradesTable();
    
    if (tableData.type === 'no-data') {
      return (
        <div className="no-grades">
          <div className="no-grades-icon">📋</div>
          <div className="no-grades-text">無相關資料</div>
          <div className="no-grades-subtitle">{tableData.message}</div>
        </div>
      );
    }

    if (tableData.type === 'no-grades') {
      return (
        <div className="no-grades">
          <div className="no-grades-icon">📝</div>
          <div className="no-grades-text">{tableData.message}</div>
        </div>
      );
    }

    if (tableData.type !== 'table' || !tableData.data) {
      return null;
    }

    const { data } = tableData;

    return (
      <div className="grades-table-container">
        <h3>📋 課程成績明細</h3>
        <div className="table-responsive">
          <table className="grades-table">
            <thead>
              <tr>
                <th>課程名稱</th>
                <th>學分</th>
                <th>期中成績</th>
                <th>學期成績</th>
                <th>等第</th>
                <th>狀態</th>
              </tr>
            </thead>
            <tbody>
              {data.grades?.map((grade: Grade, index: number) => {
                // 顯示用的期中成績和學期成績（直接顯示原始資料）
                const displayMidtermScore = grade.midterm_score || '未開放';
                const displayFinalScore = grade.final_score || '未開放';
                
                // 等第和狀態計算：完全基於學期成績，不使用期中成績或主要成績
                const letterGrade = getGradeLetter(displayFinalScore);
                
                // 計算狀態：完全基於學期成績
                let status = '待評';
                if (displayFinalScore && displayFinalScore !== '未開放' && displayFinalScore !== '未評分' && displayFinalScore !== '問卷未填寫') {
                  // 處理非數字成績
                  if (displayFinalScore === '合格') {
                    status = '及格';
                  } else if (displayFinalScore === '不合格') {
                    status = '不及格';
                  } else {
                    try {
                      const numScore = parseFloat(displayFinalScore);
                      // 根據等第制，60分以上才及格
                      status = numScore >= 60 ? '及格' : '不及格';
                    } catch {
                      status = '待評';
                    }
                  }
                }
                
                return (
                  <tr key={index} className="grade-row">
                    <td className="course-name">{grade.course_name}</td>
                    <td className="credits">{grade.credits}</td>
                    <td className={`score ${getGradeColor(displayMidtermScore)}`}>
                      {displayMidtermScore}
                    </td>
                    <td className={`score ${getGradeColor(displayFinalScore)}`}>
                      {displayFinalScore}
                    </td>
                    <td className={`letter-grade ${getGradeColor(displayFinalScore)}`}>
                      {letterGrade}
                    </td>
                    <td className="status">
                      {status}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* 統計資訊區域 */}
        <div className="statistics-info">
          <div className="statistics-row">
            <div className="stat-item">
              <span className="stat-label">總平均：</span>
              <span className={`stat-value ${!data.statistics?.overall_average ? 'not-published' : ''}`}>
                {data.statistics?.overall_average || '尚未公布'}
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">操行成績：</span>
              <span className={`stat-value ${!data.statistics?.conduct_score ? 'not-published' : ''}`}>
                {data.statistics?.conduct_score || '尚未公布'}
              </span>
            </div>
          </div>
          <div className="statistics-row">
            <div className="stat-item">
              <span className="stat-label">班名次/班人數：</span>
              <span className={`stat-value ${!(data.statistics?.class_rank && data.statistics?.class_total) ? 'not-published' : ''}`}>
                {data.statistics?.class_rank && data.statistics?.class_total 
                  ? `${data.statistics.class_rank}/${data.statistics.class_total}`
                  : '尚未公布'
                }
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">系名次/系人數：</span>
              <span className={`stat-value ${!(data.statistics?.department_rank && data.statistics?.department_total) ? 'not-published' : ''}`}>
                {data.statistics?.department_rank && data.statistics?.department_total 
                  ? `${data.statistics.department_rank}/${data.statistics.department_total}`
                  : '尚未公布'
                }
              </span>
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="grades-page">      <div className="grades-header">
        <h1>📊 成績查詢</h1>
        <div className="student-info">
          <span>學生：{gradesData?.student_name || user?.name || '未知'}</span>
          <span>學號：{user?.student_id}</span>
        </div>      </div>
        {/* 學期選擇器 */}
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
          <button onClick={fetchGrades} className="retry-btn">重試</button>
        </div>
      )}

      {isLoading && (
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <div className="loading-text">正在載入成績資料...</div>
        </div>
      )}

      {!isLoading && !error && gradesData && (
        <div className="grades-content">
          {renderSummaryComponent()}
          {renderTableComponent()}
          <div className="grades-footer">
            <div className="update-time">
              <span>最後更新時間：</span>
              <span>{gradesData.extraction_time ? new Date(gradesData.extraction_time).toLocaleString('zh-TW') : '未知'}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Grades;
