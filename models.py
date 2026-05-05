"""
models.py - Định nghĩa các class OOP cho hệ thống.

Gồm:
- Student: đại diện cho sinh viên
- ParkingLot: đại diện cho bãi xe (theo dõi sức chứa)
"""

from dataclasses import dataclass


@dataclass
class Student:
    """
    Class đại diện cho một sinh viên.

    Attributes:
        id: Mã sinh viên (VD: "SV001")
        name: Tên sinh viên
        class_name: Tên lớp (VD: "K12-A1")
        ticket_type: Loại vé - "day" (vé ngày) hoặc "month" (vé tháng)
        balance: Số dư trong tài khoản
    """
    id: str
    name: str
    class_name: str
    ticket_type: str  # "day" hoặc "month"
    balance: int = 0

    def __post_init__(self):
        """Validate dữ liệu sau khi khởi tạo."""
        if self.ticket_type not in ("day", "month"):
            raise ValueError(
                f"Loại vé không hợp lệ: '{self.ticket_type}'. "
                f"Chỉ chấp nhận 'day' hoặc 'month'."
            )
        if not self.id or not self.id.strip():
            raise ValueError("Mã sinh viên không được để trống.")
        if not self.name or not self.name.strip():
            raise ValueError("Tên sinh viên không được để trống.")

    def __str__(self) -> str:
        vtype = "Vé tháng" if self.ticket_type == "month" else "Vé ngày"
        return f"[{self.id}] {self.name} ({self.class_name}) - {vtype} - Số dư: {self.balance:,}đ"


class ParkingLot:
    """
    Class đại diện cho bãi giữ xe.
    Quản lý sức chứa tối đa và số xe hiện tại.

    Attributes:
        capacity: Sức chứa tối đa (mặc định 200)
        current_count: Số xe hiện đang trong bãi
    """

    def __init__(self, capacity: int = 200):
        """
        Khởi tạo bãi xe với sức chứa tối đa.

        Args:
            capacity: Số xe tối đa có thể chứa (mặc định 200)
        """
        self.capacity = capacity
        self.current_count = 0

    def update_count(self, count: int) -> None:
        """Cập nhật số xe hiện tại từ database."""
        self.current_count = count

    def is_full(self) -> bool:
        """Kiểm tra bãi xe đã đầy chưa."""
        return self.current_count >= self.capacity

    def available_slots(self) -> int:
        """Trả về số chỗ còn trống."""
        return max(0, self.capacity - self.current_count)

    def __str__(self) -> str:
        return (
            f"🅿️ Bãi xe: {self.current_count}/{self.capacity} "
            f"(Còn trống: {self.available_slots()})"
        )
