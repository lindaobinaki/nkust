import { useNavigate } from 'react-router-dom';

/**
 * Support 頁面邏輯
 */
export const useSupportScript = () => {
  const navigate = useNavigate();

  const handleGoBack = () => {
    navigate(-1);
  };

  const handleGoHome = () => {
    navigate('/dashboard');
  };

  const handleContactSupport = () => {
    // 可以實現聯絡支援的邏輯
    alert('聯絡支援功能開發中...');
  };

  const handleReportBug = () => {
    // 可以實現回報錯誤的邏輯
    alert('錯誤回報功能開發中...');
  };

  return {
    handleGoBack,
    handleGoHome,
    handleContactSupport,
    handleReportBug,
  };
};
