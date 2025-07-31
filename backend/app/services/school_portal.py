import httpx
from bs4 import BeautifulSoup
from typing import Optional, Dict, Any
import json
from app.models.student import StudentInfo, Course, Grade, Schedule, Transcript, StudentData
from app.core.config import settings

class SchoolPortalService:
    def __init__(self):
        self.base_url = settings.school_portal_url
        # 延遲導入避免循環導入
        self._nkust_service = None
        self._mobile_service = None
    
    @property
    def nkust_service(self):
        if self._nkust_service is None:
            from app.services.nkust_portal import nkust_portal_service
            self._nkust_service = nkust_portal_service
        return self._nkust_service
    
    @property
    def mobile_service(self):
        if self._mobile_service is None:
            from app.services.nkust_mobile import nkust_mobile_service
            self._mobile_service = nkust_mobile_service
        return self._mobile_service
    
    async def login(self, student_id: str, password: str) -> Optional[str]:
        """登入校務系統並返回兩個系統的session tokens"""
        try:
            results = {}
            
            # 登入第一個系統 (主校務系統)
            print("🔄 正在登入主校務系統...")
            main_session = self.nkust_service.login(student_id, password)
            if main_session:
                results['main_portal'] = main_session
                print("✅ 主校務系統登入成功")
            else:
                print("❌ 主校務系統登入失敗")
            
            # 登入第二個系統 (行動版)
            print("🔄 正在登入行動版系統...")
            mobile_session = self.mobile_service.login(student_id, password)
            if mobile_session:
                results['mobile_portal'] = mobile_session
                print("✅ 行動版系統登入成功")
            else:
                print("❌ 行動版系統登入失敗")
            
            # 至少一個系統登入成功就算成功
            if results:
                return json.dumps(results, ensure_ascii=False)
            else:
                return None
                
        except Exception as e:
            print(f"登入錯誤: {e}")
            return None
    
    async def get_student_info(self, session_token: str) -> Optional[StudentInfo]:
        """取得學生基本資料"""
        try:
            cookies = json.loads(session_token)
            
            async with httpx.AsyncClient(cookies=cookies) as client:
                response = await client.get(f"{self.base_url}/student_info.php")
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # 解析學生資料 - 需要根據實際HTML結構調整
                student_info = StudentInfo(
                    student_id=self._extract_text(soup, 'student_id_selector'),
                    name=self._extract_text(soup, 'name_selector'),
                    department=self._extract_text(soup, 'department_selector'),
                    grade=self._extract_text(soup, 'grade_selector'),
                    class_name=self._extract_text(soup, 'class_selector')
                )
                
                return student_info
                
        except Exception as e:
            print(f"取得學生資料錯誤: {e}")
            return None
    
    async def get_schedule(self, session_token: str) -> Optional[Schedule]:
        """取得課表資料"""
        try:
            cookies = json.loads(session_token)
            
            async with httpx.AsyncClient(cookies=cookies) as client:
                response = await client.get(f"{self.base_url}/schedule.php")
                soup = BeautifulSoup(response.content, 'html.parser')
                
                courses = []
                # 解析課表 - 需要根據實際HTML結構調整
                course_rows = soup.find_all('tr', class_='course-row')
                
                for row in course_rows:
                    course = Course(
                        course_code=self._extract_text(row, 'course_code_selector'),
                        course_name=self._extract_text(row, 'course_name_selector'),
                        credits=int(self._extract_text(row, 'credits_selector') or 0),
                        instructor=self._extract_text(row, 'instructor_selector'),
                        time_slot=self._extract_text(row, 'time_selector'),
                        classroom=self._extract_text(row, 'classroom_selector')
                    )
                    courses.append(course)
                
                return Schedule(courses=courses)
                
        except Exception as e:
            print(f"取得課表錯誤: {e}")
            return None
    
    async def get_transcript(self, session_token: str) -> Optional[Transcript]:
        """取得成績單資料"""
        try:
            cookies = json.loads(session_token)
            
            async with httpx.AsyncClient(cookies=cookies) as client:
                response = await client.get(f"{self.base_url}/transcript.php")
                soup = BeautifulSoup(response.content, 'html.parser')
                
                grades = []
                # 解析成績 - 需要根據實際HTML結構調整
                grade_rows = soup.find_all('tr', class_='grade-row')
                
                for row in grade_rows:
                    grade = Grade(
                        course_code=self._extract_text(row, 'course_code_selector'),
                        course_name=self._extract_text(row, 'course_name_selector'),
                        credits=int(self._extract_text(row, 'credits_selector') or 0),
                        grade=self._extract_text(row, 'grade_selector'),
                        gpa_points=float(self._extract_text(row, 'gpa_selector') or 0)
                    )
                    grades.append(grade)
                
                # 計算總學分和GPA
                total_credits = sum(grade.credits for grade in grades)
                total_points = sum(grade.gpa_points * grade.credits for grade in grades)
                gpa = total_points / total_credits if total_credits > 0 else 0
                
                return Transcript(
                    grades=grades,
                    total_credits=total_credits,
                    gpa=round(gpa, 2)
                )
                
        except Exception as e:
            print(f"取得成績錯誤: {e}")
            return None
    
    def _extract_text(self, soup, selector: str) -> str:
        """從HTML中提取文字內容"""
        try:
            element = soup.select_one(selector)
            return element.get_text(strip=True) if element else ""
        except:
            return ""

school_portal_service = SchoolPortalService()
