from datetime import datetime
import hashlib

def generate_cache_key(student_id: str, data_type: str) -> str:
    """產生快取key"""
    return f"{data_type}:{student_id}"

def hash_password(password: str) -> str:
    """密碼雜湊"""
    return hashlib.sha256(password.encode()).hexdigest()

def format_datetime(dt: datetime) -> str:
    """格式化日期時間"""
    return dt.strftime("%Y-%m-%d %H:%M:%S")

def validate_student_id(student_id: str) -> bool:
    """驗證學號格式"""
    # 這裡可以根據學校的學號格式進行驗證
    return len(student_id) >= 8 and student_id.isalnum()
