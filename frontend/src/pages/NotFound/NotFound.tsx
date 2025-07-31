import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import '../../styles/NotFound.css';

const NotFound: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();

  const handleGoHome = () => {
    // 如果用戶已登入，導向 Dashboard，否則導向登入頁面
    if (user) {
      navigate('/dashboard');
    } else {
      navigate('/login');
    }
  };

  const handleGoBack = () => {
    // 檢查瀏覽器歷史記錄，如果只有一個頁面或上一頁也是 NotFound，則導向首頁
    if (window.history.length <= 2) {
      handleGoHome();
    } else {
      // 檢查 referrer 是否存在且不是 NotFound 頁面
      const referrer = document.referrer;
      if (referrer && !referrer.includes('/NotFound')) {
        navigate(-1);
      } else {
        handleGoHome();
      }
    }
  };

  return (
    <div className="not-found-container">
      <div className="not-found-content">        
        <div className="error-animation">
          <div className="error-number">4</div>
          <div className="error-number middle">0</div>
          <div className="error-number">4</div>
        </div>
          <div className="center-image">
          <img 
            src="/404-image.jpg" 
            alt="404錯誤" 
            className="not-found-image"
          />
        </div>
        
        <div className="error-message">
          <h1>找不到頁面</h1>
          <p>抱歉，您訪問的頁面不存在或已被移除。</p>
        </div>

        <div className="error-actions">
          <button 
            className="btn-primary" 
            onClick={handleGoHome}
          >
            🏠 回到首頁
          </button>
          <button 
            className="btn-secondary" 
            onClick={handleGoBack}
          >
            ← 返回上頁
          </button>
        </div>

        <div className="error-illustration">
          <div className="floating-elements">
            <div className="element element-1">📚</div>
            <div className="element element-2">🎓</div>
            <div className="element element-3">📝</div>
            <div className="element element-4">🏫</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default NotFound;
