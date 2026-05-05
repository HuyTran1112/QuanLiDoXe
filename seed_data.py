"""
seed_data.py - Tạo dữ liệu mẫu cho hệ thống.

Chạy file này để thêm sinh viên mẫu và một vài bản ghi gửi xe
để dễ dàng test hệ thống.
"""

from datetime import datetime, timedelta
from services import ParkingService
import database as db


def seed():
    """Tạo dữ liệu mẫu."""
    print("🌱 Đang tạo dữ liệu mẫu...")

    service = ParkingService()

    # --- Thêm sinh viên mẫu ---
    students = [
        ("SV001", "Nguyễn Văn An", "month"),
        ("SV002", "Trần Thị Bình", "day"),
        ("SV003", "Lê Hoàng Cường", "day"),
        ("SV004", "Phạm Minh Đức", "month"),
        ("SV005", "Hoàng Thị Em", "day"),
        ("SV006", "Võ Thanh Phong", "month"),
        ("SV007", "Đặng Thùy Linh", "day"),
        ("SV008", "Bùi Quang Huy", "day"),
        ("SV009", "Ngô Thị Mai", "month"),
        ("SV010", "Trịnh Văn Khoa", "day"),
    ]

    for sid, name, ttype in students:
        success, msg = service.add_student(sid, name, ttype)
        status = "✅" if success else "⚠️"
        print(f"  {status} {msg}")

    # --- Tạo một vài bản ghi xe đang trong bãi ---
    # Giả lập: SV001, SV002, SV003 đã gửi xe trước đó
    now = datetime.now()

    sample_logs = [
        ("SV001", now - timedelta(hours=1)),    # Gửi 1 giờ trước
        ("SV002", now - timedelta(hours=3)),    # Gửi 3 giờ trước
        ("SV003", now - timedelta(minutes=30)), # Gửi 30 phút trước
    ]

    for sid, checkin in sample_logs:
        checkin_str = checkin.strftime("%Y-%m-%d %H:%M:%S")
        db.insert_parking_log(sid, checkin_str)

    print(f"\n  📊 Đã tạo {len(students)} sinh viên mẫu")
    print(f"  🚗 Đã tạo {len(sample_logs)} bản ghi xe trong bãi")
    print("  ✅ Hoàn tất!\n")


if __name__ == "__main__":
    seed()
