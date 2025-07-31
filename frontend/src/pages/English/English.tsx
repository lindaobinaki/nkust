import React from 'react';
import { useEnglishScript } from '../../script/englishScript';
import '../../styles/English.css';

const English: React.FC = () => {
  const {
    // State
    englishData,
    isLoading,
    error,
    
    // Utils
    formatScore,
    formatDate,
    getCEFRColor,
  } = useEnglishScript();

  if (isLoading) {
    return (
      <div className="english-container">
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <p>正在載入英語成績資料...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="english-container">
      <div className="english-header">
        <h1 className="english-title">
          <span className="title-icon">📚</span>
          英文大會考成績查詢
        </h1>
      </div>

      {error && (
        <div className="no-data">
          <div className="no-data-icon">📝</div>
          <h3>查無英文大會考成績資料</h3>
          <p>{error}</p>
          <p className="no-data-hint">
            如果您已參加考試，請確認：
            <br />• 成績是否已公布
            <br />• 是否在正確的學期查詢
            <br />• 如需更新資料，請重新登入系統
          </p>
        </div>
      )}

      {englishData && (
        <>
          {/* 成績列表 */}
          {englishData.scores && englishData.scores.length > 0 ? (
            <div className="english-scores">
              <div className="scores-grid">
                {englishData.scores.map((score, index) => (
                  <div key={index} className="score-card">
                    <div className="score-header">
                      <h3 className="score-title">校內期末多益會考</h3>
                      {score.CEFR && score.CEFR !== '-' && (
                        <span 
                          className="cefr-badge"
                          style={{ backgroundColor: getCEFRColor(score.CEFR) }}
                        >
                          CERF: {score.CEFR}
                        </span>
                      )}
                    </div>
                    
                    <div className="score-details">
                      <div className="score-row">
                        <span className="score-label">生效日期</span>
                        <span className="score-value">{formatDate(score.生效日期)}</span>
                      </div>
                      
                      <div className="score-row highlight">
                        <span className="score-label">總分</span>
                        <span className="score-value score-number">
                          {formatScore(score.總分)}
                        </span>
                      </div>
                      
                      <div className="score-row">
                        <span className="score-label">聽</span>
                        <span className="score-value">{formatScore(score.聽)}</span>
                      </div>
                      
                      <div className="score-row">
                        <span className="score-label">讀</span>
                        <span className="score-value">{formatScore(score.讀)}</span>
                      </div>
                      
                      <div className="score-row">
                        <span className="score-label">說</span>
                        <span className="score-value">{formatScore(score.說)}</span>
                      </div>
                      
                      <div className="score-row">
                        <span className="score-label">寫</span>
                        <span className="score-value">{formatScore(score.寫)}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="no-data">
              <div className="no-data-icon">📝</div>
              <h3>暫無英語成績資料</h3>
              <p>目前查無英語畢業門檻檢定考試成績</p>
              <p className="no-data-hint">
                如果您已參加考試，請確認：
                <br />• 成績是否已公布
                <br />• 是否在正確的學期查詢
              </p>
            </div>
          )}
        </>
      )}
    </div>
  );
};

export default English;