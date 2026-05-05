"""
database.py - Module quản lý kết nối và thao tác với SQLite database.

Chức năng:
- Tạo kết nối database
- Khởi tạo bảng students và parking_logs
- Cung cấp các hàm CRUD cho cả 2 bảng
"""

import sqlite3
from datetime import datetime
from contextlib import closing

# Tên file database mặc định
DB_NAME = "parking.db"


def get_connection(db_name: str = DB_NAME) -> sqlite3.Connection:
    """
    Tạo và trả về kết nối đến SQLite database.
    Bật WAL mode để hỗ trợ đọc/ghi đồng thời tốt hơn.
    """
    # Thêm timeout để tránh lỗi database is locked khi truy cập đồng thời
    conn = sqlite3.connect(db_name, timeout=10)
    conn.row_factory = sqlite3.Row  # Cho phép truy cập cột theo tên
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_name: str = DB_NAME) -> None:
    """
    Khởi tạo database: tạo 2 bảng students và parking_logs nếu chưa tồn tại.

    Bảng students:
    - id: mã sinh viên (PRIMARY KEY, TEXT)
    - name: tên sinh viên (TEXT, NOT NULL)
    - type: loại vé - "day" hoặc "month" (TEXT, NOT NULL)

    Bảng parking_logs:
    - id: ID tự tăng (INTEGER PRIMARY KEY)
    - student_id: mã sinh viên (FOREIGN KEY → students.id)
    - checkin_time: thời gian vào (TEXT, ISO format)
    - checkout_time: thời gian ra (TEXT, có thể NULL nếu chưa ra)
    - fee: phí gửi xe (INTEGER, mặc định 0)
    """
    with closing(get_connection(db_name)) as conn:
        with conn:
            cursor = conn.cursor()
        
            # Tạo bảng sinh viên
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    class_name TEXT DEFAULT '',
                    type TEXT NOT NULL CHECK(type IN ('day', 'month')),
                    balance INTEGER DEFAULT 0,
                    is_deleted INTEGER DEFAULT 0
                )
            """)
            
            # Cập nhật schema nếu database cũ
            cursor.execute("PRAGMA table_info(students)")
            columns = [col["name"] for col in cursor.fetchall()]
            if "class_name" not in columns:
                cursor.execute("ALTER TABLE students ADD COLUMN class_name TEXT DEFAULT ''")
            if "balance" not in columns:
                cursor.execute("ALTER TABLE students ADD COLUMN balance INTEGER DEFAULT 0")
            if "is_deleted" not in columns:
                cursor.execute("ALTER TABLE students ADD COLUMN is_deleted INTEGER DEFAULT 0")
        
            # Tạo bảng settings
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('capacity', '200')")
            cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('fee_day', '3000')")
            cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('fee_month', '50000')")
        
            # Tạo bảng log gửi xe
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS parking_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    checkin_time TEXT NOT NULL,
                    checkout_time TEXT,
                    fee INTEGER DEFAULT 0,
                    FOREIGN KEY (student_id) REFERENCES students(id)
                )
            """)


# ============================================================
#  CRUD cho bảng students
# ============================================================

def insert_student(student_id: str, name: str, class_name: str, ticket_type: str,
                   balance: int = 0, db_name: str = DB_NAME) -> bool:
    """
    Thêm sinh viên mới vào database.
    Trả về True nếu thành công, False nếu ID đã tồn tại.
    """
    try:
        with closing(get_connection(db_name)) as conn:
            with conn:
                conn.execute(
                    "INSERT INTO students (id, name, class_name, type, balance, is_deleted) VALUES (?, ?, ?, ?, ?, 0)",
                    (student_id, name, class_name, ticket_type, balance)
                )
            return True
    except sqlite3.IntegrityError:
        # ID đã tồn tại hoặc type không hợp lệ
        return False


def update_student(student_id: str, name: str, class_name: str, ticket_type: str,
                   db_name: str = DB_NAME) -> bool:
    """Cập nhật thông tin sinh viên."""
    try:
        with closing(get_connection(db_name)) as conn:
            with conn:
                conn.execute(
                    "UPDATE students SET name = ?, class_name = ?, type = ? WHERE id = ?",
                    (name, class_name, ticket_type, student_id)
                )
            return True
    except sqlite3.Error:
        return False


def update_student_balance(student_ids: list[str], amount: int, db_name: str = DB_NAME) -> bool:
    try:
        with closing(get_connection(db_name)) as conn:
            with conn:
                for sid in student_ids:
                    conn.execute("UPDATE students SET balance = balance + ? WHERE id = ?", (amount, sid))
            return True
    except sqlite3.Error:
        return False

def delete_student(student_id: str, db_name: str = DB_NAME) -> bool:
    """Xóa sinh viên khỏi database (soft delete)."""
    try:
        with closing(get_connection(db_name)) as conn:
            with conn:
                conn.execute("UPDATE students SET is_deleted = 1 WHERE id = ?", (student_id,))
            return True
    except sqlite3.Error:
        return False


def find_student(student_id: str, db_name: str = DB_NAME) -> dict | None:
    """
    Tìm sinh viên theo mã ID. Trả về cả sinh viên đã xóa (để tính phí khi lấy xe ra).
    """
    with closing(get_connection(db_name)) as conn:
        row = conn.execute(
            "SELECT id, name, class_name, type, balance, is_deleted FROM students WHERE id = ?",
            (student_id,)
        ).fetchone()

    if row:
        return {"id": row["id"], "name": row["name"], "class_name": row["class_name"], 
                "type": row["type"], "balance": row["balance"], "is_deleted": row["is_deleted"]}
    return None


def get_all_students(db_name: str = DB_NAME) -> list[dict]:
    """Lấy danh sách tất cả sinh viên chưa bị xóa."""
    with closing(get_connection(db_name)) as conn:
        rows = conn.execute("SELECT id, name, class_name, type, balance FROM students WHERE is_deleted = 0 ORDER BY id").fetchall()
    return [{"id": r["id"], "name": r["name"], "class_name": r["class_name"], "type": r["type"], "balance": r["balance"]} for r in rows]


# ============================================================
#  CRUD cho bảng parking_logs
# ============================================================

def insert_parking_log(student_id: str, checkin_time: str,
                       db_name: str = DB_NAME) -> int:
    """
    Tạo bản ghi check-in mới. Trả về ID của bản ghi.
    checkin_time: chuỗi ISO format (VD: "2026-05-04 14:30:00")
    """
    with closing(get_connection(db_name)) as conn:
        with conn:
            cursor = conn.execute(
                "INSERT INTO parking_logs (student_id, checkin_time) VALUES (?, ?)",
                (student_id, checkin_time)
            )
            log_id = cursor.lastrowid
        return log_id


def update_parking_log_checkout(log_id: int, checkout_time: str, fee: int,
                                db_name: str = DB_NAME) -> None:
    """
    Cập nhật thời gian ra và phí cho bản ghi gửi xe.
    """
    with closing(get_connection(db_name)) as conn:
        with conn:
            conn.execute(
                "UPDATE parking_logs SET checkout_time = ?, fee = ? WHERE id = ?",
                (checkout_time, fee, log_id)
            )


def get_active_log(student_id: str, db_name: str = DB_NAME) -> dict | None:
    """
    Tìm bản ghi gửi xe đang hoạt động (chưa checkout) của sinh viên.
    Trả về dict hoặc None.
    """
    with closing(get_connection(db_name)) as conn:
        row = conn.execute(
            """SELECT id, student_id, checkin_time, checkout_time, fee
               FROM parking_logs
               WHERE student_id = ? AND checkout_time IS NULL
               ORDER BY checkin_time DESC LIMIT 1""",
            (student_id,)
        ).fetchone()

    if row:
        return {
            "id": row["id"],
            "student_id": row["student_id"],
            "checkin_time": row["checkin_time"],
            "checkout_time": row["checkout_time"],
            "fee": row["fee"]
        }
    return None


def count_vehicles_in_lot(db_name: str = DB_NAME) -> int:
    """Đếm số xe hiện đang trong bãi (chưa checkout)."""
    with closing(get_connection(db_name)) as conn:
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM parking_logs WHERE checkout_time IS NULL"
        ).fetchone()
    return row["cnt"]


def get_vehicles_in_lot(db_name: str = DB_NAME) -> list[dict]:
    """
    Lấy danh sách xe đang trong bãi kèm thông tin sinh viên.
    Kết hợp JOIN giữa parking_logs và students.
    """
    with closing(get_connection(db_name)) as conn:
        rows = conn.execute(
            """SELECT pl.id, pl.student_id, s.name, s.type, pl.checkin_time
               FROM parking_logs pl
               JOIN students s ON pl.student_id = s.id
               WHERE pl.checkout_time IS NULL
               ORDER BY pl.checkin_time"""
        ).fetchall()

    return [{
        "log_id": r["id"],
        "student_id": r["student_id"],
        "name": r["name"],
        "type": r["type"],
        "checkin_time": r["checkin_time"]
    } for r in rows]


def get_today_stats(db_name: str = DB_NAME) -> dict:
    """
    Thống kê trong ngày hôm nay:
    - total_vehicles: tổng số xe đã vào trong ngày
    - total_revenue: tổng doanh thu (phí thu được)
    """
    today = datetime.now().strftime("%Y-%m-%d")

    with closing(get_connection(db_name)) as conn:
        # Tổng xe vào trong ngày
        row_count = conn.execute(
            "SELECT COUNT(*) as cnt FROM parking_logs WHERE checkin_time LIKE ?",
            (f"{today}%",)
        ).fetchone()
    
        # Tổng doanh thu trong ngày (chỉ tính xe đã checkout)
        row_revenue = conn.execute(
            """SELECT COALESCE(SUM(fee), 0) as total
               FROM parking_logs
               WHERE checkout_time IS NOT NULL AND checkin_time LIKE ?""",
            (f"{today}%",)
        ).fetchone()

    return {
        "total_vehicles": row_count["cnt"],
        "total_revenue": row_revenue["total"]
    }


def get_all_logs(db_name: str = DB_NAME) -> list[dict]:
    """Lấy toàn bộ nhật ký gửi xe (vào/ra)."""
    with closing(get_connection(db_name)) as conn:
        rows = conn.execute(
            """SELECT pl.id, pl.student_id, s.name, s.type, s.is_deleted, pl.checkin_time, pl.checkout_time
               FROM parking_logs pl
               LEFT JOIN students s ON pl.student_id = s.id
               ORDER BY pl.checkin_time DESC"""
        ).fetchall()
    return [{
        "log_id": r["id"],
        "student_id": r["student_id"],
        "name": ("(đã xóa) " + r["name"]) if (r["name"] and r["is_deleted"] == 1) else (r["name"] or "Không rõ"),
        "type": r["type"] or "Không rõ",
        "checkin_time": r["checkin_time"],
        "checkout_time": r["checkout_time"]
    } for r in rows]

# ============================================================
#  Cài đặt (Settings)
# ============================================================

def get_settings(db_name: str = DB_NAME) -> dict:
    with closing(get_connection(db_name)) as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {r["key"]: r["value"] for r in rows}

def update_setting(key: str, value: str, db_name: str = DB_NAME) -> None:
    with closing(get_connection(db_name)) as conn:
        with conn:
            conn.execute("UPDATE settings SET value = ? WHERE key = ?", (value, key))
