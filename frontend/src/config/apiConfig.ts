// API 配置 - 支援跨裝置訪問
export const API_CONFIG = {
  // 檢測當前環境並設定 API 基礎 URL
  getApiBaseUrl: (): string => {
    // 如果是開發環境且在瀏覽器中
    if (typeof window !== 'undefined') {
      const hostname = window.location.hostname;
      const port = window.location.port;
      
      // 如果是 localhost 或 127.0.0.1，使用本地後端
      if (hostname === 'localhost' || hostname === '127.0.0.1') {
        return 'http://localhost:8000';
      }
      
      // 如果是 IP 地址訪問，需要特殊處理
      if (hostname.match(/^\d+\.\d+\.\d+\.\d+$/)) {
        // 如果前端是通過 IP 訪問的，我們需要確定後端服務器的位置
        // 這裡有幾種情況：
        
        // 1. 如果前端和後端在同一台機器上，使用相同的 IP
        if (port === '3000') {
          // 前端在 3000 端口，假設後端在同一台機器的 8000 端口
          return `http://${hostname}:8000`;
        }
        
        // 2. 如果是生產環境或其他配置，使用相同的 hostname
        return `http://${hostname}:8000`;
      }
      
      // 如果是域名，使用相同的域名但切換到 8000 端口
      return `http://${hostname}:8000`;
    }
    
    // 服務端渲染時的預設值
    return 'http://localhost:8000';
  },
  
  // 獲取完整的 API URL
  getApiUrl: (path: string): string => {
    const baseUrl = API_CONFIG.getApiBaseUrl();
    return `${baseUrl}${path.startsWith('/') ? path : '/' + path}`;
  },
  
  // 常用的 API 端點
  endpoints: {
    health: '/health',
    calendar: {
      events: '/api/calendar/events',
    }
  }
};

// 導出便捷函數
export const getApiUrl = API_CONFIG.getApiUrl;
export const getApiBaseUrl = API_CONFIG.getApiBaseUrl;
