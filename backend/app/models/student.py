from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class LoginRequest(BaseModel):
    student_id: str
    password: str

class StudentInfo(BaseModel):
    student_id: str
    name: str
    department: str
    grade: str
    class_name: str

class DetailedStudentInfo(BaseModel):
    """詳細學生資訊 (從 STDSYS 爬取)"""
    student_id: str
    basic_info: Dict[str, str]  # 姓名、學制、科系、班級、學號、在學狀態
    other_info: Dict[str, str]  # 電子信箱、性別等非敏感資訊
    extraction_info: Dict[str, Any]  # 提取相關資訊

class Course(BaseModel):
    course_code: Optional[str] = None
    course_name: str
    credits: Optional[int] = 0
    instructor: Optional[str] = "待更新"
    time_slot: Optional[str] = "待更新"
    classroom: Optional[str] = "待更新"

class Grade(BaseModel):
    course_code: str
    course_name: str
    credits: int
    grade: str
    gpa_points: float

class Schedule(BaseModel):
    student_id: Optional[str] = None
    courses: List[Course]
    semester: Optional[Dict[str, Any]] = None
    last_updated: Optional[str] = None
    formatted_table: Optional[Dict[str, Any]] = None  # 格式化課表表格

class Transcript(BaseModel):
    grades: List[Grade]
    total_credits: int
    gpa: float

class StudentData(BaseModel):
    student_info: StudentInfo
    schedule: Optional[Schedule] = None
    transcript: Optional[Transcript] = None
    detailed_info: Optional[Dict[str, Any]] = None  # 新增：詳細資訊欄位
