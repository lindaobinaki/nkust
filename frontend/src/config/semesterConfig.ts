/**
 * 學期選擇器配置
 * 統一管理所有頁面的學期選擇器選項
 */

export interface SemesterOption {
  value: string;
  label: string;
}

export interface SemesterConfig {
  academicYears: SemesterOption[];
  semesters: SemesterOption[];
  defaultAcademicYear: string;
  defaultSemester: string;
}

export const semesterConfig: SemesterConfig = {
  // 學年度選項
  academicYears: [
    { value: "114", label: "114 學年度" },
    { value: "113", label: "113 學年度" },
    { value: "112", label: "112 學年度" },
    { value: "111", label: "111 學年度" },
    { value: "110", label: "110 學年度" },
    { value: "109", label: "109 學年度" }
  ],
  
  // 學期選項
  semesters: [
    { value: "1", label: "第 1 學期" },
    { value: "2", label: "第 2 學期" }
  ],
  
  // 預設值
  defaultAcademicYear: "114",
  defaultSemester: "1"
};

/**
 * 格式化學期顯示文字
 */
export const formatSemesterDisplay = (academicYear: string, semester: string): string => {
  return `${academicYear}，${semester}`;
};

/**
 * 獲取學年度標籤
 */
export const getAcademicYearLabel = (value: string): string => {
  const option = semesterConfig.academicYears.find(year => year.value === value);
  return option ? option.label : value;
};

/**
 * 獲取學期標籤
 */
export const getSemesterLabel = (value: string): string => {
  const option = semesterConfig.semesters.find(sem => sem.value === value);
  return option ? option.label : `第 ${value} 學期`;
};
