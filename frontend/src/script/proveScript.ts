import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { API_CONFIG } from '../config/apiConfig';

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

/**
 * Prove 頁面邏輯
 */
export const useProveScript = () => {
  const { user } = useAuth();
  const [proveData, setProveData] = useState<ProveData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [typeFilter, setTypeFilter] = useState<string>('');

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

  // 篩選申請記錄
  const getFilteredApplications = () => {
    if (!proveData?.applications) return [];

    return proveData.applications.filter((app: ProveApplication) => {
      const statusMatch = !statusFilter || app.status.includes(statusFilter);
      const typeMatch = !typeFilter || app.prove_type.includes(typeFilter);
      return statusMatch && typeMatch;
    });
  };

  // 初始載入
  useEffect(() => {
    fetchProveData();
  }, [fetchProveData]);

  const handleRefresh = () => {
    fetchProveData();
  };

  const handleStatusFilterChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setStatusFilter(e.target.value);
  };

  const handleTypeFilterChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setTypeFilter(e.target.value);
  };

  const getStatusColor = (status: string): string => {
    switch (status) {
      case '已完成': return '#4CAF50';
      case '處理中': return '#FF9800';
      case '已申請': return '#2196F3';
      case '已拒絕': return '#F44336';
      default: return '#9E9E9E';
    }
  };

  const getStatusIcon = (status: string): string => {
    switch (status) {
      case '已完成': return '✅';
      case '處理中': return '⏳';
      case '已申請': return '📋';
      case '已拒絕': return '❌';
      default: return '📄';
    }
  };

  return {
    // State
    user,
    proveData,
    loading,
    error,
    statusFilter,
    typeFilter,
    
    // Handlers
    fetchProveData,
    handleRefresh,
    handleStatusFilterChange,
    handleTypeFilterChange,
    
    // Utils
    getStatusColor,
    getStatusIcon,
    getFilteredApplications,
  };
};
