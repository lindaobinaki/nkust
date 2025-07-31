import React from 'react';
import { useNavigate } from 'react-router-dom';
import '../../styles/Support.css';

const Support: React.FC = () => {
  const navigate = useNavigate();

  const handleGoBack = () => {
    navigate(-1);
  };

  const handleGoHome = () => {
    navigate('/dashboard');
  };

  return (
    <div className="support-container">
      <div className="support-content">
        <div className="support-header">
          <div className="support-logo">
            <div className="logo-icon">🎧</div>
            <h1>聯絡客服</h1>
          </div>
        </div>

        {/* 圖片展示區塊 - 移到最上方 */}
        <div className="support-image-section">
          <div className="support-image-container">
            <img 
              src="/sakiko.jpg" 
              alt="Support Team" 
              className="support-image"
              onError={(e) => {
                const img = e.target as HTMLImageElement;
                img.style.display = 'none';
                const container = img.parentElement;
                if (container) {
                  container.innerHTML = '<div class="image-placeholder">🖼️<br />圖片載入中...</div>';
                }
              }}
            />
          </div>
        </div>

        <div className="support-main">
          {/* 聯絡資訊區塊 */}
          <div className="contact-info">
            <h2>📞 聯絡資訊</h2>
            <div className="contact-methods">
              <div className="contact-item">
                <div className="contact-icon">🌐</div>
                <div className="contact-details">
                  <h3>Discord</h3>
                  <p><a href="https://discord.gg/3FmddWjYAF" target="_blank" rel="noreferrer">點我加入Discord</a></p>
                  <span className="response-time">在伺服器中創建表單</span>
                </div>
              </div>
              
            </div>
          </div>
          {/* 線上表單區塊
          <div className="support-form-section">
            <h2>📝 線上客服表單</h2>
            <form className="support-form" onSubmit={handleSubmit}>
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="name">姓名 *</label>
                  <input
                    type="text"
                    id="name"
                    name="name"
                    value={formData.name}
                    onChange={handleInputChange}
                    required
                    placeholder="請輸入您的姓名"
                  />
                </div>
                
                <div className="form-group">
                  <label htmlFor="email">電子郵件 *</label>
                  <input
                    type="email"
                    id="email"
                    name="email"
                    value={formData.email}
                    onChange={handleInputChange}
                    required
                    placeholder="請輸入您的電子郵件"
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="category">問題類別 *</label>
                  <select
                    id="category"
                    name="category"
                    value={formData.category}
                    onChange={handleInputChange}
                    required
                  >
                    <option value="technical">技術問題</option>
                    <option value="account">帳號問題</option>
                    <option value="grades">成績相關</option>
                    <option value="schedule">課表相關</option>
                    <option value="system">系統功能</option>
                    <option value="other">其他問題</option>
                  </select>
                </div>
                
                <div className="form-group">
                  <label htmlFor="priority">優先級</label>
                  <select
                    id="priority"
                    name="priority"
                    value={formData.priority}
                    onChange={handleInputChange}
                  >
                    <option value="low">低</option>
                    <option value="medium">中</option>
                    <option value="high">高</option>
                    <option value="urgent">緊急</option>
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="subject">問題標題 *</label>
                <input
                  type="text"
                  id="subject"
                  name="subject"
                  value={formData.subject}
                  onChange={handleInputChange}
                  required
                  placeholder="請簡要描述您的問題"
                />
              </div>

              <div className="form-group">
                <label htmlFor="message">詳細描述 *</label>
                <textarea
                  id="message"
                  name="message"
                  value={formData.message}
                  onChange={handleInputChange}
                  required
                  rows={6}
                  placeholder="請詳細描述您遇到的問題，包括操作步驟、錯誤訊息等資訊"
                />
              </div>

              <div className="form-actions">
                <button 
                  type="submit" 
                  className="submit-btn"
                  disabled={isLoading}
                >
                  {isLoading ? '提交中...' : '提交問題'}
                </button>
              </div>
            </form>
          </div> */}

          {/* 常見問題區塊 */}
          <div className="faq-section">
            <h2>❓ 常見問題</h2>
            <div className="faq-list">
              <div className="faq-item">
                <h3>Q: 忘記密碼怎麼辦？</h3>
                <p>A: <a href="https://webap.nkust.edu.tw/nkust/index.html" target="_blank" rel="noreferrer">點我至校務系統重置密碼</a></p>
              </div>
              
              <div className="faq-item">
                <h3>Q: 成績顯示異常或無法查看？</h3>
                <p>A: 請確認學期選擇正確，若仍有問題請聯絡教務處或透過客服表單回報。</p>
              </div>
              
              <div className="faq-item">
                <h3>Q: 課表資訊不正確？</h3>
                <p>A: 課表資訊同步自校務系統，如有異常請聯絡教務處確認選課狀態。</p>
              </div>
              
              <div className="faq-item">
                <h3>Q: 系統載入緩慢或無法連線？</h3>
                <p>A: 請檢查網路連線，清除瀏覽器快取，或嘗試重新整理頁面。</p>
              </div>
            </div>
          </div>
        </div>

        {/* 控制按鈕 */}
        <div className="support-actions">
          <button onClick={handleGoBack} className="back-btn">
            ← 返回上頁
          </button>
          <button onClick={handleGoHome} className="home-btn">
            🏠 回到首頁
          </button>
        </div>
      </div>
    </div>
  );
};

export default Support;
