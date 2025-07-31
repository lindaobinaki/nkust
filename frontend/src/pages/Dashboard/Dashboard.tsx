import React from 'react';
import { useDashboardScript } from '../../script/dashboardScript';
import '../../styles/Dashboard.css';

const Dashboard: React.FC = () => {
  const {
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
  } = useDashboardScript();

  return (
    <div className="dashboard">    <div className="dashboard-header">
        <h1>{isMobile ? '高科校務' : '高科大校務系統'}</h1>
        <p>你好，{isMobile ? (user?.name ? user.name.substring(0, 8) + (user.name.length > 8 ? '...' : '') : user?.student_id) : (user?.name || user?.student_id)}！</p>{/* 學期進度資訊卡片 */}
        <div className="student-info-card">
          {progressLoading ? (
            <div className="semester-loading">
              <div className="loading-spinner"></div>
              載入學期資訊中...
            </div>
          ) : semesterProgress ? (
            <>              <h3 className="semester-progress-title">📅 學期進度</h3>
              <div className="semester-date-info">
                <div className="current-date">
                  {isMobile ? semesterProgress.today_chinese : `今天日期 ${semesterProgress.today_chinese}`}
                </div>
                <div className="current-week">第{semesterProgress.current_week}週</div>
              </div>
              <div className="progress-section">
                <div className="progress-header">
                  <span className="progress-label">{isMobile ? '完成度' : '學期完成度'}</span>
                  <span className="progress-percentage">{semesterProgress.progress_percentage}%</span>
                </div>
                <div className="progress-bar-container">
                  <div 
                    className="progress-bar" 
                    style={{ width: `${semesterProgress.progress_percentage}%` }}
                  ></div>
                </div>
              </div>              <div className="semester-stats">
                <div className="stat-item">
                  <div className="stat-label">{isMobile ? '目前週數' : '目前週數'}</div>
                  <div className="stat-value">{semesterProgress.current_week}</div>
                </div>
                <div className="stat-item">
                  <div className="stat-label">{isMobile ? '剩餘天數' : '剩餘天數'}</div>
                  <div className="stat-value">{Math.max(0, semesterProgress.total_days - semesterProgress.elapsed_days)}</div>
                </div>
              </div>
            </>
          ) : (
            <div className="semester-error">
              <div className="error-icon">⚠️</div>
              學期資訊載入失敗
            </div>
          )}
        </div>
        

        {/* 快速刷新區域 */}
        {showQuickRefresh && (
          <div className="quick-refresh-section">
            <input
              type="password"
              value={refreshPassword}
              onChange={handlePasswordChange}
              placeholder="輸入密碼以更新資料"
              disabled={isRefreshing}
            />
            <button 
              onClick={handleQuickRefresh}
              disabled={isRefreshing || !refreshPassword}
            >
              確認更新
            </button>
            <button onClick={handleCancelRefresh}>
              取消
            </button>
          </div>
        )}
      </div>        <div className="dashboard-content">
        {/* 快速功能區域 */}        <div className="quick-actions">
          <h2>快速功能</h2>          <div className="action-buttons">
            <button 
              className="action-btn"
              onClick={() => navigate('/schedule')}
            >
              📋 查看課表
            </button>            <button 
              className="action-btn"
              onClick={() => navigate('/grades')}
            >
              📊 成績查詢
            </button>
            <button 
              className="action-btn"
              onClick={() => navigate('/leaves')}
            >
              📝 請假記錄
            </button>
            <button 
              className="action-btn"
              onClick={() => alert('繳費資訊功能開發中...')}
            >
              💰 繳費資訊
            </button>
          </div>
        </div>        {/* 系統狀態區域 */}
        <div className="system-status">
          <h2>系統狀態</h2>
          <div className="status-grid">
            <div className="status-item">
              <span className="status-label">最後更新：</span>
              <span className="status-value">
                {user?.detailed_info?.extraction_time 
                  ? new Date(user.detailed_info.extraction_time).toLocaleString('zh-TW')
                  : new Date().toLocaleString('zh-TW')
                }
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
