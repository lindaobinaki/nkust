import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';

/**
 * RWDTest 頁面邏輯
 */
export const useRWDTestScript = () => {
  const { user } = useAuth();
  const [screenSize, setScreenSize] = useState({
    width: window.innerWidth,
    height: window.innerHeight
  });
  const [deviceType, setDeviceType] = useState('');

  useEffect(() => {
    const updateScreenSize = () => {
      const width = window.innerWidth;
      const height = window.innerHeight;
      
      setScreenSize({ width, height });
      
      if (width < 768) {
        setDeviceType('手機');
      } else if (width < 1024) {
        setDeviceType('平板');
      } else {
        setDeviceType('桌電');
      }
    };

    updateScreenSize();
    window.addEventListener('resize', updateScreenSize);
    
    return () => window.removeEventListener('resize', updateScreenSize);
  }, []);

  const getBreakpointInfo = () => {
    const width = screenSize.width;
    
    if (width < 576) return { name: 'xs', color: '#dc3545' };
    if (width < 768) return { name: 'sm', color: '#fd7e14' };
    if (width < 992) return { name: 'md', color: '#ffc107' };
    if (width < 1200) return { name: 'lg', color: '#198754' };
    return { name: 'xl', color: '#0d6efd' };
  };

  return {
    // State
    user,
    screenSize,
    deviceType,
    
    // Utils
    getBreakpointInfo,
  };
};
