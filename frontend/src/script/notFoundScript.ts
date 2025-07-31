import { useNavigate } from 'react-router-dom';

/**
 * NotFound 頁面邏輯
 */
export const useNotFoundScript = () => {
  const navigate = useNavigate();

  const handleGoHome = () => {
    navigate('/dashboard');
  };

  const handleGoBack = () => {
    navigate(-1);
  };

  return {
    handleGoHome,
    handleGoBack,
  };
};
