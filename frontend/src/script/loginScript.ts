import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';

/**
 * Login 頁面邏輯
 */
export const useLoginScript = () => {
  const { login, isLoading } = useAuth();
  const [credentials, setCredentials] = useState({
    student_id: '',
    password: ''
  });
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setCredentials(prev => ({
      ...prev,
      [name]: value
    }));
    if (error) setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!credentials.student_id || !credentials.password) {
      setError('請輸入學號和密碼');
      return;
    }

    setIsSubmitting(true);
    try {
      await login(credentials.student_id, credentials.password);
    } catch (error: any) {
      setError(error.message || '登入失敗');
    } finally {
      setIsSubmitting(false);
    }
  };

  return {
    // State
    credentials,
    error,
    isLoading,
    isSubmitting,
    
    // Handlers
    handleInputChange,
    handleSubmit,
  };
};
