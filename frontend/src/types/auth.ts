export interface User {
  student_id: string;
  name?: string;
  department?: string;
  grade?: string;
  class_name?: string;
  semester?: string;
  academic_year?: string;
  full_semester_year?: string;
  full_department_class?: string;
  extraction_source?: string;  // 資料來源
  detailed_info?: {
    academic_system?: string;
    enrollment_status?: string;
    extraction_source?: string;
    extraction_time?: string;
    student_number?: string;
    gender?: string;
    email?: string;
    photo_url?: string;
    photo?: string;  // 新增：base64 格式的照片資料
    basic_info?: {
      姓名?: string;
      學制?: string;
      科系?: string;
      班級?: string;
      學號?: string;
      在學狀態?: string;
      性別?: string;
      電子信箱?: string;
      大頭照?: string;  // 新增：照片資料
    };
  };
}

export interface LoginRequest {
  student_id: string;
  password: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user_info: User;
}
