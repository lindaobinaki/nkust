import React, { useState, useEffect, useCallback } from 'react';
import { apiService } from '../../services/api';

interface ConnectionDiagnosticProps {
  onClose: () => void;
}

interface DiagnosticResult {
  test: string;
  status: 'pending' | 'success' | 'warning' | 'error';
  message: string;
  details?: string;
}

const ConnectionDiagnostic: React.FC<ConnectionDiagnosticProps> = ({ onClose }) => {
  const [results, setResults] = useState<DiagnosticResult[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [currentTest, setCurrentTest] = useState<string>('');

  const updateResult = (testName: string, status: DiagnosticResult['status'], message: string, details?: string) => {
    setResults(prev => {
      const newResults = [...prev];
      const existingIndex = newResults.findIndex(r => r.test === testName);
      const result: DiagnosticResult = { test: testName, status, message, details };
      
      if (existingIndex >= 0) {
        newResults[existingIndex] = result;
      } else {
        newResults.push(result);
      }
      
      return newResults;
    });
  };

  const runDiagnostics = useCallback(async () => {
    setIsRunning(true);
    setResults([]);

    // 1. 檢查瀏覽器支援
    setCurrentTest('瀏覽器相容性檢查');
    updateResult('瀏覽器相容性檢查', 'pending', '檢查中...');
    
    const browserSupport = {
      fetch: typeof fetch !== 'undefined',
      promises: typeof Promise !== 'undefined',
      localStorage: typeof localStorage !== 'undefined'
    };

    if (browserSupport.fetch && browserSupport.promises && browserSupport.localStorage) {
      updateResult('瀏覽器相容性檢查', 'success', '瀏覽器完全支援所需功能');
    } else {
      updateResult('瀏覽器相容性檢查', 'error', '瀏覽器不完全支援所需功能', 
        `Fetch: ${browserSupport.fetch ? '✅' : '❌'}, Promises: ${browserSupport.promises ? '✅' : '❌'}, LocalStorage: ${browserSupport.localStorage ? '✅' : '❌'}`);
    }

    // 2. API URL 檢查
    setCurrentTest('API URL 配置檢查');
    updateResult('API URL 配置檢查', 'pending', '檢查中...');
    
    const apiUrl = apiService.getBaseURL();
    updateResult('API URL 配置檢查', 'success', `API URL: ${apiUrl}`, 
      `當前主機: ${window.location.hostname}:${window.location.port}`);

    // 3. 基本連接測試
    setCurrentTest('基本連接測試');
    updateResult('基本連接測試', 'pending', '測試伺服器連接...');
    
    try {
      const baseUrl = apiUrl.replace('/api', '');
      const response = await fetch(baseUrl, { 
        method: 'GET',
        mode: 'cors',
        headers: { 'Content-Type': 'application/json' }
      });
      
      if (response.ok) {
        const data = await response.json();
        updateResult('基本連接測試', 'success', '伺服器連接正常', 
          `回應: ${JSON.stringify(data)}`);
      } else {
        updateResult('基本連接測試', 'warning', `伺服器回應異常 (${response.status})`, 
          `狀態: ${response.status} ${response.statusText}`);
      }
    } catch (error) {
      updateResult('基本連接測試', 'error', '無法連接到伺服器', 
        error instanceof Error ? error.message : String(error));
    }

    // 4. 健康檢查測試
    setCurrentTest('健康檢查測試');
    updateResult('健康檢查測試', 'pending', '測試健康檢查端點...');
    
    try {
      const isHealthy = await apiService.testConnection();
      if (isHealthy) {
        updateResult('健康檢查測試', 'success', '健康檢查通過');
      } else {
        updateResult('健康檢查測試', 'error', '健康檢查失敗');
      }
    } catch (error) {
      updateResult('健康檢查測試', 'error', '健康檢查異常', 
        error instanceof Error ? error.message : String(error));
    }

    // 5. CORS 測試
    setCurrentTest('CORS 配置測試');
    updateResult('CORS 配置測試', 'pending', '測試跨域設定...');
    
    try {
      const testUrl = apiUrl.replace('/api', '/test-cors');
      const response = await fetch(testUrl, {
        method: 'GET',
        mode: 'cors',
        headers: { 'Content-Type': 'application/json' }
      });
      
      if (response.ok) {
        updateResult('CORS 配置測試', 'success', 'CORS 設定正常');
      } else {
        updateResult('CORS 配置測試', 'warning', `CORS 測試回應異常 (${response.status})`);
      }
    } catch (error) {
      updateResult('CORS 配置測試', 'error', 'CORS 設定有問題', 
        error instanceof Error ? error.message : String(error));
    }    setCurrentTest('');
    setIsRunning(false);
  }, []);
  useEffect(() => {
    runDiagnostics();
  }, [runDiagnostics]);

  const getStatusIcon = (status: DiagnosticResult['status']) => {
    switch (status) {
      case 'pending': return '🔄';
      case 'success': return '✅';
      case 'warning': return '⚠️';
      case 'error': return '❌';
      default: return '❓';
    }
  };

  const getStatusColor = (status: DiagnosticResult['status']) => {
    switch (status) {
      case 'pending': return '#ffa500';
      case 'success': return '#4caf50';
      case 'warning': return '#ff9800';
      case 'error': return '#f44336';
      default: return '#666';
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0,0,0,0.7)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 9999
    }}>
      <div style={{
        backgroundColor: 'white',
        borderRadius: '8px',
        padding: '24px',
        maxWidth: '600px',
        width: '90%',
        maxHeight: '80%',
        overflow: 'auto',
        boxShadow: '0 4px 20px rgba(0,0,0,0.3)'
      }}>
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '20px',
          borderBottom: '1px solid #eee',
          paddingBottom: '16px'
        }}>
          <h2 style={{ margin: 0, color: '#333' }}>🔍 連接診斷</h2>
          <button 
            onClick={onClose}
            style={{
              background: 'none',
              border: 'none',
              fontSize: '24px',
              cursor: 'pointer',
              color: '#666'
            }}
          >
            ×
          </button>
        </div>

        {isRunning && currentTest && (
          <div style={{
            backgroundColor: '#f0f8ff',
            padding: '12px',
            borderRadius: '4px',
            marginBottom: '16px',
            border: '1px solid #87ceeb'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span>🔄</span>
              <span>正在執行: {currentTest}</span>
            </div>
          </div>
        )}

        <div style={{ marginBottom: '20px' }}>
          {results.map((result, index) => (
            <div 
              key={index}
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: '12px',
                padding: '12px',
                borderRadius: '4px',
                marginBottom: '8px',
                backgroundColor: result.status === 'error' ? '#ffebee' : 
                                result.status === 'warning' ? '#fff8e1' :
                                result.status === 'success' ? '#e8f5e8' : '#f5f5f5'
              }}
            >
              <span style={{ fontSize: '20px', flexShrink: 0 }}>
                {getStatusIcon(result.status)}
              </span>
              <div style={{ flex: 1 }}>
                <div style={{ 
                  fontWeight: 'bold', 
                  color: getStatusColor(result.status),
                  marginBottom: '4px'
                }}>
                  {result.test}
                </div>
                <div style={{ color: '#666', marginBottom: '4px' }}>
                  {result.message}
                </div>
                {result.details && (
                  <div style={{ 
                    fontSize: '12px', 
                    color: '#888',
                    backgroundColor: '#f9f9f9',
                    padding: '8px',
                    borderRadius: '4px',
                    fontFamily: 'monospace'
                  }}>
                    {result.details}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        <div style={{
          display: 'flex',
          gap: '12px',
          justifyContent: 'flex-end',
          borderTop: '1px solid #eee',
          paddingTop: '16px'
        }}>
          <button 
            onClick={runDiagnostics}
            disabled={isRunning}
            style={{
              padding: '8px 16px',
              border: '1px solid #007bff',
              backgroundColor: isRunning ? '#ccc' : '#007bff',
              color: 'white',
              borderRadius: '4px',
              cursor: isRunning ? 'not-allowed' : 'pointer'
            }}
          >
            {isRunning ? '🔄 診斷中...' : '🔄 重新診斷'}
          </button>
          <button 
            onClick={onClose}
            style={{
              padding: '8px 16px',
              border: '1px solid #6c757d',
              backgroundColor: '#6c757d',
              color: 'white',
              borderRadius: '4px',
              cursor: 'pointer'
            }}
          >
            關閉
          </button>
        </div>

        {!isRunning && (
          <div style={{
            marginTop: '16px',
            padding: '12px',
            backgroundColor: '#f8f9fa',
            borderRadius: '4px',
            fontSize: '14px',
            color: '#666'
          }}>
            <strong>💡 故障排除建議：</strong>
            <ul style={{ margin: '8px 0', paddingLeft: '20px' }}>
              <li>如果基本連接失敗，請檢查伺服器IP和端口設定</li>
              <li>如果CORS錯誤，請確認後端允許您的域名</li>
              <li>在企業網路中，可能需要配置代理伺服器</li>
              <li>防火牆可能阻擋8000端口，請聯繫網路管理員</li>
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};

export default ConnectionDiagnostic;
