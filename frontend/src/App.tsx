import React, { useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import Layout from './components/Layout/Layout';
import Login from './pages/Login/Login';
import Dashboard from './pages/Dashboard/Dashboard';
import Profile from './pages/Profile/Profile';
import ScheduleTable from './pages/Schedule/ScheduleTable';
import Grades from './pages/Grades/Grades';
import MidWarning from './pages/MidWarning/MidWarning';
import Leaves from './pages/Leaves/Leaves';
import Calendar from './pages/Calendar/Calendar';
import Prove from './pages/Prove/Prove';
import English from './pages/English/English';
import About from './pages/About/About';
import Support from './pages/Support/Support';
import NotFound from './pages/NotFound/NotFound';
import ProtectedRoute from './components/ProtectedRoute/ProtectedRoute';
import Payments from './pages/Payments/Payments';
import Receipts from './pages/Receipts/Receipts';
import './styles/App.css';

function App() {
  // 添加全局錯誤處理來忽略跨域安全錯誤
  useEffect(() => {
    const handleError = (event: ErrorEvent) => {
      // 忽略跨域安全錯誤
      if (event.message.includes('Blocked a frame with origin') || 
          event.message.includes('cross-origin frame') ||
          event.message.includes('SecurityError')) {
        console.warn('🔒 跨域安全錯誤（已忽略）:', event.message);
        event.preventDefault();
        return true;
      }
    };

    const handleUnhandledRejection = (event: PromiseRejectionEvent) => {
      // 忽略跨域相關的 Promise rejection
      const reason = event.reason?.toString() || '';
      if (reason.includes('Blocked a frame with origin') || 
          reason.includes('cross-origin frame') ||
          reason.includes('SecurityError')) {
        console.warn('🔒 跨域安全錯誤（Promise rejection，已忽略）:', reason);
        event.preventDefault();
        return true;
      }
    };

    // 添加錯誤監聽器
    window.addEventListener('error', handleError);
    window.addEventListener('unhandledrejection', handleUnhandledRejection);

    // 清理監聽器
    return () => {
      window.removeEventListener('error', handleError);
      window.removeEventListener('unhandledrejection', handleUnhandledRejection);
    };
  }, []);
  return (
    <AuthProvider>
      <Router>
        <div className="App">
          <Routes>
            <Route path="/login" element={<Login />} />
            {/* 預設路由導向登入頁面，增強安全性 */}
            <Route path="/" element={<Navigate to="/login" replace />} />            {/* 所有受保護的路徑都需要登入和會話驗證 */}            <Route element={<ProtectedRoute />}>
              <Route element={<Layout />}>
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/profile" element={<Profile />} />
                <Route path="/schedule" element={<ScheduleTable />} />
                <Route path="/grades" element={<Grades />} />
                <Route path="/midwarning" element={<MidWarning />} />
                <Route path="/leaves" element={<Leaves />} />
                <Route path="/calendar" element={<Calendar />} />
                <Route path="/prove" element={<Prove />} />
                <Route path="/english" element={<English />} />
                <Route path="/about" element={<About />} />
                <Route path="/support" element={<Support />} />
                <Route path="/payments" element={<Payments />} />
                <Route path="/receipts" element={<Receipts />} />
              </Route>
            </Route>
            
            {/* NotFound 頁面的明確路由 */}
            <Route path="/NotFound" element={<NotFound />} />
            
            {/* 404 頁面 - 重新導向所有未匹配的路由到 /NotFound */}
            <Route path="*" element={<Navigate to="/NotFound" replace />} />
          </Routes>
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;
