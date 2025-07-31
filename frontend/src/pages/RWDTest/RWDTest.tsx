import React from 'react';
import '../styles/responsive.css';
import '../styles/RWDTest.css';

const RWDTest: React.FC = () => {
  return (
    <div className="rwd-test-page">
      <div className="container">
        <header className="rwd-test-header">
          <h1>響應式設計測試頁面</h1>
          <p>調整瀏覽器視窗大小以測試響應式效果</p>
        </header>

        {/* 響應式網格測試 */}
        <section className="test-section">
          <h2>響應式網格系統</h2>
          <div className="grid grid-cols-4 tablet-grid-cols-2 mobile-grid-cols-1">
            <div className="card">
              <h3>卡片 1</h3>
              <p>桌面 4列 / 平板 2列 / 手機 1列</p>
            </div>
            <div className="card">
              <h3>卡片 2</h3>
              <p>自動適應螢幕大小</p>
            </div>
            <div className="card">
              <h3>卡片 3</h3>
              <p>觸控友好的設計</p>
            </div>
            <div className="card">
              <h3>卡片 4</h3>
              <p>現代化的外觀</p>
            </div>
          </div>
        </section>

        {/* 響應式表格測試 */}
        <section className="test-section">
          <h2>響應式表格</h2>
          <div className="responsive-table-container">
            <table className="responsive-table">
              <thead>
                <tr>
                  <th>科目</th>
                  <th>分數</th>
                  <th>學分</th>
                  <th>等第</th>
                  <th>備註</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td data-label="科目">計算機程式設計</td>
                  <td data-label="分數">95</td>
                  <td data-label="學分">3</td>
                  <td data-label="等第">A+</td>
                  <td data-label="備註">優秀</td>
                </tr>
                <tr>
                  <td data-label="科目">資料結構與演算法</td>
                  <td data-label="分數">88</td>
                  <td data-label="學分">3</td>
                  <td data-label="等第">A</td>
                  <td data-label="備註">良好</td>
                </tr>
                <tr>
                  <td data-label="科目">網頁程式設計</td>
                  <td data-label="分數">92</td>
                  <td data-label="學分">2</td>
                  <td data-label="等第">A+</td>
                  <td data-label="備註">優秀</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        {/* 響應式表單測試 */}
        <section className="test-section">
          <h2>響應式表單</h2>
          <form className="responsive-form">
            <div className="form-group">
              <label htmlFor="name">姓名</label>
              <input type="text" id="name" name="name" placeholder="請輸入姓名" />
            </div>
            <div className="form-group">
              <label htmlFor="email">電子郵件</label>
              <input type="email" id="email" name="email" placeholder="請輸入電子郵件" />
            </div>
            <div className="form-group">
              <label htmlFor="semester">學期</label>
              <select id="semester" name="semester">
                <option value="">請選擇學期</option>
                <option value="113-1">113學年度第1學期</option>
                <option value="113-2">113學年度第2學期</option>
                <option value="114-1">114學年度第1學期</option>
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="message">訊息</label>
              <textarea id="message" name="message" rows={4} placeholder="請輸入訊息"></textarea>
            </div>
            <button type="submit" className="btn btn-primary">送出</button>
          </form>
        </section>

        {/* 響應式導航測試 */}
        <section className="test-section">
          <h2>響應式導航</h2>
          <nav className="mobile-nav-demo">
            <div className="mobile-nav-header">
              <span>導航選單</span>
              <button className="mobile-menu-toggle">☰</button>
            </div>
            <ul className="mobile-nav-list">
              <li><a href="#home">首頁</a></li>
              <li><a href="#grades">成績查詢</a></li>
              <li><a href="#schedule">課表查詢</a></li>
              <li><a href="#midwarning">期中預警</a></li>
              <li><a href="#leaves">請假記錄</a></li>
            </ul>
          </nav>
        </section>

        {/* 響應式斷點說明 */}
        <section className="test-section">
          <h2>響應式斷點</h2>
          <div className="breakpoint-info">
            <div className="breakpoint-item visible-mobile">
              <span className="breakpoint-label">手機</span>
              <span className="breakpoint-range">&lt; 768px</span>
            </div>
            <div className="breakpoint-item visible-tablet">
              <span className="breakpoint-label">平板</span>
              <span className="breakpoint-range">768px - 1023px</span>
            </div>
            <div className="breakpoint-item visible-desktop">
              <span className="breakpoint-label">桌面</span>
              <span className="breakpoint-range">&gt;= 1024px</span>
            </div>
          </div>
        </section>

        {/* 觸控優化測試 */}
        <section className="test-section">
          <h2>觸控優化</h2>
          <div className="touch-demo">
            <button className="btn btn-primary">主要按鈕</button>
            <button className="btn btn-secondary">次要按鈕</button>
            <button className="btn btn-success">成功按鈕</button>
            <button className="btn btn-warning">警告按鈕</button>
            <button className="btn btn-error">錯誤按鈕</button>
          </div>
        </section>
      </div>
    </div>
  );
};

export default RWDTest;
