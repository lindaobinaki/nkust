import { useState, useEffect, useCallback } from 'react';
import { semesterConfig } from '../config/semesterConfig';
import { apiService } from '../services/api';

// 行事曆事件介面
interface CalendarEvent {
  id: string;
  title: string;
  start: string;
  end: string;
  code: string;
  category: string;
  academic_year: string;
  semester: string;
  isRange: boolean;
}

// 日曆日期介面
interface CalendarDay {
  date: Date;
  isCurrentMonth: boolean;
  events: CalendarEvent[];
  dayNumber: number;
}

/**
 * Calendar 頁面邏輯
 */
export const useCalendarScript = () => {
  const [loading, setLoading] = useState(false);
  const [selectedSemester, setSelectedSemester] = useState({
    academicYear: semesterConfig.defaultAcademicYear,
    semester: semesterConfig.defaultSemester
  });
  const [selectedCategory, setSelectedCategory] = useState<string>(''); // 空字串表示不分類
  const [categories, setCategories] = useState<Record<string, string>>({});
  const [calendarEvents, setCalendarEvents] = useState<CalendarEvent[]>([]);
  const [currentMonth, setCurrentMonth] = useState(new Date());
  const [selectedDate, setSelectedDate] = useState<Date | null>(null);

  // 檢查當前月份是否在學期範圍內
  const isMonthInSemester = useCallback((year: number, month: number): boolean => {
    const academicYear = parseInt(selectedSemester.academicYear);
    
    if (selectedSemester.semester === '1') {
      // 第一學期跨年：9-12月是學年度+1911年，1月是學年度+1911+1年
      const baseYear = academicYear + 1911; // 例如: 113 + 1911 = 2024
      
      if (month >= 8 && month <= 11) { // 9-12月
        return year === baseYear;
      } else if (month === 0) { // 1月
        return year === baseYear + 1;
      } else {
        return false; // 其他月份不允許
      }
    } else {
      // 第二學期：2-6月都是學年度+1911+1年
      const targetYear = academicYear + 1911 + 1; // 例如: 113 + 1911 + 1 = 2025
      
      if (month >= 1 && month <= 5) { // 2-6月
        return year === targetYear;
      } else {
        return false; // 其他月份不允許
      }
    }
  }, [selectedSemester.academicYear, selectedSemester.semester]);

  // 載入行事曆事件資料
  const loadCalendarEvents = useCallback(async () => {
    setLoading(true);
    try {
      const categoryParam = selectedCategory ? `&category=${selectedCategory}` : '';
      const response = await apiService.get<{
        success: boolean; 
        events: CalendarEvent[];
        total: number;
      }>(`/api/calendar/events?academic_year=${selectedSemester.academicYear}&semester=${selectedSemester.semester}${categoryParam}`);
      
      if (response.success) {
        setCalendarEvents(response.events || []);
      } else {
        console.error('Failed to load calendar events');
        setCalendarEvents([]);
      }
    } catch (error) {
      console.error('Error loading calendar events:', error);
      setCalendarEvents([]);
    } finally {
      setLoading(false);
    }
  }, [selectedSemester.academicYear, selectedSemester.semester, selectedCategory]);

  // 載入類別選項
  const loadCategories = useCallback(async () => {
    try {
      const response = await apiService.get<{
        success: boolean;
        categories: Record<string, string>;
      }>(`/api/calendar/categories`);
      
      if (response.success) {
        setCategories(response.categories || {});
      }
    } catch (error) {
      console.error('Error loading categories:', error);
    }
  }, []);

  // 初始化日曆月份根據預設學期，並自動跳轉到當日
  useEffect(() => {
    const academicYear = parseInt(selectedSemester.academicYear);
    const baseYear = academicYear + 1911; // 民國年轉西元年
    const today = new Date();
    
    // 檢查今天是否在當前學期範圍內
    const isTodayInSemester = isMonthInSemester(today.getFullYear(), today.getMonth());
    
    if (isTodayInSemester) {
      // 如果今天在學期範圍內，跳轉到當前月份並選中今天
      setCurrentMonth(new Date(today.getFullYear(), today.getMonth(), 1));
      setSelectedDate(new Date(today.getFullYear(), today.getMonth(), today.getDate()));
    } else {
      // 如果今天不在學期範圍內，跳轉到學期的第一個月
      if (selectedSemester.semester === '1') {
        // 第一學期從9月開始 (例如: 113學年度 = 2024年9月)
        setCurrentMonth(new Date(baseYear, 8, 1)); // 9月
      } else {
        // 第二學期從2月開始 (例如: 113學年度 = 2025年2月)
        setCurrentMonth(new Date(baseYear + 1, 1, 1)); // 2月
      }
      // 清除選中的日期
      setSelectedDate(null);
    }
  }, [selectedSemester.academicYear, selectedSemester.semester, isMonthInSemester]); // 依據學期變更而更新

  // 額外保護：確保當前月份始終在學期範圍內
  useEffect(() => {
    const currentYear = currentMonth.getFullYear();
    const currentMonthNumber = currentMonth.getMonth();
    
    // 使用 isMonthInSemester 函數檢查
    if (!isMonthInSemester(currentYear, currentMonthNumber)) {
      // 如果當前月份不在學期範圍內，跳轉到學期的第一個月
      const academicYear = parseInt(selectedSemester.academicYear);
      const baseYear = academicYear + 1911; // 民國年轉西元年
      
      if (selectedSemester.semester === '1') {
        setCurrentMonth(new Date(baseYear, 8, 1)); // 9月
      } else {
        setCurrentMonth(new Date(baseYear + 1, 1, 1)); // 2月
      }
    }
  }, [currentMonth, selectedSemester, isMonthInSemester]);

  useEffect(() => {
    loadCalendarEvents();
    loadCategories();
  }, [loadCalendarEvents, loadCategories]);

  // 學期選擇變更
  const handleSemesterChange = (academicYear: string, semester: string) => {
    const newSemester = { academicYear, semester };
    setSelectedSemester(newSemester);
    
    // 檢查今天是否在新學期範圍內
    const today = new Date();
    const academicYearNum = parseInt(academicYear);
    
    // 計算新學期的月份範圍並檢查今天是否在範圍內
    let isTodayInNewSemester = false;
    if (semester === '1') {
      // 第一學期：9-12月和1月
      const baseYear = academicYearNum + 1911;
      const currentYear = today.getFullYear();
      const currentMonth = today.getMonth();
      
      if ((currentMonth >= 8 && currentMonth <= 11 && currentYear === baseYear) ||
          (currentMonth === 0 && currentYear === baseYear + 1)) {
        isTodayInNewSemester = true;
      }
    } else {
      // 第二學期：2-6月
      const targetYear = academicYearNum + 1911 + 1;
      const currentYear = today.getFullYear();
      const currentMonth = today.getMonth();
      
      if (currentMonth >= 1 && currentMonth <= 5 && currentYear === targetYear) {
        isTodayInNewSemester = true;
      }
    }
    
    if (isTodayInNewSemester) {
      // 如果今天在新學期範圍內，跳轉到當前月份並選中今天
      setCurrentMonth(new Date(today.getFullYear(), today.getMonth(), 1));
      setSelectedDate(new Date(today.getFullYear(), today.getMonth(), today.getDate()));
    } else {
      // 如果今天不在新學期範圍內，跳轉到學期的第一個月
      const baseYear = academicYearNum + 1911;
      
      if (semester === '1') {
        // 第一學期從9月開始
        setCurrentMonth(new Date(baseYear, 8, 1)); // 9月
      } else {
        // 第二學期從2月開始
        setCurrentMonth(new Date(baseYear + 1, 1, 1)); // 2月
      }
      // 清除選中的日期
      setSelectedDate(null);
    }
  };

  // 重新載入資料
  const handleRefresh = () => {
    loadCalendarEvents();
  };

  // 類別選擇變更
  const handleCategoryChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setSelectedCategory(e.target.value);
  };

  // 產生日曆的日期陣列
  const generateCalendarDays = (): CalendarDay[] => {
    const year = currentMonth.getFullYear();
    const month = currentMonth.getMonth();
    
    // 首先檢查當前月份是否在學期範圍內
    if (!isMonthInSemester(year, month)) {
      return []; // 如果不在範圍內，返回空陣列
    }
    
    // 當月第一天
    const firstDay = new Date(year, month, 1);
    const lastDay = new Date(year, month + 1, 0);
    
    // 當月第一週的開始日期（週日）
    const startDate = new Date(firstDay);
    startDate.setDate(startDate.getDate() - firstDay.getDay());
    
    // 當月最後一週的結束日期（週六）
    const endDate = new Date(lastDay);
    endDate.setDate(endDate.getDate() + (6 - lastDay.getDay()));
    
    const days: CalendarDay[] = [];
    const current = new Date(startDate);
    
    while (current <= endDate) {
      const dayEvents = calendarEvents.filter(event => {
        const eventStart = new Date(event.start);
        const eventEnd = new Date(event.end);
        const currentDate = new Date(current);
        return currentDate >= eventStart && currentDate <= eventEnd;
      });
      
      days.push({
        date: new Date(current),
        isCurrentMonth: current.getMonth() === month,
        events: dayEvents,
        dayNumber: current.getDate()
      });
      
      current.setDate(current.getDate() + 1);
    }
    
    return days;
  };

  // 月份導航
  const navigateMonth = (direction: 'prev' | 'next') => {
    setCurrentMonth(prev => {
      const newDate = new Date(prev);
      if (direction === 'prev') {
        newDate.setMonth(newDate.getMonth() - 1);
      } else {
        newDate.setMonth(newDate.getMonth() + 1);
      }
      
      // 檢查新月份是否在學期範圍內
      if (isMonthInSemester(newDate.getFullYear(), newDate.getMonth())) {
        return newDate;
      }
      return prev; // 如果超出範圍，保持當前月份
    });
  };

  // 檢查是否可以導航到上一個月
  const canNavigatePrev = (): boolean => {
    const prevMonth = new Date(currentMonth.getFullYear(), currentMonth.getMonth() - 1, 1);
    return isMonthInSemester(prevMonth.getFullYear(), prevMonth.getMonth());
  };

  // 檢查是否可以導航到下一個月
  const canNavigateNext = (): boolean => {
    const nextMonth = new Date(currentMonth.getFullYear(), currentMonth.getMonth() + 1, 1);
    return isMonthInSemester(nextMonth.getFullYear(), nextMonth.getMonth());
  };

  // 點擊日期
  const handleDateClick = (day: CalendarDay) => {
    // 只允許點選當月的日期
    if (!day.isCurrentMonth) {
      return;
    }
    
    setSelectedDate(day.date);
  };

  const calendarDays = generateCalendarDays();
  const monthName = currentMonth.toLocaleDateString('zh-TW', { 
    year: 'numeric', 
    month: 'long' 
  });

  return {
    // State
    loading,
    selectedSemester,
    selectedCategory,
    categories,
    calendarEvents,
    currentMonth,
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
  };
};

export type { CalendarEvent, CalendarDay };
