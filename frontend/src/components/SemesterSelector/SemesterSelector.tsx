import React from 'react';
import { semesterConfig, SemesterOption } from '../../config/semesterConfig';
import '../../styles/SemesterSelector.css';

interface SemesterSelectorProps {
  academicYear: string;
  semester: string;
  onSemesterChange: (academicYear: string, semester: string) => void;
  disabled?: boolean;
  className?: string;
  showRefreshButton?: boolean;
  onRefresh?: () => void;
  refreshDisabled?: boolean;
  refreshText?: string;
}

const SemesterSelector: React.FC<SemesterSelectorProps> = ({
  academicYear,
  semester,
  onSemesterChange,
  disabled = false,
  className = '',
  showRefreshButton = false,
  onRefresh,
  refreshDisabled = false,
  refreshText = '🔄 重新整理'
}) => {
  const handleAcademicYearChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    onSemesterChange(e.target.value, semester);
  };

  const handleSemesterChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    onSemesterChange(academicYear, e.target.value);
  };

  return (
    <div className={`semester-selector ${className}`}>
      <label>學年度:</label>
      <select 
        value={academicYear}
        onChange={handleAcademicYearChange}
        disabled={disabled}
      >        {semesterConfig.academicYears.map((year: SemesterOption) => (
          <option key={year.value} value={year.value}>
            {year.label}
          </option>
        ))}
      </select>
      
      <label>學期:</label>
      <select 
        value={semester}
        onChange={handleSemesterChange}
        disabled={disabled}
      >
        {semesterConfig.semesters.map((sem: SemesterOption) => (          <option key={sem.value} value={sem.value}>
            {sem.label}
          </option>
        ))}
      </select>
      
      {showRefreshButton && onRefresh && (
        <button 
          className="refresh-btn"
          onClick={onRefresh}
          disabled={refreshDisabled || disabled}
        >
          {refreshText}
        </button>
      )}
    </div>
  );
};

export default SemesterSelector;
