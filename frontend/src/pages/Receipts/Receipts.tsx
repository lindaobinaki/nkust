import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useReceiptsScript, ReceiptItem } from '../../script/receiptsScript';
import '../../styles/Receipts.css';

const Receipts: React.FC = () => {
  const { user } = useAuth(); // 透過 AuthContext 獲取用戶資訊
  const [loadingReceiptUrl, setLoadingReceiptUrl] = useState<string | null>(null);
  
  const {
    // State
    receiptsData,
    receiptStatus,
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
    renderReceiptsTable,
    hasPaidReceipts,
    getTotalPaidAmount,
  } = useReceiptsScript();

  // 處理重新查詢
  const handleRefreshData = () => {
    handleRefresh();
  };

  // 生成收據項目的唯一標識符
  const getReceiptItemId = (item: ReceiptItem) => {
    return `${item.fee_code || ''}_${item.fee_name || ''}_${item.academic_year || ''}_${item.semester || ''}`;
  };

  // 檢查用戶是否已登入
  if (!user?.student_id) {
    return (
      <div className="receipts-container">
        <div className="receipts-header">
          <h1>🧾 收據查詢</h1>
        </div>
        <div className="error-container">
          <div className="error-message">
            <h3>請先登入</h3>
            <p>您需要先登入才能查詢收據記錄</p>
          </div>
        </div>
      </div>
    );
  }

  // 渲染載入中狀態
  if (isLoading) {
    return (
      <div className="receipts-container">
        <div className="receipts-header">
          <h1>🧾 收據查詢</h1>
        </div>
        <div className="loading-container">
          <div className="loading-spinner"></div>
          <p>正在查詢收據記錄...</p>
        </div>
      </div>
    );
  }

  // 渲染錯誤狀態
  if (error) {
    return (
      <div className="receipts-container">
        <div className="receipts-header">
          <h1>🧾 收據查詢</h1>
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

  // 處理收據查看（在下方 iframe 中顯示）
  const handleViewReceipt = async (receiptItem: ReceiptItem) => {
    try {
      console.log('🔗 開始載入收據到 iframe:', receiptItem);
      // 創建唯一標識符，使用多個字段組合確保唯一性
      const uniqueId = getReceiptItemId(receiptItem);
      setLoadingReceiptUrl(uniqueId);
      
      // 使用現有的 handleViewHtml 函數獲取 URL 並直接顯示
      await handleViewHtml(receiptItem);
      console.log('✅ 收據查看器已啟動');
      
    } catch (error) {
      console.error('❌ 載入收據失敗:', error);
      alert('收據載入功能暫時無法使用，請稍後再試');
    } finally {
      setLoadingReceiptUrl(null);
    }
  };

  // 處理收據下載
  const handleDownloadReceipt = async () => {
    try {
      // 在新視窗開啟收據 URL
      if (htmlViewUrl) {
        window.open(htmlViewUrl, '_blank');
      } else {
        alert('無法獲取下載連結，請稍後再試');
      }
    } catch (error) {
      console.error('❌ 獲取下載連結失敗:', error);
      alert('下載功能暫時無法使用，請稍後再試');
    }
  };

  // 渲染狀態提示
  const renderAlerts = () => {
    const alerts = [];

    if (hasPaidReceipts()) {
      alerts.push(
        <div key="success" className="alert alert-success">
          <span className="alert-icon">✅</span>
          <div>
            <strong>已找到 {renderReceiptsTable()?.length || 0} 筆收據記錄</strong>
            <br />
            總繳費金額：NT$ {getTotalPaidAmount().toLocaleString()}
          </div>
        </div>
      );
    } else {
      alerts.push(
        <div key="info" className="alert alert-info">
          <span className="alert-icon">ℹ️</span>
          <div>
            <strong>暫無收據記錄</strong>
            <br />
            目前沒有找到任何已繳費的記錄。
          </div>
        </div>
      );
    }

    return alerts.length > 0 ? (
      <div className="receipt-alerts">
        {alerts}
      </div>
    ) : null;
  };

  return (
    <div className="receipts-container">
      <div className="receipts-header">
        <h1>🧾 收據查詢</h1>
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

      {/* 收據摘要 */}
      <div className="receipts-summary">
        <h3>🧾 收據記錄摘要</h3>
        <div className="summary-cards">
          <div className="summary-card">
            <div className="card-icon">📋</div>
            <div className="card-content">
              <div className="card-label">收據項目數</div>
              <div className="card-value">{(renderReceiptsTable()?.length || 0)} 筆</div>
            </div>
          </div>
          
          <div className="summary-card">
            <div className="card-icon">💰</div>
            <div className="card-content">
              <div className="card-label">總繳費金額</div>
              <div className="card-value">NT$ {getTotalPaidAmount().toLocaleString()}</div>
            </div>
          </div>
        </div>
      </div>

      {/* 收據記錄內容 */}
      <div className="receipts-content">
        {(() => {
          // 除錯資訊
          console.log('🔍 DEBUG Receipts Component:', {
            receiptsData,
            renderReceiptsTableResult: renderReceiptsTable(),
            renderReceiptsTableLength: renderReceiptsTable()?.length,
            hasPaidReceipts: hasPaidReceipts()
          });
          return null;
        })()}
        
        {!receiptsData || !renderReceiptsTable() || (renderReceiptsTable()?.length || 0) === 0 ? (
          <div className="no-data-container">
            <div className="no-data-message">
              <h3>📭 暫無收據記錄</h3>
              <p>目前沒有找到任何已繳費的記錄</p>
              <p>請確認是否有完成繳費或重新整理頁面</p>
              <div style={{ fontSize: '0.8rem', color: '#666', marginTop: '10px' }}>
                DEBUG: receiptsData={receiptsData ? 'exists' : 'null'}, 
                renderReceiptsTable length={renderReceiptsTable()?.length || 0}
              </div>
            </div>
          </div>
        ) : (
          <>
            {/* 狀態提示 */}
            {renderAlerts()}

            {/* 收據項目表格 */}
            <div className="receipts-table-container">
              <table className="receipts-table">
                <thead>
                  <tr>
                    <th>費用項目</th>
                    <th>學年學期</th>
                    <th>繳費金額</th>
                    <th>收據資訊</th>
                    <th>查看</th>
                  </tr>
                </thead>
                <tbody>
                  {(renderReceiptsTable() || []).map((item: ReceiptItem, index: number) => (
                    <tr key={index} className="receipt-row">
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
                      <td className="amount">
                        NT$ {(item.paid_amount || 0).toLocaleString()}
                      </td>
                      <td className="receipt-info">
                        {item.receipt_no && (
                          <div style={{ marginBottom: '4px' }}>
                            收據號碼: {item.receipt_no}
                          </div>
                        )}
                        {item.receipt_date && (
                          <div style={{ marginBottom: '4px' }}>
                            繳費日期: {item.receipt_date}
                          </div>
                        )}
                        {item.payment_method && (
                          <div style={{ marginBottom: '4px' }}>
                            繳費方式: {item.payment_method}
                          </div>
                        )}
                        {item.status && (
                          <div style={{ 
                            color: item.status === '已繳費' ? '#28a745' : '#dc3545',
                            fontWeight: '500'
                          }}>
                            狀態: {item.status}
                          </div>
                        )}
                      </td>
                      <td className="download-action">
                        {item.go_selclick_params ? (
                          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                            <button
                              onClick={() => handleViewReceipt(item)}
                              className="download-button"
                              title="查看收據 HTML 內容"
                              disabled={loadingReceiptUrl === getReceiptItemId(item)}
                              style={{ fontSize: '12px', padding: '4px 8px' }}
                            >
                              {loadingReceiptUrl === getReceiptItemId(item) ? '載入中...' : '🌐 查看'}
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

      {/* PDF 收據檢視器 */}
      {showPdfViewer && pdfViewUrl && (
        <div className="receipt-viewer">
          <div className="receipt-viewer-header">
            <h3>🧾 收據內容 - {pdfViewTitle}</h3>
            <div className="receipt-viewer-actions">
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
                title="關閉收據檢視器"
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
          
          <div className="receipt-viewer-content">
            <iframe
              src={pdfViewUrl}
              className="receipt-iframe"
              title={`收據 - ${pdfViewTitle}`}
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
      
      {/* HTML 收據檢視器 */}
      {showHtmlViewer && htmlViewUrl && !showPdfViewer && (
        <div className="receipt-viewer">
          <div className="receipt-viewer-header">
            <h3>🧾 收據內容 - {htmlViewTitle}</h3>
            <div className="receipt-viewer-actions">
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
                title="關閉收據檢視器"
              >
                ✕ 關閉
              </button>
            </div>
          </div>
          <div className="receipt-viewer-content">
            <iframe
              src={htmlViewUrl}
              className="receipt-iframe"
              title={`收據 - ${htmlViewTitle}`}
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

export default Receipts;
