import React from 'react';
import '../styles/RWDDemo.css';

const RWDDemo: React.FC = () => {
  return (
    <div className="rwd-demo">
      <div className="container">
        <header className="demo-header">
          <h1>響應式網站設計 (RWD) 示例</h1>
          <p>此頁面展示各種響應式組件在不同螢幕尺寸下的表現</p>
        </header>

        {/* 響應式卡片容器 */}
        <section className="demo-section">
          <h2>響應式卡片</h2>
          <div className="card-container">
            <div className="card stat-card">
              <div className="stat-icon">📊</div>
              <div className="stat-value">1,234</div>
              <div className="stat-label">總學生數</div>
            </div>
            <div className="card stat-card">
              <div className="stat-icon">📚</div>
              <div className="stat-value">56</div>
              <div className="stat-label">課程數量</div>
            </div>
            <div className="card stat-card">
              <div className="stat-icon">👨‍🏫</div>
              <div className="stat-value">89</div>
              <div className="stat-label">教師人數</div>
            </div>
          </div>
        </section>

        {/* 響應式表格 */}
        <section className="demo-section">
          <h2>響應式表格</h2>
          <div className="responsive-table-container">
            <table className="responsive-table">
              <thead>
                <tr>
                  <th>學號</th>
                  <th>姓名</th>
                  <th>系所</th>
                  <th>年級</th>
                  <th>狀態</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td data-label="學號">C113156001</td>
                  <td data-label="姓名">王小明</td>
                  <td data-label="系所">資訊工程系</td>
                  <td data-label="年級">三年級</td>
                  <td data-label="狀態">
                    <span className="status-badge status-success">在學</span>
                  </td>
                  <td data-label="操作">
                    <button className="touch-button">查看</button>
                  </td>
                </tr>
                <tr>
                  <td data-label="學號">C113156002</td>
                  <td data-label="姓名">李小華</td>
                  <td data-label="系所">電機工程系</td>
                  <td data-label="年級">二年級</td>
                  <td data-label="狀態">
                    <span className="status-badge status-warning">休學</span>
                  </td>
                  <td data-label="操作">
                    <button className="touch-button">查看</button>
                  </td>
                </tr>
                <tr>
                  <td data-label="學號">C113156003</td>
                  <td data-label="姓名">張小美</td>
                  <td data-label="系所">機械工程系</td>
                  <td data-label="年級">四年級</td>
                  <td data-label="狀態">
                    <span className="status-badge status-info">實習</span>
                  </td>
                  <td data-label="操作">
                    <button className="touch-button">查看</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        {/* 響應式表單 */}
        <section className="demo-section">
          <h2>響應式表單</h2>
          <div className="responsive-form">
            <div className="form-header">
              <h2>學生資料表單</h2>
              <p>請填寫以下資訊</p>
            </div>
            
            <div className="form-grid form-grid-2">
              <div className="form-field">
                <label className="form-label required">姓名</label>
                <input type="text" className="form-input" placeholder="請輸入姓名" />
              </div>
              <div className="form-field">
                <label className="form-label required">學號</label>
                <input type="text" className="form-input" placeholder="請輸入學號" />
              </div>
            </div>
            
            <div className="form-grid form-grid-3">
              <div className="form-field">
                <label className="form-label">系所</label>
                <select className="form-select">
                  <option value="">請選擇系所</option>
                  <option value="cs">資訊工程系</option>
                  <option value="ee">電機工程系</option>
                  <option value="me">機械工程系</option>
                </select>
              </div>
              <div className="form-field">
                <label className="form-label">年級</label>
                <select className="form-select">
                  <option value="">請選擇年級</option>
                  <option value="1">一年級</option>
                  <option value="2">二年級</option>
                  <option value="3">三年級</option>
                  <option value="4">四年級</option>
                </select>
              </div>
              <div className="form-field">
                <label className="form-label">班級</label>
                <input type="text" className="form-input" placeholder="請輸入班級" />
              </div>
            </div>
            
            <div className="form-field">
              <label className="form-label">備註</label>
              <textarea className="form-textarea" placeholder="請輸入備註資訊"></textarea>
            </div>
            
            <div className="form-actions">
              <button type="button" className="form-button form-button-outline">取消</button>
              <button type="submit" className="form-button form-button-primary">送出</button>
            </div>
          </div>
        </section>

        {/* 響應式按鈕組 */}
        <section className="demo-section">
          <h2>響應式按鈕</h2>
          <div className="button-grid">
            <button className="btn btn-primary">主要按鈕</button>
            <button className="btn btn-secondary">次要按鈕</button>
            <button className="btn btn-outline">外框按鈕</button>
            <button className="touch-button">觸控按鈕</button>
            <button className="touch-button touch-button-secondary">次要觸控按鈕</button>
            <button className="touch-button touch-button-outline">外框觸控按鈕</button>
          </div>
        </section>

        {/* 工具類別示例 */}
        <section className="demo-section">
          <h2>響應式工具類別</h2>
          <div className="grid grid-cols-1 tablet-grid-cols-2 desktop-grid-cols-3">
            <div className="card">
              <h3>桌面: 1/3 寬度</h3>
              <p>平板: 1/2 寬度</p>
              <p>手機: 全寬度</p>
            </div>
            <div className="card">
              <h3>響應式間距</h3>
              <p className="p-2 mobile-p-1">內邊距會在手機上縮小</p>
            </div>
            <div className="card">
              <h3>響應式字體</h3>
              <p className="text-lg mobile-text-md">字體大小會自動調整</p>
            </div>
          </div>
        </section>

        {/* 顯示/隱藏示例 */}
        <section className="demo-section">
          <h2>響應式顯示/隱藏</h2>
          <div className="demo-visibility">
            <div className="card visible-desktop hidden-mobile">
              <h3>桌面版專用內容</h3>
              <p>此內容只在桌面版顯示</p>
            </div>
            <div className="card visible-mobile hidden-desktop">
              <h3>手機版專用內容</h3>
              <p>此內容只在手機版顯示</p>
            </div>
            <div className="card visible-tablet">
              <h3>平板版專用內容</h3> 
              <p>此內容只在平板版顯示</p>
            </div>
          </div>
        </section>
      </div>

      {/* 浮動操作按鈕 */}
      <button className="fab" title="回到頂部">
        ↑
      </button>

      {/* 底部導航（手機版） */}
      <nav className="mobile-bottom-nav">
        <div className="mobile-bottom-nav-items">
          <a href="#" className="mobile-nav-item active">
            <div className="mobile-nav-icon">🏠</div>
            <div className="mobile-nav-label">首頁</div>
          </a>
          <a href="#" className="mobile-nav-item">
            <div className="mobile-nav-icon">📊</div>
            <div className="mobile-nav-label">成績</div>
          </a>
          <a href="#" className="mobile-nav-item">
            <div className="mobile-nav-icon">📅</div>
            <div className="mobile-nav-label">課表</div>
          </a>
          <a href="#" className="mobile-nav-item">
            <div className="mobile-nav-icon">⚠️</div>
            <div className="mobile-nav-label">預警</div>
          </a>
          <a href="#" className="mobile-nav-item">
            <div className="mobile-nav-icon">👤</div>
            <div className="mobile-nav-label">個人</div>
          </a>
        </div>
      </nav>
    </div>
  );
};

export default RWDDemo;
