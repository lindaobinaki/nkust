import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService, PaymentData, PaymentStatusResult, PaymentSummaryResult, PaymentItem } from '../services/api';

export const usePaymentsScript = () => {
  // Context
  const { user } = useAuth();

  // State
  const [paymentsData, setPaymentsData] = useState<PaymentData | null>(null);
  const [paymentStatus, setPaymentStatus] = useState<PaymentStatusResult | null>(null);
  const [paymentSummary, setPaymentSummary] = useState<PaymentSummaryResult | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string>('');
  const [selectedSemester, setSelectedSemester] = useState<{
    academic_year: string;
    semester: string;
  }>({
    academic_year: '114',
    semester: '1',
  });

  // HTML 查看相關狀態
  const [htmlViewUrl, setHtmlViewUrl] = useState<string>('');
  const [htmlViewTitle, setHtmlViewTitle] = useState<string>('');
  const [showHtmlViewer, setShowHtmlViewer] = useState<boolean>(false);
  const [htmlLoading, setHtmlLoading] = useState<boolean>(false);

  // PDF 查看相關狀態
  const [pdfViewUrl, setPdfViewUrl] = useState<string>('');
  const [pdfViewTitle, setPdfViewTitle] = useState<string>('');
  const [showPdfViewer, setShowPdfViewer] = useState<boolean>(false);
  const [pdfLoading] = useState<boolean>(false);

  // 獲取繳費記錄
  const fetchPayments = useCallback(async (academicYear?: string, semester?: string) => {
    if (!user?.student_id) {
      setError('用戶資訊不存在');
      return;
    }

    setIsLoading(true);
    setError('');

    try {
      let response;
      if (academicYear && semester) {
        response = await apiService.getSemesterPayments(user.student_id, academicYear, semester);
      } else {
        response = await apiService.getCurrentPayments(user.student_id);
      }

      if (response.success && response.data) {
        setPaymentsData(response.data);
        console.log('✅ 繳費記錄載入成功');
      } else {
        throw new Error(response.message || '獲取繳費記錄失敗');
      }
    } catch (err: any) {
      console.error('❌ 獲取繳費記錄失敗:', err);
      setError(err.message || '獲取繳費記錄時發生錯誤');
      setPaymentsData(null);
    } finally {
      setIsLoading(false);
    }
  }, [user?.student_id]);

  // 獲取繳費狀態
  const fetchPaymentStatus = useCallback(async (academicYear?: string, semester?: string) => {
    if (!user?.student_id) return;

    try {
      const response = await apiService.getPaymentStatus(user.student_id, academicYear, semester);
      if (response.success && response.data) {
        setPaymentStatus(response.data);
      }
    } catch (err: any) {
      console.error('❌ 獲取繳費狀態失敗:', err);
    }
  }, [user?.student_id]);

  // 獲取繳費摘要
  const fetchPaymentSummary = useCallback(async (academicYear?: string, semester?: string) => {
    if (!user?.student_id) return;

    try {
      const response = await apiService.getPaymentSummary(user.student_id, academicYear, semester);
      if (response.success && response.data) {
        setPaymentSummary(response.data);
      }
    } catch (err: any) {
      console.error('❌ 獲取繳費摘要失敗:', err);
    }
  }, [user?.student_id]);

  // 處理學期變更
  const handleSemesterChange = useCallback(async (academicYear: string, semester: string) => {
    setSelectedSemester({ academic_year: academicYear, semester });
    await Promise.all([
      fetchPayments(academicYear, semester),
      fetchPaymentStatus(academicYear, semester),
    ]);
  }, [fetchPayments, fetchPaymentStatus]);

  // 重新整理 - 直接獲取當前繳費記錄，不需要學期選擇
  const handleRefresh = useCallback(async () => {
    console.log('💳 開始獲取學期繳費記錄...');
    console.log('🔍 開始檢查繳費狀態...');
    
    await Promise.all([
      fetchPayments(), // 獲取當前繳費記錄，不指定學期
      fetchPaymentStatus(), // 獲取當前繳費狀態，不指定學期
    ]);
  }, [fetchPayments, fetchPaymentStatus]);

  // 獲取繳費狀態的顯示樣式
  const getPaymentStatusStyle = (status: string): string => {
    switch (status) {
      case '已完成繳費':
        return 'status-paid';
      case '部分繳費':
        return 'status-partial';
      case '未繳費':
        return 'status-unpaid';
      case '可列印':
        return 'status-printable';
      default:
        return 'status-unknown';
    }
  };

  // 獲取繳費狀態的圖標
  const getPaymentStatusIcon = (status: string): string => {
    switch (status) {
      case '已完成繳費':
        return '✅';
      case '部分繳費':
        return '⚠️';
      case '未繳費':
        return '❌';
      case '可列印':
        return '🖨️';
      default:
        return '❓';
    }
  };

  // 格式化金額
  const formatAmount = (amount: number): string => {
    return amount.toLocaleString('zh-TW');
  };

  // 格式化日期
  const formatDate = (dateStr?: string): string => {
    if (!dateStr) return '未設定';
    try {
      const date = new Date(dateStr);
      return date.toLocaleDateString('zh-TW');
    } catch {
      return dateStr;
    }
  };

  // 渲染繳費摘要
  const renderPaymentsSummary = () => {
    if (!paymentsData) return null;

    const totalAmount = paymentsData.total_amount || 0;
    const paidAmount = paymentsData.paid_amount || 0;
    const unpaidAmount = paymentsData.unpaid_amount || 0;
    const paymentStatus = paymentsData.payment_status || '未知';

    return {
      paymentsData,
      summary: {
        totalAmount,
        paidAmount,
        unpaidAmount,
        paymentStatus,
        itemCount: paymentsData.payment_items?.length || 0,
      },
    };
  };

  // 渲染繳費項目表格
  const renderPaymentsTable = () => {
    if (!paymentsData?.payment_items || paymentsData.payment_items.length === 0) {
      return null;
    }

    return paymentsData.payment_items;
  };

  // 檢查是否有逾期繳費
  const hasOverduePayments = (): boolean => {
    return paymentStatus?.is_overdue || false;
  };

  // 檢查是否有未繳費用
  const hasUnpaidPayments = (): boolean => {
    return paymentStatus?.has_unpaid || false;
  };

  // 初始載入
  useEffect(() => {
    if (user?.student_id) {
      fetchPayments();
      fetchPaymentStatus();
    }
  }, [user?.student_id, fetchPayments, fetchPaymentStatus]);

  // PDF 查看方法 - 更新為直接 URL 模式（不使用代理）
  const handleViewHtml = async (paymentItem: PaymentItem) => {
    if (!user?.student_id) {
      alert('用戶資訊不存在，請重新登入');
      return null;
    }

    if (!paymentItem.go_selclick_params) {
      alert('此項目無法查看，缺少必要參數');
      return null;
    }

    setHtmlLoading(true);
    try {
      console.log('📄 開始獲取繳費單 PDF URL...');
      const response = await apiService.getPaymentPdfUrl(paymentItem, user.student_id);
      
      if (response.success) {
        console.log('✅ 成功獲取繳費單 PDF URL:', response);
        
        // 新版 API 回應結構適配
        const pdfUrl = response.data?.pdf_url || response.pdf_url;
        
        if (pdfUrl) {
          // 設置 PDF 查看器狀態 - 直接使用 PDF URL
          setPdfViewUrl(pdfUrl);
          setPdfViewTitle(response.data?.fee_name || response.fee_name || paymentItem.fee_name || '繳費單');
          setShowPdfViewer(true);
          
          console.log('📄 PDF URL 設置完成:', pdfUrl);
          console.log('🏷️ PDF 標題:', response.data?.fee_name || response.fee_name || paymentItem.fee_name);
          
          return pdfUrl;
        } else {
          console.error('❌ API 回應中未包含 PDF URL');
          console.error('回應資料:', response);
          alert('無法獲取繳費單 URL - 伺服器未返回有效連結');
          return null;
        }
      } else {
        console.error('❌ 獲取 PDF URL 失敗:', response.message);
        alert(`無法獲取繳費單：${response.message}`);
        return null;
      }
    } catch (err: any) {
      console.error('❌ 獲取 PDF URL 失敗:', err);
      alert('獲取繳費單失敗，請稍後再試');
      return null;
    } finally {
      setHtmlLoading(false);
    }
  };

  const closeHtmlViewer = () => {
    setShowHtmlViewer(false);
    setHtmlViewUrl('');
    setHtmlViewTitle('');
  };

  const closePdfViewer = () => {
    setShowPdfViewer(false);
    setPdfViewUrl('');
    setPdfViewTitle('');
  };

  return {
    // State
    paymentsData,
    paymentStatus,
    paymentSummary,
    isLoading,
    error,
    selectedSemester,

    // HTML 查看相關狀態
    htmlViewUrl,
    htmlViewTitle,
    showHtmlViewer,
    htmlLoading,
    setHtmlViewUrl,
    setHtmlViewTitle,
    setShowHtmlViewer,

    // PDF 查看相關狀態
    pdfViewUrl,
    pdfViewTitle,
    showPdfViewer,
    pdfLoading,
    setPdfViewUrl,
    setPdfViewTitle,
    setShowPdfViewer,

    // Handlers
    fetchPayments,
    fetchPaymentStatus,
    fetchPaymentSummary,
    handleSemesterChange,
    handleRefresh,
    handleViewHtml,
    closeHtmlViewer,
    closePdfViewer,

    // Utils
    getPaymentStatusStyle,
    getPaymentStatusIcon,
    formatAmount,
    formatDate,
    renderPaymentsSummary,
    renderPaymentsTable,
    hasOverduePayments,
    hasUnpaidPayments,
  };
};
