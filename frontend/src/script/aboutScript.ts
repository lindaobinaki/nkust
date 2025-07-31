import { useNavigate } from 'react-router-dom';

/**
 * About 頁面邏輯
 */
export const useAboutScript = () => {
  const navigate = useNavigate();

  const handleGoBack = () => {
    navigate(-1);
  };

  const handleGoHome = () => {
    navigate('/dashboard');
  };

  return {
    handleGoBack,
    handleGoHome,
  };
};
