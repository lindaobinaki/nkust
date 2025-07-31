import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { usePaymentsScript } from '../../script/paymentsScript';
import { PaymentItem } from '../../services/api';
import '../../styles/Payments.css';

const Payments: React.FC = () => {
  const { user } = useAuth(); // 透過 AuthContext 獲取用戶資訊
  const [selectedPayment, setSelectedPayment] = useState<{item: PaymentItem, url: string} | null>(null);
  const [loadingPaymentUrl, setLoadingPaymentUrl] = useState<string | null>(null);
  
  const {
    // State
    paymentsData,
    paymentStatus,
    isLoading,
    error,
    selectedSemester,
    
    // HTML 查看相關狀態
    htmlViewUrl,
    htmlViewTitle,
    showHtmlViewer,
    setHtmlViewUrl,
    setShowHtmlViewer,
    
    // PDF 查看相關狀態
    pdfViewUrl,
    pdfViewTitle,
    showPdfViewer,
    closePdfViewer,
    
    // Handlers
    handleRefresh,
    handleViewHtml,
    closeHtmlViewer,
    
    // Utils
    renderPaymentsTable,
    hasOverduePayments,
    hasUnpaidPayments,
  } = usePaymentsScript();

  // 處理重新查詢
  const handleRefreshData = () => {
    handleRefresh();
  };

  // 檢查用戶是否已登入
  if (!user?.student_id) {
    return (
      <div className="payments-container">
        <div className="payments-header">
          <h1>💳 繳費查詢</h1>
        </div>
        <div className="error-container">
          <div className="error-message">
            <h3>請先登入</h3>
            <p>您需要先登入才能查詢繳費記錄</p>
          </div>
        </div>
      </div>
    );
  }

  // 渲染載入中狀態
  if (isLoading) {
    return (
      <div className="payments-container">
        <div className="payments-header">
          <h1>💳 繳費查詢</h1>
        </div>
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <p>正在查詢繳費記錄...</p>
        </div>
      </div>
    );
  }

  // 渲染錯誤狀態
  if (error) {
    return (
      <div className="payments-container">
        <div className="payments-header">
          <h1>💳 繳費查詢</h1>
        </div>
        <div className="error-container">
          <div className="error-message">
            <h3>查詢失敗</h3>
            <p>{error}</p>
            <button onClick={handleRefreshData} className="retry-button">
              重新查詢
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 處理繳費單查看（顯示在 iframe 中）
  const handleViewPayment = async (paymentItem: PaymentItem) => {
    try {
      console.log('🔗 開始載入繳費單到 iframe:', paymentItem);
      setLoadingPaymentUrl(paymentItem.fee_code || paymentItem.fee_name || 'loading');
      
      // 使用現有的 handleViewHtml 函數獲取 URL 並直接顯示
      await handleViewHtml(paymentItem);
      console.log('✅ 繳費單查看器已啟動');
      
    } catch (error) {
      console.error('❌ 載入繳費單失敗:', error);
      alert('繳費單載入功能暫時無法使用，請稍後再試');
    } finally {
      setLoadingPaymentUrl(null);
    }
  };

  // 處理繳費單下載
  const handleDownloadPayment = async () => {
    if (selectedPayment) {
      try {
        // 在新視窗開啟繳費單 URL
        if (htmlViewUrl) {
          window.open(htmlViewUrl, '_blank');
        } else {
          alert('無法獲取下載連結，請稍後再試');
        }
      } catch (error) {
        console.error('❌ 獲取下載連結失敗:', error);
        alert('下載功能暫時無法使用，請稍後再試');
      }
    }
  };

  // 關閉繳費單檢視器
  const handleClosePaymentViewer = () => {
    if (selectedPayment && selectedPayment.url.startsWith('blob:')) {
      // 清理 blob URL 以釋放記憶體
      URL.revokeObjectURL(selectedPayment.url);
    }
    setSelectedPayment(null);
    closeHtmlViewer(); // 同時關閉原有的 HTML 檢視器
  };

  // 渲染狀態警告
  const renderAlerts = () => {
    const alerts = [];

    if (hasOverduePayments()) {
      alerts.push(
        <div key="overdue" className="alert alert-danger">
          <span className="alert-icon">🚨</span>
          <div>
            <strong>繳費已逾期！</strong>
            <br />
            您有逾期未繳的費用，請儘快處理。
          </div>
        </div>
      );
    } else if (hasUnpaidPayments()) {
      alerts.push(
        <div key="unpaid" className="alert alert-warning">
          <span className="alert-icon">⚠️</span>
          <div>
            <strong>有未繳費用</strong>
            <br />
            請注意繳費期限，避免產生滯納金。
          </div>
        </div>
      );
    }

    if (paymentStatus?.payment_status === '已完成繳費') {
      alerts.push(
        <div key="completed" className="alert alert-success">
          <span className="alert-icon">✅</span>
          <div>
            <strong>恭喜！所有費用已完成繳納</strong>
            <br />
            您本學期的所有費用都已繳清。
          </div>
        </div>
      );
    }

    return alerts.length > 0 ? (
      <div className="payment-alerts">
        {alerts}
      </div>
    ) : null;
  };

  return (
    <div className="payments-container">
      <div className="payments-header">
        <h1>💳 繳費查詢</h1>
        <div style={{ marginTop: '10px' }}>
          <button 
            onClick={() => {
              const testUrl = `http://localhost:8000/api/payments/test_payment_content/${user?.student_id}?fee_name=學生會費`;
              setHtmlViewUrl(testUrl);
              setShowHtmlViewer(true);
            }}
            style={{
              padding: '8px 16px',
              backgroundColor: '#28a745',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '14px',
              marginRight: '10px'
            }}
          >
            🧪 測試 iframe 顯示
          </button>
        </div>
      </div>

      {/* 學期選擇器 - 已禁用，直接顯示當前學期繳費記錄 */}
      {/* 
      <SemesterSelector
        academicYear={selectedSemester.academic_year}
        semester={selectedSemester.semester}
        onSemesterChange={handleSemesterChange}
        disabled={isLoading}
      />
      */}

      {/* 繳費摘要 */}
      <div className="payments-summary">
        <h3>💳 繳費記錄摘要</h3>
        <div className="summary-cards">
          <div className="summary-card">
            <div className="card-icon">📊</div>
            <div className="card-content">
              <div className="card-label">繳費項目數</div>
              <div className="card-value">{(renderPaymentsTable()?.length || 0)} 項</div>
            </div>
          </div>
        </div>
      </div>

      {/* 繳費記錄內容 */}
      <div className="payments-content">
        {!paymentsData || !renderPaymentsTable() || (renderPaymentsTable()?.length || 0) === 0 ? (
          <div className="no-data-container">
            <div className="no-data-message">
              <h3>📭 暫無繳費記錄</h3>
              <p>目前沒有找到任何繳費記錄</p>
              <p>請嘗試切換學期或重新整理頁面</p>
            </div>
          </div>
        ) : (
          <>
            {/* 狀態警告 */}
            {renderAlerts()}

            {/* 繳費項目表格 */}
            <div className="payments-table-container">
              <table className="payments-table">
                <thead>
                  <tr>
                    <th>費用項目</th>
                    <th>學年學期</th>
                    <th>查看</th>
                  </tr>
                </thead>
                <tbody>
                  {(renderPaymentsTable() || []).map((item: PaymentItem, index: number) => (
                    <tr key={index} className="payment-row">
                      <td className="fee-name">
                        <div className="fee-name-text">{item.fee_name}</div>
                        {item.full_description && item.full_description !== item.fee_name && (
                          <div style={{ fontSize: '0.8rem', color: '#666', marginTop: '2px' }}>
                            {item.full_description}
                          </div>
                        )}
                        {item.fee_code && (
                          <div style={{ fontSize: '0.7rem', color: '#999', marginTop: '2px' }}>
                            代碼: {item.fee_code}
                          </div>
                        )}
                      </td>
                      <td className="semester">
                        {item.academic_year && item.semester ? (
                          `${item.academic_year}學年 第${item.semester}學期`
                        ) : (
                          selectedSemester.academic_year && selectedSemester.semester ? (
                            `${selectedSemester.academic_year}學年 第${selectedSemester.semester}學期`
                          ) : '未知學期'
                        )}
                      </td>
                      <td className="download-action">
                        {item.go_selclick_params ? (
                          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                            <button
                              onClick={() => handleViewPayment(item)}
                              className="download-button"
                              title="查看繳費單 HTML 內容"
                              disabled={loadingPaymentUrl === (item.fee_code || item.fee_name)}
                              style={{ fontSize: '12px', padding: '4px 8px' }}
                            >
                              {loadingPaymentUrl === (item.fee_code || item.fee_name) ? '載入中...' : '🌐 查看'}
                            </button>
                          </div>
                        ) : (
                          <span className="download-unavailable">無法查看</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* 繳費單檢視器 */}
      {selectedPayment && (
        <div className="payment-viewer">
          <div className="payment-viewer-header">
            <h3>📄 繳費單內容 - {selectedPayment.item.fee_name}</h3>
            <div className="payment-viewer-actions">
              <button 
                onClick={handleDownloadPayment}
                className="download-button"
                title="在新視窗開啟以下載"
              >
                📥 下載
              </button>
              <button 
                onClick={handleClosePaymentViewer}
                className="close-button"
                title="關閉繳費單檢視器"
              >
                ✕ 關閉
              </button>
            </div>
          </div>
          <div className="payment-viewer-content">
            <iframe
              src={selectedPayment.url || htmlViewUrl}
              className="payment-iframe"
              title={`繳費單 - ${selectedPayment.item.fee_name}`}
              frameBorder="0"
              sandbox="allow-same-origin allow-scripts allow-forms allow-top-navigation allow-popups allow-downloads allow-modals"
              allow="fullscreen"
              referrerPolicy="no-referrer"
              loading="lazy"
              onLoad={() => console.log('✅ 繳費單 iframe 載入完成')}
              onError={(e) => {
                console.warn('⚠️ 繳費單 iframe 載入時出現錯誤，這通常是由於跨域安全限制造成的，可以忽略');
              }}
            />
          </div>
        </div>
      )}
      
      {/* PDF 繳費單檢視器 */}
      {showPdfViewer && pdfViewUrl && (
        <div className="payment-viewer">
          <div className="payment-viewer-header">
            <h3>📄 繳費單內容 - {pdfViewTitle}</h3>
            <div className="payment-viewer-actions">
              <button 
                onClick={() => window.open(pdfViewUrl, '_blank')}
                className="download-button"
                title="在新視窗開啟 PDF"
              >
                📥 在新頁面開啟
              </button>
              <button 
                onClick={closePdfViewer}
                className="close-button"
                title="關閉繳費單檢視器"
              >
                ✕ 關閉
              </button>
            </div>
          </div>
          
          {/* 警告提示 */}
          <div style={{
            backgroundColor: '#fff3cd',
            border: '1px solid #ffeaa7',
            borderRadius: '4px',
            padding: '12px',
            margin: '10px 20px',
            color: '#856404',
            fontSize: '14px'
          }}>
            <strong>⚠️ 注意：</strong>
            如果下方顯示「已封鎖網頁」，這是瀏覽器安全限制。請點擊「在新頁面開啟」按鈕查看 PDF。
          </div>
          
          <div className="payment-viewer-content">
            <iframe
              src={pdfViewUrl}
              className="payment-iframe"
              title={`繳費單 - ${pdfViewTitle}`}
              frameBorder="0"
              allow="fullscreen"
              referrerPolicy="no-referrer-when-downgrade"
              onLoad={() => console.log('✅ PDF iframe 載入完成')}
              onError={(e) => {
                console.warn('⚠️ PDF iframe 載入時出現錯誤，這通常是由於跨域安全限制造成的');
              }}
              style={{
                border: '1px solid #ddd',
                borderRadius: '4px'
              }}
            >
              <div style={{
                padding: '20px',
                textAlign: 'center',
                backgroundColor: '#f8f9fa'
              }}>
                <p>您的瀏覽器不支援 PDF 顯示</p>
                <button 
                  onClick={() => window.open(pdfViewUrl, '_blank')}
                  style={{
                    backgroundColor: '#0066cc',
                    color: 'white',
                    padding: '10px 20px',
                    border: 'none',
                    borderRadius: '4px',
                    cursor: 'pointer'
                  }}
                >
                  點此開啟 PDF
                </button>
              </div>
            </iframe>
          </div>
        </div>
      )}
      
      {/* 舊版 HTML 查看器 - 保留作為備用 */}
      {showHtmlViewer && htmlViewUrl && !showPdfViewer && (
        <div className="payment-viewer">
          <div className="payment-viewer-header">
            <h3>📄 繳費單內容 - {htmlViewTitle}</h3>
            <div className="payment-viewer-actions">
              <button 
                onClick={() => window.open(htmlViewUrl, '_blank')}
                className="download-button"
                title="在新視窗開啟以下載"
              >
                📥 下載
              </button>
              <button 
                onClick={closeHtmlViewer}
                className="close-button"
                title="關閉繳費單檢視器"
              >
                ✕ 關閉
              </button>
            </div>
          </div>
          <div className="payment-viewer-content">
            <iframe
              src={htmlViewUrl}
              className="payment-iframe"
              title={`繳費單 - ${htmlViewTitle}`}
              frameBorder="0"
              sandbox="allow-same-origin allow-scripts allow-forms allow-top-navigation allow-popups"
              allow="fullscreen"
              referrerPolicy="no-referrer-when-downgrade"
              onLoad={() => console.log('✅ HTML iframe 載入完成')}
              onError={(e) => {
                console.warn('⚠️ HTML iframe 載入時出現錯誤，這通常是由於跨域安全限制造成的，可以忽略');
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
};

export default Payments;
