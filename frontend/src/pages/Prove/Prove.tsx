import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { API_CONFIG } from '../../config/apiConfig';
import '../../styles/Prove.css';

interface ProveApplication {
  application_id?: string;
  prove_type: string;
  apply_date: string;
  status: string;
  fee?: string;
  copies?: number;
  purpose?: string;
  notes?: string;
}

interface ProveData {
  applications: ProveApplication[];
  applications_count: number;
  available_types: string[];
  semester_info: {
    academic_year?: string;
    semester?: string;
    student_id?: string;
    student_name?: string;
  };
  table_found: boolean;
  extraction_time: string;
  last_updated: string;
  pdf_url?: string;
}

const Prove: React.FC = () => {
  const { user } = useAuth();
  const [proveData, setProveData] = useState<ProveData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 取得在學證明申請記錄（當前學期）
  const fetchProveData = useCallback(async () => {
    if (!user?.student_id) {
      setError('請先登入');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // 直接取得當前學期的資料
      const apiBaseUrl = API_CONFIG.getApiBaseUrl();
      const response = await fetch(`${apiBaseUrl}/api/prove/current/${user.student_id}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (result.success) {
        setProveData(result.data);
        console.log('🔍 前端接收到的證明文件資料:', result.data);
        console.log('📄 PDF URL:', result.data.pdf_url);
      } else {
        setError(result.message || '獲取在學證明申請記錄失敗');
      }
    } catch (err) {
      console.error('獲取在學證明申請記錄錯誤:', err);
      setError(err instanceof Error ? err.message : '獲取資料時發生錯誤');
    } finally {
      setLoading(false);
    }
  }, [user?.student_id]);

  // 初始載入
  useEffect(() => {
    fetchProveData();
  }, [fetchProveData]);

  return (
    <div className="prove-page">

      {/* 載入狀態 */}
      {loading && (
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <p>正在載入在學證明申請記錄...</p>
        </div>
      )}

      {/* 錯誤訊息 */}
      {error && (
        <div className="error-container">
          <div className="error-message">
            <span className="error-icon">⚠️</span>
            <p>{error}</p>
            <button onClick={fetchProveData} className="retry-btn">
              重新載入
            </button>
          </div>
        </div>
      )}

      {/* 證明申請記錄內容 */}
      {!loading && !error && proveData && (
        <div className="prove-content">

          {/* PDF 證明文件檢視器 */}
          {proveData.pdf_url && (
            <div className="pdf-viewer-section">
              <h3>在學證明文件</h3>
              <div className="pdf-container">
                <div className="pdf-viewer">
                  <iframe
                    src={`${API_CONFIG.getApiBaseUrl()}/api/prove/pdf/${user?.student_id}?pdf_path=${encodeURIComponent(proveData.pdf_url.includes('/ag_pro/') ? proveData.pdf_url.split('/ag_pro/')[1] : proveData.pdf_url.split('nkust/')[1])}`}
                    width="100%"
                    height="800px"
                    title="證明文件預覽"
                    style={{ border: 'none', background: 'white' }}
                  >
                    <p className="pdf-fallback">
                      您的瀏覽器不支援 iframe 預覽。
                      <a 
                        href={`${API_CONFIG.getApiBaseUrl()}/api/prove/pdf/${user?.student_id}?pdf_path=${encodeURIComponent(proveData.pdf_url.includes('/ag_pro/') ? proveData.pdf_url.split('/ag_pro/')[1] : proveData.pdf_url.split('nkust/')[1])}`}
                        target="_blank" 
                        rel="noopener noreferrer"
                      >
                        點擊此處下載 PDF 文件
                      </a>
                    </p>
                  </iframe>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Prove;
