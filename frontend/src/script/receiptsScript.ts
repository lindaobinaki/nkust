import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService, PaymentData, PaymentStatusResult, PaymentSummaryResult, PaymentItem } from '../services/api';

// Receipt 項目介面，基於 PaymentItem 但專注於收據相關欄位
export interface ReceiptItem extends PaymentItem {
  receipt_date?: string;
  payment_method?: string;
  transaction_id?: string;
}

export const useReceiptsScript = () => {
  // Context
  const { user } = useAuth();

  // State
  const [receiptsData, setReceiptsData] = useState<PaymentData | null>(null);
  const [receiptStatus, setReceiptStatus] = useState<PaymentStatusResult | null>(null);
  const [receiptSummary, setReceiptSummary] = useState<PaymentSummaryResult | null>(null);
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

  // 獲取收據記錄
  const fetchReceipts = useCallback(async (academicYear?: string, semester?: string) => {
    if (!user?.student_id) {
      setError('用戶資訊不存在');
      return;
    }

    setIsLoading(true);
    setError('');

    try {
      let response;
      if (academicYear && semester) {
        // 改用收據 API 端點獲取指定學期收據
        response = await apiService.get<{
          success: boolean;
          message: string;
          data: PaymentData;
        }>(`/api/receipts/semester/${user.student_id}?academic_year=${academicYear}&semester=${semester}`);
      } else {
        // 改用收據 API 端點獲取當前學期收據
        response = await apiService.get<{
          success: boolean;
          message: string;
          data: PaymentData;
        }>(`/api/receipts/current/${user.student_id}`);
      }

      if (response.success) {
        // 將後端的不同欄位名統一為前端期望的 payment_items
        const responseData = response.data as any;
        console.log('🔍 DEBUG: 原始 responseData:', responseData);
        console.log('🔍 DEBUG: receipt_items length:', responseData.receipt_items?.length);
        
        let adaptedData;
        
        if (academicYear && semester) {
          // 學期收據 API 返回 data.receipts
          adaptedData = {
            ...responseData,
            payment_items: responseData.receipts || [],
            payment_items_count: responseData.receipts_count || 0
          };
        } else {
          // 當前收據 API 返回 data.receipt_items
          adaptedData = {
            ...responseData,
            payment_items: responseData.receipt_items || [],
            payment_items_count: responseData.receipt_items_count || 0
          };
        }
        
        console.log('🔍 DEBUG: adaptedData payment_items length:', adaptedData.payment_items?.length);
        setReceiptsData(adaptedData);
        console.log('✅ 收據記錄獲取成功:', adaptedData);
      } else {
        setError(response.message || '獲取收據記錄失敗');
      }
    } catch (error: any) {
      console.error('❌ 獲取收據記錄失敗:', error);
      setError(error.message || '網路連線錯誤，請稍後再試');
    } finally {
      setIsLoading(false);
    }
  }, [user?.student_id]);

  // 初始化載入
  useEffect(() => {
    if (user?.student_id) {
      fetchReceipts();
    }
  }, [user?.student_id, fetchReceipts]);

  // 處理學期變更
  const handleSemesterChange = useCallback((academicYear: string, semester: string) => {
    setSelectedSemester({ academic_year: academicYear, semester });
    fetchReceipts(academicYear, semester);
  }, [fetchReceipts]);

  // 處理重新整理
  const handleRefresh = useCallback(() => {
    fetchReceipts(selectedSemester.academic_year, selectedSemester.semester);
  }, [fetchReceipts, selectedSemester]);

  // 查看收據 HTML 內容
  const handleViewHtml = useCallback(async (receiptItem: ReceiptItem) => {
    if (!user?.student_id || !receiptItem.go_selclick_params) {
      setError('無法獲取收據內容：缺少必要參數');
      return;
    }

    setHtmlLoading(true);
    setError('');

    try {
      console.log('🔗 開始獲取收據 HTML 內容:', receiptItem);
      
      // 使用收據專用的 API 端點獲取 PDF URL
      const result = await apiService.post<{
        success: boolean;
        message: string;
        data: {
          pdf_url?: string;
          pdf_filename?: string;
          receipt_name?: string;
        }
      }>('/api/receipts/get_url', {
        receipt_item: receiptItem,
        student_id: user.student_id
      });
      
      if (result.success && result.data?.pdf_url) {
        // 如果返回 PDF URL，顯示 PDF
        setPdfViewUrl(result.data.pdf_url);
        setPdfViewTitle(receiptItem.fee_name || '收據');
        setShowPdfViewer(true);
        setShowHtmlViewer(false);
        
        console.log('✅ 收據 PDF URL 獲取成功:', result.data.pdf_url);
      } else {
        setError('無法獲取收據內容');
      }
    } catch (error: any) {
      console.error('❌ 獲取收據內容失敗:', error);
      setError(error.message || '獲取收據內容失敗');
    } finally {
      setHtmlLoading(false);
    }
  }, [user?.student_id]);

  // 關閉 HTML 檢視器
  const closeHtmlViewer = useCallback(() => {
    if (htmlViewUrl && htmlViewUrl.startsWith('blob:')) {
      URL.revokeObjectURL(htmlViewUrl);
    }
    setHtmlViewUrl('');
    setHtmlViewTitle('');
    setShowHtmlViewer(false);
  }, [htmlViewUrl]);

  // 關閉 PDF 檢視器
  const closePdfViewer = useCallback(() => {
    setPdfViewUrl('');
    setPdfViewTitle('');
    setShowPdfViewer(false);
  }, []);

  // 渲染收據表格
  const renderReceiptsTable = useCallback(() => {
    if (!receiptsData?.payment_items) {
      return [];
    }
    return receiptsData.payment_items;
  }, [receiptsData]);

  // 檢查是否有已繳費項目
  const hasPaidReceipts = useCallback(() => {
    return (receiptsData?.payment_items?.length || 0) > 0;
  }, [receiptsData]);

  // 計算總繳費金額
  const getTotalPaidAmount = useCallback(() => {
    if (!receiptsData?.payment_items) return 0;
    return receiptsData.payment_items.reduce((total: number, item: ReceiptItem) => total + (item.paid_amount || 0), 0);
  }, [receiptsData]);

  return {
    // State
    receiptsData,
    receiptStatus,
    receiptSummary,
    isLoading,
    error,
    selectedSemester,
    
    // HTML 查看相關狀態
    htmlViewUrl,
    htmlViewTitle,
    showHtmlViewer,
    htmlLoading,
    setHtmlViewUrl,
    setShowHtmlViewer,
    
    // PDF 查看相關狀態
    pdfViewUrl,
    pdfViewTitle,
    showPdfViewer,
    pdfLoading,
    closePdfViewer,
    
    // Handlers
    handleRefresh,
    handleSemesterChange,
    handleViewHtml,
    closeHtmlViewer,
    
    // Utils
    renderReceiptsTable,
    hasPaidReceipts,
    getTotalPaidAmount,
  };
};
