import React from 'react';
import '../../styles/About.css';
import { useAboutScript } from '../../script/aboutScript';

const About: React.FC = () => {
  const { handleGoBack, handleGoHome } = useAboutScript();

  return (
    <div className="about-container">
      <div className="about-content">
        <div className="about-header">
          <div className="about-logo">
            <div className="logo-icon">🏫</div>
            <h1>高科大校務系統</h1>
            <p className="version">Version 1.0.0</p>
          </div>
        </div>

        <div className="about-info">
          <div className="info-section">
            <h2>📋 系統簡介&製作組</h2>
            <p>
              高科大校務系統是專為國立高雄科技大學學生設計的學生服務平台，
              整合了學生日常所需的各項校務功能，提供便捷的線上服務體驗。
            </p>
            <p><br></br></p>
            <p>
              製作名單:<br />
              - 蔡宗平: 前後端、css設計、開發、測試、Debug<br />
              - 戴宇恆: Debug人員<br />
              - 蔡佑鑫: Debug人員<br />
            </p>
          </div>

          <div className="info-section">
            <h2>✨ 主要功能</h2>
            <div className="features-grid">
              <div className="feature-item">
                <div className="feature-icon">📚</div>
                <h3>成績查詢</h3>
                <p>即時查看各學期成績記錄</p>
              </div>
              <div className="feature-item">
                <div className="feature-icon">📅</div>
                <h3>課表查詢</h3>
                <p>查看個人課程安排與時間表</p>
              </div>
              <div className="feature-item">
                <div className="feature-icon">📝</div>
                <h3>請假紀錄</h3>
                <p>查詢個人請假與出勤狀況</p>
              </div>
              <div className="feature-item">
                <div className="feature-icon">👤</div>
                <h3>個人資料</h3>
                <p>管理與查看學生基本資訊</p>
              </div>
              <div className="feature-item">
                <div className="feature-icon">⚠️</div>
                <h3>期中預警</h3>
                <p>及早發現大岩壁危機</p>
              </div>
            </div>
          </div>

          <div className="info-section">
            <h2>🔧 技術資訊</h2>
            <div className="tech-info">
              <div className="tech-item">
                <span className="tech-label">前端框架</span>
                <span className="tech-value">html</span>
              </div>
              <div className="tech-item">
                <span className="tech-label">後端框架</span>
                <span className="tech-value">Python</span>
              </div>
              <div className="tech-item">
                <span className="tech-label">資料庫</span>
                <span className="tech-value">Redis</span>
              </div>
              <div className="tech-item">
                <span className="tech-label">開發年份</span>
                <span className="tech-value">2025</span>
              </div>
            </div>
          </div>

          <div className="info-section">
            <h2>📞 聯絡資訊</h2>
            <div className="contact-info">
              <div className="contact-item">
                <span className="contact-icon">🏢</span>
                <span>高科燕巢校區B1學餐</span>
              </div>
              <div className="contact-item">
                <span className="contact-icon">🌐</span>
                <span>github.com/lindaobinaki</span>
              </div>
              <div className="contact-item">
                <span className="contact-icon">💻</span>
                <span>Discord: Outs1de</span>
              </div>
            </div>
          </div>

          <div className="info-section">
            <h2>📜 版權聲明</h2>
            <p className="copyright">
              © 2025 國立高雄科技大學校務系統。本系統僅供學術與教育用途使用。
              所有學生資料均受到隱私保護，系統採用安全加密技術確保資料安全。
            </p>
          </div>
        </div>

        <div className="about-actions">
          <button className="btn-secondary" onClick={handleGoBack}>
            ← 返回上頁
          </button>
          <button className="btn-primary" onClick={handleGoHome}>
            🏠 回到首頁
          </button>
        </div>

        <div className="about-footer">
          <p>感謝您使用高科大校務系統</p>
          <div className="footer-icons">
            <span>🎓</span>
            <span>📚</span>
            <span>🏫</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default About;
