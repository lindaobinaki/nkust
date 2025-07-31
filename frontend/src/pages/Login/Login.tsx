import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import ConnectionDiagnostic from '../../components/ConnectionDiagnostic/ConnectionDiagnostic';
import Disclaimer from '../../components/Disclaimer/Disclaimer';
import loginGif from './pwpks2a80bj31.gif';
import '../../styles/Login.css';

const Login: React.FC = () => {
  const [studentId, setStudentId] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [loginStatus, setLoginStatus] = useState('');
  const [showDiagnostic, setShowDiagnostic] = useState(false);
  const [showDisclaimer, setShowDisclaimer] = useState(false);
  const [isLocalhost, setIsLocalhost] = useState(false);
  const { login, user, sessionVerified } = useAuth();
  const navigate = useNavigate();

  // 檢查是否為本地主機訪問
  useEffect(() => {
    const checkIfLocalhost = () => {
      const hostname = window.location.hostname;
      const isLocal = hostname === 'localhost' || 
                     hostname === '127.0.0.1' || 
                     hostname === '::1';
      setIsLocalhost(isLocal);
    };
    
    checkIfLocalhost();
  }, []);

  // 如果用戶已經登入且會話已驗證，直接導向儀表板
  useEffect(() => {
    if (user && sessionVerified) {
      navigate('/dashboard', { replace: true });
    }
  }, [user, sessionVerified, navigate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    setLoginStatus('正在登入...');

    try {
      setLoginStatus('驗證帳號密碼中 請不要退出...');
      const result = await login(studentId, password);
      
      setLoginStatus('獲取用戶資訊中...');
      
      // 檢查是否有詳細資訊
      if (result.detailed_info) {
        setLoginStatus('✅ 用戶資訊已自動獲取');
        console.log('詳細用戶資訊:', result.detailed_info);
      } else {
        setLoginStatus('⚠️ 基本登入成功，詳細資訊將稍後獲取');
      }
      
      setTimeout(() => {
        navigate('/dashboard');
      }, 1500);
    } catch (error: any) {
      // 優先從 response.data.detail 取得錯誤訊息，因為後端返回的詳細錯誤在這裡
      let errorMessage = error.response?.data?.detail?.message || 
                        error.response?.data?.message || 
                        error.message || 
                        '登入失敗，請檢查學號或密碼';
      
      // 調試資訊
      console.log('🔍 登入錯誤調試資訊:', {
        errorMessage,
        status: error.response?.status,
        data: error.response?.data,
        passwordExpired: error.response?.data?.detail?.password_expired,
        fullError: error
      });
      
      // 密碼過期處理 - 完全阻止登入
      if (errorMessage.includes('密碼已過期') || 
          errorMessage.includes('🔒') ||
          (error.response?.status === 403 && error.response?.data?.detail?.password_expired)) {
        
        const expiredMessage = '🔒 密碼已過期，無法登入\n\n您的密碼已超過 90 天期限，必須先更換密碼。\n\n請執行以下步驟：\n1. 前往 https://webap.nkust.edu.tw/nkust/\n2. 使用現有帳號密碼登入校務系統\n3. 系統會自動提示更換密碼\n4. 完成密碼更換後回到本系統重新登入\n\n⚠️ 在更換密碼前，您無法使用本系統任何功能。';
        
        console.log('🔒 設置密碼過期錯誤訊息:', expiredMessage);
        setError(expiredMessage);
        setLoginStatus('🔒 密碼過期 - 需要更換密碼');
        setIsLoading(false);  // 立即停止載入狀態
        return; // 完全停止登入流程，不執行導航
        
      } else if (errorMessage.includes('系統存取權限檢查失敗') || 
                 (error.response?.status === 503 && error.response?.data?.detail?.validation_errors)) {
        setError(errorMessage);
        setLoginStatus('❌ 系統驗證失敗');
      } else {
        // 一般錯誤處理
        // 如果是網路相關錯誤且在本地環境，建議使用診斷工具
        if (isLocalhost && (errorMessage.includes('網路連接失敗') || 
            errorMessage.includes('timeout') || 
            errorMessage.includes('fetch'))) {
          errorMessage += '\n\n💡 如果持續出現連接問題，請聯絡管理人';
        }
        
        setError(errorMessage);
        setLoginStatus('❌ 登入失敗');
      }
    } finally {
      // finally 塊中不需要條件檢查，因為密碼過期情況已經在 catch 中 return 了
      setIsLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-container">        <div className="login-header">
          <h1>高科校務系統</h1>
          <h2>輸入校務系統的學號和密碼進行登入</h2>
          <div className="login-gif-container">
            <img src={loginGif} alt="登入動畫" className="login-gif" />
          </div>
        </div>
        <form onSubmit={handleSubmit} className="login-form">
          {error && <div className="error-message">{error}</div>}
          {loginStatus && !error && (
            <div className="status-message">
              {loginStatus}
            </div>
          )}          <div className="form-group">
            <label htmlFor="studentId">學號</label>
            <input
              type="text"
              id="studentId"
              value={studentId}
              onChange={(e) => {
                const value = e.target.value;
                // 自動將首字母轉換為大寫
                if (value.length > 0) {
                  const firstChar = value.charAt(0).toUpperCase();
                  const restChars = value.slice(1);
                  setStudentId(firstChar + restChars);
                } else {
                  setStudentId(value);
                }
              }}
              required
              disabled={isLoading}
              placeholder="請輸入學號"
            />
          </div>
          <div className="form-group">
            <label htmlFor="password">密碼</label>
            <input
              type="password"
              id="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              disabled={isLoading}
              placeholder="請輸入密碼(注意 如果密碼為身份證字號 首字母為大寫)"
            />
          </div>          
          <div className="form-buttons">
            <button type="submit" className="login-btn" disabled={isLoading}>
              {isLoading ? '登入中...' : '登入'}
            </button>
          </div>
        </form><div className="login-footer">
          <p>
            如果忘記密碼，請聯絡學校相關單位重設密碼。
          </p>
          
          {/* 免責聲明按鈕 */}
          <div className="disclaimer-section">
            <button 
              type="button"
              onClick={() => setShowDisclaimer(true)}
              className="disclaimer-btn"
              disabled={isLoading}
            >
              📄 使用者免責聲明
            </button>
            <span className="disclaimer-hint">
              請詳閱使用條款與免責聲明
            </span>
          </div>
          
          {/* 只有在本地主機環境下才顯示診斷工具 */}
          {isLocalhost && (
            <div className="diagnostic-tools">
              <button 
                type="button"
                onClick={() => setShowDiagnostic(true)}
                className="diagnostic-btn"
                disabled={isLoading}
              >
                🔧 連接診斷
              </button>
              <span className="diagnostic-hint">
                連接有問題？點擊診斷網路狀態
              </span>
            </div>
          )}
        </div>
      </div>
        {showDiagnostic && isLocalhost && (
        <ConnectionDiagnostic onClose={() => setShowDiagnostic(false)} />
      )}
      
      {/* 免責聲明彈出視窗 */}
      <Disclaimer 
        isOpen={showDisclaimer} 
        onClose={() => setShowDisclaimer(false)} 
      />
    </div>
  );
};

export default Login;
