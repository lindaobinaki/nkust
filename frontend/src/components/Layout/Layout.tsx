import React, { useState, useRef, useEffect } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import '../../styles/Layout.css';

const Layout: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const [activeDropdown, setActiveDropdown] = useState<string | null>(null);
  const dropdownRefs = useRef<{ [key: string]: HTMLDivElement | null }>({});

  const handleLogout = () => {
    logout();
  };

  const isActive = (path: string) => {
    return location.pathname === path ? 'nav-link active' : 'nav-link';
  };

  const toggleMobileMenu = () => {
    setIsMobileMenuOpen(!isMobileMenuOpen);
  };

  const closeMobileMenu = () => {
    setIsMobileMenuOpen(false);
  };

  const toggleDropdown = (dropdownName: string) => {
    setActiveDropdown(activeDropdown === dropdownName ? null : dropdownName);
  };

  const closeDropdown = () => {
    setActiveDropdown(null);
  };

  // 點擊外部關閉下拉選單
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (activeDropdown) {
        const dropdown = dropdownRefs.current[activeDropdown];
        if (dropdown && !dropdown.contains(event.target as Node)) {
          setActiveDropdown(null);
        }
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [activeDropdown]);

  // 檢查路徑是否屬於某个分類
  const isGroupActive = (paths: string[]) => {
    return paths.some(path => location.pathname === path);
  };

  return (
    <div className="layout">
      <header className="header">
        <div className="header-content">
          <h1 className="logo">校務系統</h1>
          
          {/* 桌面導航 */}
          <nav className="nav desktop-nav">
            <Link to="/dashboard" className={isActive('/dashboard')}>
              首頁
            </Link>
            <Link to="/profile" className={isActive('/profile')}>
              個人資料
            </Link>
            
            {/* 學習相關下拉選單 */}
            <div 
              className={`dropdown ${isGroupActive(['/schedule', '/grades', '/midwarning', '/english']) ? 'active' : ''}`}
              ref={el => dropdownRefs.current['learning'] = el}
            >
              <button 
                className="dropdown-trigger"
                onClick={() => toggleDropdown('learning')}
              >
                學習相關
                <span className={`dropdown-arrow ${activeDropdown === 'learning' ? 'open' : ''}`}>▼</span>
              </button>
              <div className={`dropdown-menu ${activeDropdown === 'learning' ? 'open' : ''}`}>
                <Link to="/schedule" className={isActive('/schedule')} onClick={closeDropdown}>
                  我的課表
                </Link>
                <Link to="/grades" className={isActive('/grades')} onClick={closeDropdown}>
                  成績查詢
                </Link>
                <Link to="/midwarning" className={isActive('/midwarning')} onClick={closeDropdown}>
                  期中預警
                </Link>
                <Link to="/english" className={isActive('/english')} onClick={closeDropdown}>
                  英語檢定
                </Link>
              </div>
            </div>

            {/* 服務申請下拉選單 */}
            <div 
              className={`dropdown ${isGroupActive(['/leaves', '/prove', '/payments', '/receipts']) ? 'active' : ''}`}
              ref={el => dropdownRefs.current['services'] = el}
            >
              <button 
                className="dropdown-trigger"
                onClick={() => toggleDropdown('services')}
              >
                服務申請
                <span className={`dropdown-arrow ${activeDropdown === 'services' ? 'open' : ''}`}>▼</span>
              </button>
              <div className={`dropdown-menu ${activeDropdown === 'services' ? 'open' : ''}`}>
                <Link to="/payments" className={isActive('/payments')} onClick={closeDropdown}>
                  繳費查詢
                </Link>
                <Link to="/receipts" className={isActive('/receipts')} onClick={closeDropdown}>
                  收據查詢
                </Link>
                <Link to="/leaves" className={isActive('/leaves')} onClick={closeDropdown}>
                  請假記錄
                </Link>
                <Link to="/prove" className={isActive('/prove')} onClick={closeDropdown}>
                  在學證明
                </Link>
              </div>
            </div>

            {/* 系統資訊下拉選單 */}
            <div 
              className={`dropdown ${isGroupActive(['/calendar', '/about', '/support']) ? 'active' : ''}`}
              ref={el => dropdownRefs.current['system'] = el}
            >
              <button 
                className="dropdown-trigger"
                onClick={() => toggleDropdown('system')}
              >
                系統資訊
                <span className={`dropdown-arrow ${activeDropdown === 'system' ? 'open' : ''}`}>▼</span>
              </button>
              <div className={`dropdown-menu ${activeDropdown === 'system' ? 'open' : ''}`}>
                <Link to="/calendar" className={isActive('/calendar')} onClick={closeDropdown}>
                  行事曆
                </Link>
                <Link to="/about" className={isActive('/about')} onClick={closeDropdown}>
                  關於系統
                </Link>
                <Link to="/support" className={isActive('/support')} onClick={closeDropdown}>
                  聯絡客服
                </Link>
              </div>
            </div>
          </nav>
          
          <div className="user-info">
            <span className="user-name">歡迎，{user?.name || user?.student_id}</span>
            <button onClick={handleLogout} className="logout-btn">
              登出
            </button>
            
            {/* 手機選單按鈕 */}
            <button 
              className="mobile-menu-btn"
              onClick={toggleMobileMenu}
              aria-label="開啟選單"
            >
              <span className={`hamburger ${isMobileMenuOpen ? 'open' : ''}`}>
                <span></span>
                <span></span>
                <span></span>
              </span>
            </button>
          </div>
        </div>
        
        {/* 手機導航選單 */}
        <nav className={`mobile-nav ${isMobileMenuOpen ? 'open' : ''}`}>
          <div className="mobile-nav-content">
            <Link 
              to="/dashboard" 
              className={isActive('/dashboard')}
              onClick={closeMobileMenu}
            >
              <i className="icon">🏠</i>
              首頁
            </Link>
            <Link 
              to="/profile" 
              className={isActive('/profile')}
              onClick={closeMobileMenu}
            >
              <i className="icon">👤</i>
              個人資料
            </Link>
            
            {/* 學習相關分組 */}
            <div className="mobile-nav-group">
              <div className="mobile-nav-group-title">
                <i className="icon">📚</i>
                學習相關
              </div>
              <Link 
                to="/schedule" 
                className={isActive('/schedule')}
                onClick={closeMobileMenu}
              >
                <i className="icon">📅</i>
                我的課表
              </Link>
              <Link 
                to="/grades" 
                className={isActive('/grades')}
                onClick={closeMobileMenu}
              >
                <i className="icon">📊</i>
                成績查詢
              </Link>
              <Link 
                to="/midwarning" 
                className={isActive('/midwarning')}
                onClick={closeMobileMenu}
              >
                <i className="icon">⚠️</i>
                期中預警
              </Link>
              <Link 
                to="/english" 
                className={isActive('/english')}
                onClick={closeMobileMenu}
              >
                <i className="icon">📚</i>
                英語檢定
              </Link>
            </div>

            {/* 服務申請分組 */}
            <div className="mobile-nav-group">
              <div className="mobile-nav-group-title">
                <i className="icon">📝</i>
                服務申請
              </div>
              <Link 
                to="/payments" 
                className={isActive('/payments')}
                onClick={closeMobileMenu}
              >
                <i className="icon">💳</i>
                繳費查詢
              </Link>
              <Link 
                to="/receipts" 
                className={isActive('/receipts')}
                onClick={closeMobileMenu}
              >
                <i className="icon">🧾</i>
                收據查詢
              </Link>
              <Link 
                to="/leaves" 
                className={isActive('/leaves')}
                onClick={closeMobileMenu}
              >
                <i className="icon">📝</i>
                請假記錄
              </Link>
              <Link 
                to="/prove" 
                className={isActive('/prove')}
                onClick={closeMobileMenu}
              >
                <i className="icon">📋</i>
                在學證明
              </Link>
            </div>

            {/* 系統資訊分組 */}
            <div className="mobile-nav-group">
              <div className="mobile-nav-group-title">
                <i className="icon">ℹ️</i>
                系統資訊
              </div>
              <Link 
                to="/calendar" 
                className={isActive('/calendar')}
                onClick={closeMobileMenu}
              >
                <i className="icon">📅</i>
                行事曆
              </Link>
              <Link 
                to="/about" 
                className={isActive('/about')}
                onClick={closeMobileMenu}
              >
                <i className="icon">ℹ️</i>
                關於系統
              </Link>
              <Link 
                to="/support" 
                className={isActive('/support')}
                onClick={closeMobileMenu}
              >
                <i className="icon">🎧</i>
                聯絡客服
              </Link>
            </div>
          </div>
        </nav>
        
        {/* 手機選單遮罩 */}
        {isMobileMenuOpen && (
          <div className="mobile-nav-overlay" onClick={closeMobileMenu}></div>
        )}
      </header>
      
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
};

export default Layout;
