// 支援跨裝置的API配置
const getAPIBaseURL = (): string => {
  // 調試環境變數
  console.log('🔧 環境變數檢查:', process.env.REACT_APP_API_BASE_URL);
  console.log('🔧 所有環境變數:', process.env);

  // 優先使用環境變數
  if (process.env.REACT_APP_API_BASE_URL) {
    console.log('✅ 使用環境變數 API URL:', process.env.REACT_APP_API_BASE_URL);
    return process.env.REACT_APP_API_BASE_URL;
  }

  const hostname = window.location.hostname;
  const port = window.location.port;
  const protocol = window.location.protocol;

  // 調試信息
  console.log(`🔍 API URL 配置檢測: hostname=${hostname}, port=${port}, protocol=${protocol}`);
  console.log(`🔍 完整 URL: ${window.location.href}`);

  // 自動偵測 API 地址
  let apiUrl: string;

  // 優先使用環境變數設定
  if (process.env.REACT_APP_API_BASE_URL) {
    apiUrl = process.env.REACT_APP_API_BASE_URL;
    console.log(`🌐 使用環境變數設定的API地址: ${apiUrl}`);
  } else {
    // 自動偵測：使用當前主機的 IP，後端端口固定為 8000
    apiUrl = `${protocol}//${hostname}:8000`;
    console.log(`🌐 自動偵測API地址: ${apiUrl}`);
  }

  return apiUrl;
};

const API_BASE_URL = getAPIBaseURL();

// 輸出調試信息
console.log(`🚀 API_BASE_URL 設定為: ${API_BASE_URL}`);

// 網路重試配置
interface RetryConfig {
  maxRetries: number;
  baseDelay: number;
  maxDelay: number;
}

const DEFAULT_RETRY_CONFIG: RetryConfig = {
  maxRetries: 2,
  baseDelay: 500,
  maxDelay: 2000
};

export interface LoginRequest {
  student_id: string;
  password: string;
}

export interface StudentBasicInfo {
  姓名: string;
  學制: string;
  科系: string;
  班級: string;
  學號: string;
  在學狀態: string;
}

export interface DetailedStudentInfo {
  student_id: string;
  basic_info: StudentBasicInfo;
  other_info: Record<string, string>;
  extraction_info: {
    source: string;
    timestamp: string;
    page_title: string;
  };
}

export interface Course {
  course_code: string;
  course_name: string;
  credits: number;
  instructor: string;
  time_slot: string;
  classroom: string;
}

export interface SemesterProgress {
  today: string;
  today_chinese: string;
  current_week: number;
  progress_percentage: number;
  semester_start: string;
  semester_end: string;
  academic_year: string;
  semester: string;
  total_days: number;
  elapsed_days: number;
}

export interface Schedule {
  student_id?: string;
  courses: Course[];
  semester?: Record<string, any>;
  last_updated?: string;
  formatted_table?: {
    weekdays: Array<{
      key: string;
      chinese: string;
      english: string;
    }>;
    time_slots: Array<{
      period: string;
      start_time: string;
      end_time: string;
      display: string;
    }>;
    schedule: Record<string, {
      period: string;
      display: string;
      start_time: string;
      end_time: string;
      courses: Record<string, {
        day_chinese: string;
        day_english: string;
        course: {
          course_name: string;
          instructor: string;
          classroom: string;
          course_code: string;
          credits: number;
          formatted_text: string;
        } | null;
      }>;
    }>;
    summary: {
      total_periods: number;
      total_weekdays: number;
      courses_count: number;
      mapped_courses: number;
    };
  };
}

export interface StudentData {
  student_info: {
    student_id: string;
    name: string;
    department: string;
    grade: string;
    class_name: string;
    academic_year?: string;
    semester?: string;
  };
  schedule?: Schedule;
  transcript?: any;
  detailed_info?: {
    academic_system?: string;
    enrollment_status?: string;
    extraction_source?: string;
    extraction_time?: string;
    student_number?: string;
    gender?: string;
    email?: string;
  };
}

export interface Grade {
  course_name: string;
  credits: number;
  required_optional: string;
  midterm_score: string;
  final_score: string;
  score: string; // 主要成績（優先使用final_score，然後midterm_score）
  notes: string;
}

export interface GradesSummary {
  student_info: {
    student_id: string;
    student_name: string;
    academic_year: string;
    semester: string;
  };
  academic_performance: {
    gpa: number;
    total_credits: number;
    earned_credits: number;
    total_courses: number;
    credit_completion_rate: number;
  };
  grade_distribution: {
    counts: {
      A: number;
      B: number;
      C: number;
      D: number;
      F: number;
      Other: number;
    };
    percentages: {
      A_percentage: number;
      B_percentage: number;
      C_percentage: number;
      D_percentage: number;
      F_percentage: number;
      Other_percentage: number;
    };
    total_courses: number;
  };
  extraction_time: string;
}

export interface GradesResponse {
  success: boolean;
  message: string;
  data: GradesData;
}

export interface GradesData {
  student_name: string;
  student_id: string;
  academic_year: string;
  semester: string;
  grades: Grade[];
  statistics: {
    overall_average: string;
    conduct_score: string;
    class_rank: string;
    class_total: string;
    department_rank: string;
    department_total: string;
  };
  grades_table_found: boolean;
  total_credits: number;
  earned_credits: number;
  gpa: number;
  semester_summary: {
    total_courses: number;
    total_credits: number;
    earned_credits: number;
    gpa: number;
    credit_completion_rate: number;
  };
  extraction_time: string;
  no_data?: boolean;  // 標識是否為無相關資料
  message?: string;   // 訊息內容
}

// 請假相關類型定義
export interface LeaveRecord {
  '日期': string;
  '假單編號': string;
  '請假節次': string;
  '主要假別': string;
  '請假節數': string;
  '假別統計'?: Record<string, number>;
  [key: string]: string | Record<string, number> | undefined;  // 允許其他動態欄位
}

export interface LeavesData {
  leaves: LeaveRecord[];
  total_count: number;
  last_updated: string;
  academic_year?: string;
  semester?: string;
}

export interface LeavesResponse {
  success: boolean;
  message: string;
  data: LeavesData;
}

// 期中預警相關類型定義
export interface Warning {
  course_name: string;
  class_name: string;
  group: string;
  instructor: string;
  warning_status: string;
  warning_reason: string;
  remarks: string;
  academic_year: string;
  semester: string;
}

export interface MidWarningData {
  student_name: string;
  student_id: string;
  academic_year: string;
  semester: string;
  warnings: Warning[];
  warning_table_found: boolean;
  total_warnings: number;
  extraction_time: string;
  no_data?: boolean;  // 標識是否為無相關資料
  message?: string;   // 訊息內容
}

export interface MidWarningResponse {
  success: boolean;
  message: string;
  data: MidWarningData;
}

export interface MidWarningSummary {
  student_info: {
    student_id: string;
    student_name: string;
    academic_year: string;
    semester: string;
  };
  warning_statistics: {
    total_warnings: number;
    warning_courses: number;
    has_warnings: boolean;
    warning_table_found: boolean;
  };
  warning_details: Warning[];
  extraction_time: string;
}

// 英語成績相關類型定義
export interface EnglishScore {
  證照名稱: string;
  證書號碼: string;
  生效日期: string;
  總分: string;
  聽: string;
  讀: string;
  說: string;
  寫: string;
  CEFR: string;
}

export interface EnglishScoresData {
  success: boolean;
  student_id: string;
  scores: EnglishScore[];
  summary: {
    total_count: number;
    has_scores: boolean;
    highest_score: number | null;
    latest_exam: EnglishScore | null;
  };
  message: string;
}

export interface EnglishScoresResponse {
  success: boolean;
  data: EnglishScoresData;
  message: string;
  cached?: boolean;
}

export interface EnglishScoreRequest {
  student_id: string;
  password: string;
}

// ============= 繳費相關介面定義 =============

export interface PaymentItem {
  academic_year?: string;
  semester?: string;
  fee_name: string;
  full_description?: string;
  amount: number;
  paid_amount: number;
  unpaid_amount: number;
  status: string;
  due_date?: string;
  contact_info?: string;
  fee_code?: string;
  param_year?: string;
  param_semester?: string;
  param_type?: string;
  receipt_no?: string;
  pdf_download_url?: string;
  go_selclick_params?: {
    ls_syear: string;
    ls_ssms: string;
    ls_serlno: string;
    ls_clsid: string;
    ls_dgrid: string;
    ls_untid: string;
    chk_item: string;
  };
}

export interface PaymentSemesterInfo {
  academic_year: string;
  semester: string;
  student_name?: string;
}

export interface PaymentFinancialSummary {
  total_amount: number;
  paid_amount: number;
  unpaid_amount: number;
  payment_status: string;
  due_date?: string;
}

export interface PaymentData {
  success?: boolean;
  student_id: string;
  semester_info: PaymentSemesterInfo;
  payment_items: PaymentItem[];
  payment_items_count?: number;
  total_amount?: number;
  paid_amount?: number;
  unpaid_amount?: number;
  payment_status?: string;
  due_date?: string;
  payment_table_found?: boolean;
  extraction_time?: string;
  raw_html_length?: number;
  financial_summary?: PaymentFinancialSummary;
  last_updated?: string;
}

export interface PaymentResponse {
  success: boolean;
  message: string;
  data: PaymentData;
  cached?: boolean;
}

export interface PaymentStatusResult {
  success: boolean;
  student_id: string;
  payment_status: string;
  unpaid_amount: number;
  has_unpaid: boolean;
  due_date?: string;
  is_overdue: boolean;
  urgent: boolean;
  message: string;
}

export interface PaymentStatusResponse {
  success: boolean;
  message: string;
  data: PaymentStatusResult;
  cached?: boolean;
}

export interface PaymentSummaryResult {
  success: boolean;
  student_id: string;
  academic_year: string;
  semester: string;
  raw_html: string;
  parsed_info: {
    student_name?: string;
    student_id?: string;
    payment_items_count: number;
    total_amount: number;
    paid_amount: number;
    unpaid_amount: number;
    payment_items: PaymentItem[];
    payment_table_found: boolean;
    payment_table_html?: string;
    payment_status: string;
    due_date?: string;
  };
  query_time: string;
}

export interface PaymentSummaryResponse {
  success: boolean;
  message: string;
  data: PaymentSummaryResult;
  cached?: boolean;
}

// ============= 繳費相關介面定義結束 =============

// ============= 收據相關介面定義開始 =============

export interface ReceiptItem {
  academic_year?: string;
  semester?: string;
  fee_name: string;
  full_description?: string;
  amount: number;
  paid_amount: number;
  status: string;
  receipt_no?: string;
  receipt_date?: string;
  payment_method?: string;
  transaction_id?: string;
  fee_code?: string;
  go_selclick_params?: {
    ls_syear: string;
    ls_ssms: string;
    ls_serlno: string;
    ls_clsid: string;
    ls_dgrid: string;
    ls_untid: string;
    chk_item: string;
  };
}

export interface ReceiptData {
  success?: boolean;
  student_id: string;
  student_name?: string;
  semester_info: {
    academic_year: string;
    semester: string;
    student_name?: string;
  };
  receipt_items: ReceiptItem[];
  receipt_items_count?: number;
  total_paid_amount?: number;
  receipt_table_found?: boolean;
  receipt_table_html?: string;
  query_date?: string;
  extraction_time?: string;
  last_updated?: string;
}

export interface ReceiptResponse {
  success: boolean;
  message: string;
  data: ReceiptData;
  cached?: boolean;
}

export interface ReceiptSummaryResult {
  total_count: number;
  paid_count: number;
  total_paid_amount: number;
  receipt_status: string;
  academic_year?: string;
  semester?: string;
  extraction_time: string;
  last_updated: string;
}

export interface ReceiptSummaryResponse {
  success: boolean;
  message: string;
  data: ReceiptSummaryResult;
  cached?: boolean;
}

// ============= 收據相關介面定義結束 =============

class ApiService {
  private getAuthHeaders(): HeadersInit {
    const token = localStorage.getItem('access_token');
    return {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` })
    };
  }

  // 網路重試函數
  private async retryRequest(
    requestFn: () => Promise<Response>,
    config: RetryConfig = DEFAULT_RETRY_CONFIG
  ): Promise<Response> {
    let lastError: Error = new Error('Unknown error');

    for (let attempt = 0; attempt <= config.maxRetries; attempt++) {
      try {
        const response = await Promise.race([
          requestFn(),
          new Promise<never>((_, reject) =>
            setTimeout(() => reject(new Error('Request timeout')), 10000)
          )
        ]);

        // 如果請求成功或是業務邏輯錯誤（不需要重試），直接返回
        if (response.ok || response.status < 500) {
          return response;
        }

        // 伺服器錯誤，準備重試
        throw new Error(`Server error: ${response.status}`);
      } catch (error) {
        lastError = error instanceof Error ? error : new Error(String(error));

        // 最後一次嘗試，不再重試
        if (attempt === config.maxRetries) {
          break;
        }

        // 計算延遲時間（指數退避）
        const delay = Math.min(
          config.baseDelay * Math.pow(2, attempt),
          config.maxDelay
        );

        console.warn(`Request failed (attempt ${attempt + 1}/${config.maxRetries + 1}), retrying in ${delay}ms:`, lastError.message);
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }

    throw lastError;
  }

  async post<T>(endpoint: string, data: any): Promise<T> {
    const fullUrl = `${API_BASE_URL}${endpoint}`;
    console.log(`🌐 POST 請求到: ${fullUrl}`);

    const response = await this.retryRequest(() =>
      fetch(fullUrl, {
        method: 'POST',
        headers: this.getAuthHeaders(),
        body: JSON.stringify(data),
        credentials: 'include' // 確保攜帶 cookies 和 session
      })
    );

    if (!response.ok) {
      let errorData = null;
      let errorMessage = '請求失敗';

      try {
        errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || `HTTP ${response.status}: ${response.statusText}`;
      } catch {
        errorMessage = `HTTP ${response.status}: ${response.statusText}`;
      }

      // 提供更詳細的錯誤資訊
      if (response.status === 0 || !response.status) {
        errorMessage = '網路連接失敗，請檢查網路設定和伺服器地址';
      } else if (response.status >= 500) {
        errorMessage = `伺服器內部錯誤 (${response.status})，請稍後再試`;
      } else if (response.status === 404) {
        errorMessage = '登入逾時，請重新登入\n如果錯誤仍然存在 請通知網站管理員';
      } else if (response.status === 412) {
        errorMessage = '需要重新驗證密碼以獲取英語成績';
      }

      // 創建包含完整錯誤資訊的 Error 物件
      const error = new Error(errorMessage) as any;
      error.response = {
        status: response.status,
        data: errorData
      };

      throw error;
    }

    return response.json();
  }

  async get<T>(endpoint: string): Promise<T> {
    const response = await this.retryRequest(() =>
      fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'GET',
        headers: this.getAuthHeaders(),
        credentials: 'include' // 確保攜帶 cookies 和 session
      })
    );

    if (!response.ok) {
      let errorMessage = '請求失敗';
      try {
        const error = await response.json();
        errorMessage = error.detail || error.message || `HTTP ${response.status}: ${response.statusText}`;
      } catch {
        errorMessage = `HTTP ${response.status}: ${response.statusText}`;
      }

      // 提供更詳細的錯誤資訊
      if (response.status === 0 || !response.status) {
        errorMessage = '網路連接失敗，請檢查網路設定和伺服器地址';
      } else if (response.status >= 500) {
        errorMessage = `伺服器內部錯誤 (${response.status})，請稍後再試`;
      } else if (response.status === 404) {
        errorMessage = '登入逾時，請重新登入\n如果錯誤仍然存在 請通知網站管理員';
      } else if (response.status === 412) {
        errorMessage = '需要重新驗證密碼以獲取英語成績';
      }

      throw new Error(errorMessage);
    }

    return response.json();
  }

  // 測試API連接的方法
  async testConnection(): Promise<boolean> {
    try {
      // 使用動態偵測的 API URL 進行健康檢查
      const healthUrl = `${API_BASE_URL}/health`;
      console.log(`🔍 測試連接: ${healthUrl}`);

      const response = await fetch(healthUrl, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include' // 確保攜帶 cookies 和 session
      });

      const isConnected = response.ok;
      console.log(`${isConnected ? '✅' : '❌'} 連接測試結果: ${isConnected}`);
      return isConnected;
    } catch (error) {
      console.error('❌ 連接測試失敗:', error);
      return false;
    }
  }

  // 獲取當前API基礎URL
  getBaseURL(): string {
    return API_BASE_URL;
  }

  // 用戶登入 (自動執行用戶資訊爬取)
  async login(loginData: LoginRequest): Promise<StudentData> {
    console.log('🔐 開始登入流程...');
    console.log(`🔍 API_BASE_URL: ${API_BASE_URL}`);
    console.log(`🔍 完整登入 URL: ${API_BASE_URL}/api/auth/login`);
    const result = await this.post<StudentData>('/api/auth/login', loginData);

    if (result.detailed_info) {
      console.log('✅ 登入成功，已自動獲取詳細用戶資訊');
      console.log(`📋 資料來源: ${result.detailed_info.extraction_source}`);
      console.log(`⏰ 更新時間: ${result.detailed_info.extraction_time}`);
    } else {
      console.log('⚠️ 登入成功，但詳細資訊獲取失敗');
    }

    return result;
  }

  // 獲取詳細學生資訊
  async getDetailedStudentInfo(studentId: string): Promise<DetailedStudentInfo> {
    console.log('🔍 獲取詳細學生資訊...');
    return this.get<DetailedStudentInfo>(`/api/student/detailed-info/${studentId}`);
  }

  // 獲取課表 (自動執行課表爬取)
  async getSchedule(studentId: string): Promise<Schedule> {
    console.log('📅 開始獲取課表...');
    const result = await this.get<Schedule>(`/api/student/schedule/${studentId}`);
    console.log('✅ 課表獲取完成');
    return result;
  }

  // 獲取指定學期課表
  async getSemesterSchedule(studentId: string, academicYear: string = "113", semester: string = "2"): Promise<any> {
    console.log(`📅 開始獲取 ${academicYear} 學年第 ${semester} 學期課表...`);
    const result = await this.get<any>(`/api/student/schedule/semester/${studentId}?academic_year=${academicYear}&semester=${semester}`);
    console.log('✅ 學期課表獲取完成', result);
    return result;
  }

  // 獲取學期進度資訊
  async getSemesterProgress(): Promise<SemesterProgress> {
    return this.get<SemesterProgress>('/api/semester/semester-progress');
  }

  // 成績查詢相關API
  async getCurrentGrades(studentId: string): Promise<GradesResponse> {
    return this.get<GradesResponse>(`/api/grades/current/${studentId}`);
  }

  async getSemesterGrades(studentId: string, academicYear: string = "113", semester: string = "2"): Promise<GradesResponse> {
    return this.get<GradesResponse>(`/api/grades/semester/${studentId}?academic_year=${academicYear}&semester=${semester}`);
  }

  async getGradesSummary(studentId: string): Promise<GradesSummary> {
    return this.get<GradesSummary>(`/api/grades/summary/${studentId}`);
  }

  // 請假查詢相關API
  async getCurrentLeaves(studentId: string): Promise<LeavesResponse> {
    console.log('📝 開始獲取當前學期請假記錄...');
    const result = await this.get<LeavesResponse>(`/api/leaves/current/${studentId}`);
    console.log('✅ 請假記錄獲取完成');
    return result;
  }

  async getSemesterLeaves(studentId: string, academicYear: string = "113", semester: string = "2"): Promise<LeavesResponse> {
    console.log(`📝 開始獲取 ${academicYear} 學年度第 ${semester} 學期請假記錄...`);
    const result = await this.get<LeavesResponse>(`/api/leaves/semester/${studentId}?academic_year=${academicYear}&semester=${semester}`);
    console.log('✅ 請假記錄獲取完成');
    return result;
  }

  // 期中預警查詢相關API
  async getCurrentMidWarning(studentId: string): Promise<MidWarningResponse> {
    console.log('⚠️ 開始獲取當前學期期中預警...');
    const result = await this.get<MidWarningResponse>(`/api/midwarning/current/${studentId}`);
    console.log('✅ 期中預警獲取完成');
    return result;
  }

  async getSemesterMidWarning(studentId: string, academicYear: string = "113", semester: string = "2"): Promise<MidWarningResponse> {
    console.log(`⚠️ 開始獲取 ${academicYear} 學年度第 ${semester} 學期期中預警...`);
    const result = await this.get<MidWarningResponse>(`/api/midwarning/semester/${studentId}?academic_year=${academicYear}&semester=${semester}`);
    console.log('✅ 期中預警獲取完成');
    return result;
  }

  async getMidWarningSummary(studentId: string): Promise<MidWarningSummary> {
    return this.get<MidWarningSummary>(`/api/midwarning/summary/${studentId}`);
  }

  // 獲取英語成績 (需要重新輸入密碼)
  async getEnglishScores(studentId: string, password: string): Promise<EnglishScoresResponse> {
    console.log('📚 開始獲取英語成績...');
    const result = await this.post<EnglishScoresResponse>('/api/english/scores', {
      student_id: studentId,
      password: password
    });
    console.log('✅ 英語成績獲取完成');
    return result;
  }

  // 從快取獲取英語成績
  async getCachedEnglishScores(studentId: string): Promise<EnglishScoresResponse> {
    console.log('💾 從快取獲取英語成績...');
    return this.get<EnglishScoresResponse>(`/api/english/scores/${studentId}`);
  }

  // 重新整理英語成績
  async refreshEnglishScores(studentId: string, password: string): Promise<EnglishScoresResponse> {
    console.log('🔄 重新整理英語成績...');
    const result = await this.post<EnglishScoresResponse>('/api/english/refresh', {
      student_id: studentId,
      password: password
    });
    console.log('✅ 英語成績重新整理完成');
    return result;
  }

  // 登出
  async logout(studentId: string): Promise<{ message: string }> {
    return this.post('/api/auth/logout', { student_id: studentId });
  }


// ============= 繳費查詢 API =============
  
  // 獲取當前學期繳費記錄 - 更新為新版 API
  async getCurrentPayments(studentId: string): Promise<PaymentResponse> {
    console.log('💳 開始獲取當前學期繳費記錄（新版 API）...');
    try {
      const result = await this.post<PaymentResponse>(`/api/payments/current/${studentId}`, {
        student_id: studentId
      });
      console.log('✅ 當前學期繳費記錄獲取完成（新版）');
      return result;
    } catch (error: any) {
      // 為當前繳費記錄請求提供更具體的錯誤信息
      if (error.message.includes('登入逾時') || error.message.includes('SESSION_NOT_FOUND')) {
        throw new Error('無法獲取當前繳費記錄，可能原因：\n• 需要完整登入主校務系統\n• 目前只有手機版登入權限\n• Session 已過期\n\n請重新登入或聯絡管理員');
      }
      throw error;
    }
  }

  // 獲取指定學期繳費記錄 - 更新為新版 API
  async getSemesterPayments(
    studentId: string, 
    academicYear?: string, 
    semester?: string
  ): Promise<PaymentResponse> {
    console.log('💳 開始獲取學期繳費記錄（新版 API）...');
    
    const requestData: any = {
      student_id: studentId
    };
    
    if (academicYear) requestData.academic_year = academicYear;
    if (semester) requestData.semester = semester;
    
    try {
      const result = await this.post<PaymentResponse>('/api/payments/semester/${studentId}?${params.toString()}', requestData);
      console.log('✅ 學期繳費記錄獲取完成（新版）');
      return result;
    } catch (error: any) {
      // 為繳費請求提供更具體的錯誤信息
      if (error.message.includes('登入逾時') || error.message.includes('SESSION_NOT_FOUND')) {
        throw new Error('無法獲取繳費記錄，可能原因：\n• 需要完整登入主校務系統\n• 目前只有手機版登入權限\n• Session 已過期\n\n請重新登入或聯絡管理員');
      }
      throw error;
    }
  }

  // 檢查繳費狀態 - 使用新版 query API 來獲取狀態資訊
  async getPaymentStatus(
    studentId: string, 
    academicYear?: string, 
    semester?: string
  ): Promise<PaymentStatusResponse> {
    console.log('🔍 開始檢查繳費狀態（通過 query API）...');
    
    const requestData: any = {
      student_id: studentId
    };
    
    if (academicYear) requestData.academic_year = academicYear;
    if (semester) requestData.semester = semester;
    
    try {
      const result = await this.post<PaymentResponse>('/api/payments/summary/${studentId}', requestData);
      
      if (result.success && result.data) {
        // 將 query 結果轉換為 status 格式
        const statusResult: PaymentStatusResponse = {
          success: true,
          message: result.message,
          data: {
            success: true,
            student_id: studentId,
            payment_status: result.data.payment_status || '未知',
            unpaid_amount: result.data.unpaid_amount || 0,
            has_unpaid: (result.data.unpaid_amount || 0) > 0,
            is_overdue: false, // 需要從 payment_items 中判斷
            urgent: false,
            message: result.message,
            due_date: undefined
          }
        };
        
        console.log('✅ 繳費狀態檢查完成（新版）');
        return statusResult;
      } else {
        throw new Error(result.message || '獲取繳費狀態失敗');
      }
    } catch (error: any) {
      // 為繳費狀態請求提供更具體的錯誤信息
      if (error.message.includes('登入逾時') || error.message.includes('SESSION_NOT_FOUND')) {
        throw new Error('無法檢查繳費狀態，可能原因：\n• 需要完整登入主校務系統\n• 目前只有手機版登入權限\n• Session 已過期\n\n請重新登入或聯絡管理員');
      }
      throw error;
    }
  }

  // 獲取繳費摘要（包含原始HTML）- 使用新版 query API
  async getPaymentSummary(
    studentId: string, 
    academicYear?: string, 
    semester?: string
  ): Promise<PaymentSummaryResponse> {
    console.log('📊 開始獲取繳費摘要（通過 query API）...');
    
    const requestData: any = {
      student_id: studentId
    };
    
    if (academicYear) requestData.academic_year = academicYear;
    if (semester) requestData.semester = semester;
    
    try {
      const result = await this.post<PaymentResponse>('/api/payments/query', requestData);
      
      if (result.success && result.data) {
        // 將 query 結果轉換為 summary 格式
        const summaryResult: PaymentSummaryResponse = {
          success: true,
          message: result.message,
          data: {
            success: true,
            student_id: studentId,
            academic_year: academicYear || '114',
            semester: semester || '1',
            raw_html: '', // 新版 API 不返回原始 HTML
            parsed_info: {
              student_name: '',
              student_id: studentId,
              payment_items_count: result.data.payment_items?.length || 0,
              total_amount: result.data.total_amount || 0,
              paid_amount: result.data.paid_amount || 0,
              unpaid_amount: result.data.unpaid_amount || 0,
              payment_status: result.data.payment_status || '未知',
              payment_items: result.data.payment_items || [],
              payment_table_found: (result.data.payment_items?.length || 0) > 0,
              payment_table_html: '', // 新版 API 不返回原始 HTML
              due_date: result.data.due_date || undefined
            },
            query_time: new Date().toISOString()
          }
        };
        
        console.log('✅ 繳費摘要獲取完成（新版）');
        return summaryResult;
      } else {
        throw new Error(result.message || '獲取繳費摘要失敗');
      }
    } catch (error: any) {
      console.error('❌ 獲取繳費摘要失敗:', error);
      throw error;
    }
  }



  // 獲取繳費單 PDF URL（新版，直接返回 PDF URL，不使用代理）
  async getPaymentPdfUrl(paymentItem: PaymentItem, studentId: string): Promise<{
    success: boolean;
    message: string;
    data?: {
      pdf_url: string;
      pdf_filename?: string;
      fee_name?: string;
      view_type: string;
      timestamp: string;
    };
    pdf_url?: string;
    proxy_url?: string;
    pdf_filename?: string;
    fee_name?: string;
  }> {
    console.log('🔗 開始獲取繳費單 PDF URL（新版 API）...');
    
    if (!studentId) {
      throw new Error('缺少學生ID，請重新登入');
    }

    if (!paymentItem.go_selclick_params) {
      throw new Error('缺少 go_selclick_params 參數');
    }

    try {
      // 使用新的 payments API 端點
      const result = await this.post<{
        success: boolean;
        message: string;
        data?: {
          pdf_url: string;
          pdf_filename?: string;
          fee_name?: string;
          view_type: string;
          timestamp: string;
        };
      }>('/api/payments/view', {
        student_id: studentId,
        payment_item: paymentItem
      });
      
      if (result.success && result.data?.pdf_url) {
        console.log('✅ 成功獲取繳費單 PDF URL（新版）');
        console.log('📄 PDF URL:', result.data.pdf_url);
        
        // 返回新格式，同時保持向後兼容
        return {
          success: true,
          message: result.message,
          data: result.data,
          pdf_url: result.data.pdf_url,  // 向後兼容
          pdf_filename: result.data.pdf_filename,
          fee_name: result.data.fee_name
        };
      } else {
        console.error('❌ 新版 API 獲取失敗:', result);
        return {
          success: false,
          message: result.message || '無法獲取繳費單 PDF URL'
        };
      }
    } catch (error) {
      console.error('❌ 獲取繳費單 PDF URL 時發生錯誤:', error);
      
      // 如果是網路錯誤，提供更具體的錯誤訊息
      if (error instanceof Error) {
        if (error.message.includes('401')) {
          return {
            success: false,
            message: 'Session 已過期，請重新登入'
          };
        } else if (error.message.includes('400')) {
          return {
            success: false,
            message: '請求參數錯誤，請重新嘗試'
          };
        } else if (error.message.includes('500')) {
          return {
            success: false,
            message: '伺服器內部錯誤，請稍後再試'
          };
        }
      }
      
      return {
        success: false,
        message: error instanceof Error ? error.message : '獲取繳費單失敗'
      };
    }
  }
  // ============= 收據相關 API 方法開始 =============

  // 獲取當前學期收據記錄
  async getCurrentReceipts(studentId: string): Promise<ReceiptResponse> {
    console.log('🧾 開始獲取當前學期收據記錄...');

    if (!studentId) {
      throw new Error('缺少學生ID，請重新登入');
    }

    const result = await this.get<ReceiptResponse>(`/api/receipts/current/${studentId}`);
    console.log('✅ 當前學期收據記錄獲取完成');
    return result;
  }

  // 獲取指定學期收據記錄
  async getSemesterReceipts(
    studentId: string,
    academicYear: string,
    semester: string
  ): Promise<ReceiptResponse> {
    console.log(`🧾 開始獲取 ${academicYear}-${semester} 學期收據記錄...`);

    if (!studentId) {
      throw new Error('缺少學生ID，請重新登入');
    }

    const params = new URLSearchParams();
    params.append('academic_year', academicYear);
    params.append('semester', semester);

    const url = `/api/receipts/semester/${studentId}?${params.toString()}`;
    const result = await this.get<ReceiptResponse>(url);
    console.log('✅ 指定學期收據記錄獲取完成');
    return result;
  }

  // 獲取收據摘要
  async getReceiptSummary(studentId: string): Promise<ReceiptSummaryResponse> {
    console.log('🧾 開始獲取收據摘要...');

    if (!studentId) {
      throw new Error('缺少學生ID，請重新登入');
    }

    const result = await this.get<ReceiptSummaryResponse>(`/api/receipts/summary/${studentId}`);
    console.log('✅ 收據摘要獲取完成');
    return result;
  }

  // 獲取收據 PDF URL
  async getReceiptPdfUrl(receiptItem: ReceiptItem, studentId: string): Promise<{
    success: boolean;
    message: string;
    pdf_url?: string;
    proxy_url?: string;
    pdf_filename?: string;
    receipt_name?: string;
  }> {
    console.log('🔗 開始獲取收據 PDF URL...');

    if (!studentId) {
      throw new Error('缺少學生ID，請重新登入');
    }

    if (!receiptItem.go_selclick_params) {
      throw new Error('缺少 go_selclick_params 參數');
    }

    // 優先嘗試獲取代理 URL（支持 iframe）
    try {
      const proxyResult = await this.post<{
        success: boolean;
        message: string;
        proxy_url?: string;
        original_url?: string;
        pdf_filename?: string;
        receipt_name?: string;
      }>('/api/get_pdf_proxy_url', {
        receipt_item: receiptItem,
        student_id: studentId
      });

      if (proxyResult.success && proxyResult.proxy_url) {
        console.log('✅ 成功獲取收據 PDF 代理 URL');
        return {
          success: true,
          message: proxyResult.message,
          pdf_url: proxyResult.original_url,
          proxy_url: proxyResult.proxy_url,
          pdf_filename: proxyResult.pdf_filename,
          receipt_name: proxyResult.receipt_name
        };
      }
    } catch (error) {
      console.warn('⚠️ 收據 PDF 代理 URL 獲取失敗，嘗試直接 URL:', error);
    }

    // 備用：使用直接 PDF URL
    const result = await this.post<{
      success: boolean;
      message: string;
      pdf_url?: string;
      pdf_filename?: string;
      receipt_name?: string;
    }>('/api/receipts/get_url', {
      receipt_item: receiptItem,
      student_id: studentId
    });

    console.log('✅ 收據 PDF URL 獲取完成');
    return result;
  }

  // 查看收據 PDF（新視窗開啟）
  async viewReceiptPdf(receiptItem: ReceiptItem, studentId: string): Promise<{
    success: boolean;
    message: string;
    pdf_url?: string;
    pdf_filename?: string;
    title?: string;
  }> {
    console.log('👁️ 開始獲取收據查看 URL...');

    if (!studentId) {
      throw new Error('缺少學生ID，請重新登入');
    }

    if (!receiptItem.go_selclick_params) {
      throw new Error('缺少 go_selclick_params 參數');
    }

    const result = await this.post<{
      success: boolean;
      message: string;
      pdf_url?: string;
      pdf_filename?: string;
      title?: string;
    }>('/api/receipts/view', {
      receipt_item: receiptItem,
      student_id: studentId
    });

    console.log('✅ 收據查看 URL 獲取完成');
    return result;
  }

  // ============= 收據相關 API 方法結束 =============
}

export const apiService = new ApiService();