import React from 'react';
import SemesterSelector from '../../components/SemesterSelector/SemesterSelector';
import { useCalendarScript } from '../../script/calendarScript';
import '../../styles/Calendar.css';

const Calendar: React.FC = () => {
  const {
    // State
    loading,
    selectedSemester,
    selectedCategory,
    categories,
    calendarEvents,
    selectedDate,
    calendarDays,
    monthName,
    
    // Handlers
    handleSemesterChange,
    handleRefresh,
    handleCategoryChange,
    navigateMonth,
    handleDateClick,
    
    // Computed values
    canNavigatePrev,
    canNavigateNext,
  } = useCalendarScript();

  return (
    <div className="calendar-page">
      <h1 className="page-header">📅 行事曆</h1>
      
      {/* 學期選擇器與類別篩選器 */}
      <div className="semester-selector-container">
          <SemesterSelector
            academicYear={selectedSemester.academicYear}
            semester={selectedSemester.semester}
            onSemesterChange={handleSemesterChange}
            disabled={loading}
            showRefreshButton={true}
            onRefresh={handleRefresh}
            refreshDisabled={loading}
            refreshText={loading ? '載入中...' : '🔄 重新整理'}
          />
          
          {/* 類別篩選器 */}
          <label>類別:</label>
          <select 
            value={selectedCategory}
            onChange={handleCategoryChange}
            disabled={loading}
            className="category-select"
          >
            <option value="">不分類</option>
            {Object.entries(categories).map(([code, name]) => (
              <option key={code} value={code}>
                {name}
              </option>
            ))}
          </select>
        </div>

      {loading && (
        <div className="loading-indicator">
          載入中...
        </div>
      )}

      <div className="calendar-container">
        {/* 說明文字 */}
        <div className="calendar-info">
          <div className="info-card">
            <h3>📅 {selectedSemester.academicYear} 學年度第 {selectedSemester.semester} 學期行事曆</h3>
            <div className="usage-tips">
              <span className="tip-item">🎯 點擊有事件的日期查看詳情</span>
            </div>
          </div>
        </div>

        {/* 月份導航 */}
        <div className="calendar-header">
          <button 
            className={`nav-button prev-button ${!canNavigatePrev() ? 'disabled' : ''}`}
            onClick={() => navigateMonth('prev')}
            disabled={loading || !canNavigatePrev()}
            title={canNavigatePrev() ? '上一個月' : '已到學期最早月份'}
          >
            <span className="nav-icon">‹</span>
          </button>
          <div className="current-month-container">
            <h2 className="current-month">{monthName}</h2>
          </div>
          <button 
            className={`nav-button next-button ${!canNavigateNext() ? 'disabled' : ''}`}
            onClick={() => navigateMonth('next')}
            disabled={loading || !canNavigateNext()}
            title={canNavigateNext() ? '下一個月' : '已到學期最晚月份'}
          >
            <span className="nav-icon">›</span>
          </button>
        </div>

        {/* 星期標題 */}
        <div className="calendar-weekdays">
          {['日', '一', '二', '三', '四', '五', '六'].map((day, index) => (
            <div key={index} className="weekday">
              {day}
            </div>
          ))}
        </div>

        {/* 日曆格子 */}
        <div className="calendar-grid">
          {calendarDays.map((day, index) => {
            const today = new Date();
            const isToday = day.date.toDateString() === today.toDateString();
            const isSelected = selectedDate && day.date.toDateString() === selectedDate.toDateString();
            
            return (
              <div
                key={index}
                className={`calendar-day ${!day.isCurrentMonth ? 'other-month' : ''} ${
                  day.events.length > 0 ? 'has-events' : ''
                } ${isSelected ? 'selected' : ''} ${isToday ? 'today' : ''}`}
                onClick={() => handleDateClick(day)}
              >
                <div className="day-number">{day.dayNumber}</div>
                {day.events.length > 0 && day.isCurrentMonth && (
                  <div className="events-indicator">
                    <div className="event-codes">
                      {day.events.map((event, eventIndex) => (
                        <span key={eventIndex} className={`event-code-badge code-${event.code}`}>
                          {event.code}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* 選中日期的事件詳情 */}
        {selectedDate && (
          <div className="selected-date-events">
            <br></br>
            <div className="event-detail-header">
              <h3>
                📍 {selectedDate.toLocaleDateString('zh-TW', { 
                  year: 'numeric', 
                  month: 'long', 
                  day: 'numeric',
                  weekday: 'long'
                })} 的行事曆
              </h3>
            </div>
            <div className="events-container">
              {(() => {
                const selectedDay = calendarDays.find(day => day.date.toDateString() === selectedDate.toDateString());
                const events = selectedDay?.events || [];
                
                if (events.length > 0) {
                  return events.map(event => (
                    <div key={event.id} className="event-detail-card">
                      <div className="event-badge">
                        <span className={`event-code code-${event.code}`}>{event.code}</span>
                      </div>
                      <div className="event-content">
                        <div className="event-title">{event.title}</div>
                        <div className="event-meta">
                          <span className="event-category">{event.category}</span>
                          {event.isRange && (
                            <span className="event-duration">
                              📅 {event.start} ~ {event.end}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  ));
                } else {
                  return (
                    <div className="no-events-card">
                      <div className="no-events-icon">📭</div>
                      <p>本日無事件</p>
                    </div>
                  );
                }
              })()}
            </div>
          </div>
        )}

        {/* 行事曆事件總覽 */}
        <div className="events-summary">
          <div className="summary-header">
            <h3>📋 本學期行事曆總覽</h3>
          </div>
          <div className="events-grid">
            {calendarEvents.map(event => (
              <div key={event.id} className="summary-event-card">
                <div className="event-header">
                  <span className={`event-category-tag tag-${event.category}`}>{event.category}</span>
                </div>
                <div className="event-title">{event.title}</div>
                <div className="event-date">📅 {event.start === event.end ? event.start : `${event.start} ~ ${event.end}`}</div>
              </div>
            ))}
            {calendarEvents.length === 0 && !loading && (
              <div className="no-events-summary">
                <div className="no-events-icon">📭</div>
                <h4>尚無行事曆資料</h4>
                <p>本學期目前沒有可顯示的行事曆事件</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Calendar;
