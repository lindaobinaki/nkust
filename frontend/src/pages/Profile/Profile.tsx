import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import '../../styles/Profile.css';

const Profile: React.FC = () => {
  const { user } = useAuth();
  const [imageError, setImageError] = useState(false);
  const [imageLoading, setImageLoading] = useState(false);
  const [showPhoto, setShowPhoto] = useState(false); // 新增：控制照片顯示狀態

  // 取得學生照片
  const getStudentPhoto = () => {
    return user?.detailed_info?.basic_info?.大頭照 || user?.detailed_info?.photo;
  };

  const handleImageError = () => {
    setImageError(true);
    setImageLoading(false);
  };

  const handleImageLoad = () => {
    setImageError(false);
    setImageLoading(false);
  };

  const handleImageLoadStart = () => {
    setImageLoading(true);
    setImageError(false);
  };

  // 切換照片顯示狀態
  const togglePhotoVisibility = () => {
    setShowPhoto(!showPhoto);
    if (!showPhoto) {
      setImageError(false);
      setImageLoading(true);
    }
  };

  // 處理重試按鈕點擊，阻止事件冒泡
  const handleRetryClick = (e: React.MouseEvent) => {
    e.stopPropagation(); // 阻止事件冒泡到容器
    setImageError(false);
    setImageLoading(true);
  };

  return (
    <div className="profile">
      <div className="profile-header">
        <h1>個人資料</h1>
        <p>管理您的帳戶資訊</p>
      </div>
      
      <div className="profile-content">
        {/* 學生大頭照區域 */}
        <div className="student-photo-section">
          <div className="photo-header">
            <h2>學生照片</h2>
          </div>
          
          <div 
            className={`photo-container ${showPhoto ? 'clickable-to-hide' : ''}`}
            onClick={showPhoto ? togglePhotoVisibility : undefined}
            title={showPhoto ? '點擊隱藏照片' : ''}
          >
            {!showPhoto ? (
              <div 
                className="photo-privacy-cover"
                onClick={togglePhotoVisibility}
                title="點擊掀開遮羞布"
              >
                <span>🔒</span>
                <p>國防布已啟動</p>
                <p className="privacy-note">點擊這裡掀開國防布</p>
              </div>
            ) : getStudentPhoto() && !imageError ? (
              <div className="photo-display-container">
                {imageLoading && (
                  <div className="photo-loading">
                    <div className="loading-spinner"></div>
                    <p>載入中...</p>
                  </div>
                )}
                <img 
                  src={getStudentPhoto()} 
                  alt="學生大頭照" 
                  className={`student-photo ${imageLoading ? 'loading' : ''}`}
                  onError={handleImageError}
                  onLoad={handleImageLoad}
                  onLoadStart={handleImageLoadStart}
                  style={{ display: imageLoading ? 'none' : 'block' }}
                />
                <div className="photo-overlay">
                  <span className="hide-hint">點擊隱藏</span>
                </div>
              </div>
            ) : (
              <div className="photo-placeholder">
                <span>📷</span>
                <p>
                  {imageError ? '照片載入失敗' : 
                   getStudentPhoto() ? '照片處理中...' : '暫無照片'}
                </p>
                {imageError && (
                  <button 
                    className="retry-photo-btn"
                    onClick={handleRetryClick}
                  >
                    重新載入
                  </button>
                )}
              </div>
            )}
          </div>
        </div>

        {/* 學生資訊 */}        
        <div className="student-info-section">
          <h2>學生資訊</h2>
          
          <div className="info-grid">
            <div className="info-item">
              <span className="label">姓名:</span>
              <span className="value">{user?.name || '未提供'}</span>
            </div>
            <div className="info-item">
              <span className="label">學制:</span>
              <span className="value">{user?.detailed_info?.basic_info?.學制 || '未知'}</span>
            </div>
            <div className="info-item">
              <span className="label">科系:</span>
              <span className="value">{user?.department || '未提供'}</span>
            </div>
            <div className="info-item">
              <span className="label">班級:</span>
              <span className="value">{user?.class_name || '未提供'}</span>
            </div>
            <div className="info-item">
              <span className="label">學號:</span>
              <span className="value">{user?.student_id || '未提供'}</span>
            </div>
            <div className="info-item">
              <span className="label">在學狀態:</span>
              <span className="value">{user?.detailed_info?.basic_info?.在學狀態 || '未知'}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Profile;
