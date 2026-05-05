"""
services.py - Module chứa business logic của hệ thống.

Class ParkingService đóng vai trò trung gian giữa giao diện (CLI/GUI)
và tầng dữ liệu (database.py).
"""

from datetime import datetime
import csv
from models import Student, ParkingLot
import database as db


class ParkingService:
    """Class xử lý toàn bộ logic nghiệp vụ của hệ thống gửi xe."""

    def __init__(self, db_name: str = db.DB_NAME):
        self.db_name = db_name
        db.init_db(self.db_name)
        settings = db.get_settings(self.db_name)
        capacity = int(settings.get("capacity", 200))
        self.parking_lot = ParkingLot(capacity=capacity)
        self._sync_count()

    def _sync_count(self) -> None:
        """Đồng bộ số xe trong bãi từ database."""
        count = db.count_vehicles_in_lot(self.db_name)
        self.parking_lot.update_count(count)

    # ---- Quản lý sinh viên ----

    def add_student(self, student_id: str, name: str, class_name: str,
                    ticket_type: str, balance: int = 0) -> tuple[bool, str]:
        """Thêm sinh viên mới. Returns (success, message)."""
        try:
            student = Student(id=student_id, name=name, class_name=class_name, ticket_type=ticket_type, balance=balance)
        except ValueError as e:
            return False, str(e)

        success = db.insert_student(student.id, student.name, student.class_name,
                                    student.ticket_type, student.balance, self.db_name)
        if success:
            self.auto_save()
            return True, f"Đã thêm sinh viên: {student}"
        else:
            return False, f"Mã sinh viên '{student_id}' đã tồn tại!"

    def update_student(self, student_id: str, name: str, class_name: str, ticket_type: str) -> tuple[bool, str]:
        if not name.strip():
            return False, "Tên không được để trống."
        if ticket_type not in ("day", "month"):
            return False, "Loại vé không hợp lệ."
        success = db.update_student(student_id, name, class_name, ticket_type, self.db_name)
        if success:
            self.auto_save()
            return True, "Cập nhật thành công!"
        return False, "Lỗi cập nhật!"

    def delete_student(self, student_id: str) -> tuple[bool, str]:
        success = db.delete_student(student_id, self.db_name)
        if success:
            self.auto_save()
            return True, "Đã xóa sinh viên."
        return False, "Lỗi khi xóa."

    def find_student(self, student_id: str) -> dict | None:
        return db.find_student(student_id, self.db_name)

    def get_all_students(self) -> list[dict]:
        return db.get_all_students(self.db_name)

    # ---- Quẹt thẻ ----

    def check_in_vehicle(self, student_id: str) -> tuple[bool, str]:
        """Gửi xe vào bãi."""
        student = db.find_student(student_id, self.db_name)
        if not student:
            return False, f"Không tìm thấy sinh viên với mã '{student_id}'!"
            
        settings = self.get_settings()
        fee_day = int(settings.get("fee_day", 3000))
        balance = student.get("balance", 0)
        stype = student.get("type", "day")
        
        if stype == "day" and balance < fee_day:
            return False, f"Tài khoản không đủ để gửi xe! (Số dư: {balance:,}đ - Phí: {fee_day:,}đ). Vui lòng nạp thêm tiền."
        elif stype == "month" and balance < 0:
            return False, f"Tài khoản đang âm ({balance:,}đ). Vui lòng nạp tiền để giao dịch!"

        active_log = db.get_active_log(student_id, self.db_name)
        if active_log is not None:
            return False, f"Xe của sinh viên '{student_id}' đang ở trong bãi!"

        success, msg = self._check_in(student)
        if success:
            self.auto_save()
        return success, msg

    def check_out_vehicle(self, student_id: str) -> tuple[bool, str]:
        """Lấy xe ra khỏi bãi."""
        student = db.find_student(student_id, self.db_name)
        if not student:
            return False, f"Không tìm thấy sinh viên với mã '{student_id}'!"
        if student.get("balance", 0) < 0:
            return False, f"Tài khoản đang âm ({student['balance']:,}đ). Vui lòng nạp tiền để giao dịch!"

        active_log = db.get_active_log(student_id, self.db_name)
        if active_log is None:
            return False, f"Xe của sinh viên '{student_id}' không có trong bãi!"

        success, msg = self._check_out(student, active_log)
        if success:
            self.auto_save()
        return success, msg

    def report_lost_ticket(self, student_id: str) -> tuple[bool, str]:
        """Báo mất vé cho xe đang trong bãi."""
        student = db.find_student(student_id, self.db_name)
        if not student:
            return False, f"Không tìm thấy sinh viên với mã '{student_id}'!"
        
        active_log = db.get_active_log(student_id, self.db_name)
        if not active_log:
            return False, f"Xe của sinh viên '{student_id}' không có trong bãi!"

        fee = 50000
        checkout_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        db.update_student_balance([student["id"]], -fee, self.db_name)
        db.update_parking_log_checkout(active_log["id"], checkout_str, fee, self.db_name)
        self._sync_count()
        student = db.find_student(student["id"], self.db_name)
        self.auto_save()

        return True, (
            f"BÁO MẤT VÉ - {student['name']} ({student['id']})\n"
            f"  Phạt mất vé: {fee:,}đ\n"
            f"  Số dư hiện tại: {student['balance']:,}đ\n"
            f"  {self.parking_lot}"
        )

    def _check_in(self, student: dict) -> tuple[bool, str]:
        """Cho xe vào bãi."""
        self._sync_count()
        if self.parking_lot.is_full():
            return False, (
                f"Bãi xe đã đầy! "
                f"({self.parking_lot.current_count}/{self.parking_lot.capacity})"
            )

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.insert_parking_log(student["id"], now, self.db_name)
        self._sync_count()

        vtype = "Vé tháng" if student["type"] == "month" else "Vé ngày"
        return True, (
            f"VÀO BÃI - {student['name']} ({student['id']})\n"
            f"  Thời gian: {now}\n"
            f"  Loại vé: {vtype}\n"
            f"  {self.parking_lot}"
        )

    def _check_out(self, student: dict, active_log: dict) -> tuple[bool, str]:
        """Cho xe ra khỏi bãi + tính phí."""
        now = datetime.now()
        checkout_str = now.strftime("%Y-%m-%d %H:%M:%S")

        checkin_time = datetime.strptime(
            active_log["checkin_time"], "%Y-%m-%d %H:%M:%S"
        )
        duration = now - checkin_time
        hours = duration.total_seconds() / 3600

        fee = self._calculate_fee(student["type"], hours)

        if fee > 0:
            db.update_student_balance([student["id"]], -fee, self.db_name)

        db.update_parking_log_checkout(
            active_log["id"], checkout_str, fee, self.db_name
        )
        self._sync_count()
        student = db.find_student(student["id"], self.db_name)

        vtype = "Vé tháng" if student["type"] == "month" else "Vé ngày"
        return True, (
            f"RA KHỎI BÃI - {student['name']} ({student['id']})\n"
            f"  Vào lúc : {active_log['checkin_time']}\n"
            f"  Ra lúc  : {checkout_str}\n"
            f"  Thời gian gửi: {hours:.1f} giờ\n"
            f"  Loại vé: {vtype}\n"
            f"  Phí: {fee:,}đ\n"
            f"  Số dư còn lại: {student['balance']:,}đ\n"
            f"  {self.parking_lot}"
        )

    def _calculate_fee(self, ticket_type: str, hours: float) -> int:
        """
        Tính phí:
        - Vé tháng → 0đ
        - Vé ngày: theo fee_day trong settings
        """
        if ticket_type == "month":
            return 0
        settings = db.get_settings(self.db_name)
        fee_day = int(settings.get("fee_day", 3000))
        return fee_day

    # ---- Thông tin bãi xe ----

    def get_parking_status(self) -> dict:
        self._sync_count()
        return {
            "current_count": self.parking_lot.current_count,
            "capacity": self.parking_lot.capacity,
            "available": self.parking_lot.available_slots()
        }

    def get_vehicles_in_lot(self) -> list[dict]:
        return db.get_vehicles_in_lot(self.db_name)

    def get_all_logs(self) -> list[dict]:
        return db.get_all_logs(self.db_name)

    def auto_save(self) -> None:
        """Tự động xuất dữ liệu ra file csv theo yêu cầu."""
        try:
            students = self.get_all_students()
            with open("students.csv", "w", newline='', encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["id", "name", "class_name", "type", "balance"])
                writer.writeheader()
                writer.writerows(students)
            
            logs = self.get_all_logs()
            with open("parking_logs.csv", "w", newline='', encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["log_id", "student_id", "name", "type", "checkin_time", "checkout_time"])
                writer.writeheader()
                writer.writerows(logs)
        except Exception:
            pass

    def get_settings(self):
        return db.get_settings(self.db_name)
        
    def update_settings(self, capacity: int, fee_day: int, fee_month: int):
        db.update_setting("capacity", str(capacity), self.db_name)
        db.update_setting("fee_day", str(fee_day), self.db_name)
        db.update_setting("fee_month", str(fee_month), self.db_name)
        self.parking_lot.capacity = capacity

    def recharge_students(self, student_ids: list[str], amount: int) -> tuple[bool, str]:
        success = db.update_student_balance(student_ids, amount, self.db_name)
        if success:
            self.auto_save()
            return True, f"Nạp {amount:,}đ thành công cho {len(student_ids)} sinh viên."
        return False, "Nạp tiền thất bại."

    def change_ticket_type(self, student_ids: list[str], target_type: str) -> tuple[bool, str]:
        settings = self.get_settings()
        fee_month = int(settings.get("fee_month", 50000))
        
        already_target = []
        insufficient_balance = []
        success_list = []
        
        for sid in student_ids:
            student = db.find_student(sid, self.db_name)
            if not student: continue
            if student["type"] == target_type:
                already_target.append(student["name"])
                continue
            
            if target_type == "month":
                if student.get("balance", 0) < fee_month:
                    insufficient_balance.append(student["name"])
                else:
                    db.update_student_balance([sid], -fee_month, self.db_name)
                    db.update_student(sid, student["name"], student.get("class_name", ""), "month", self.db_name)
                    success_list.append(student["name"])
            elif target_type == "day":
                db.update_student(sid, student["name"], student.get("class_name", ""), "day", self.db_name)
                success_list.append(student["name"])

        if success_list:
            self.auto_save()
        
        msg = ""
        tt_name = "vé tháng" if target_type == "month" else "vé ngày"
        if success_list:
            msg += f"Đã chuyển thành công sang {tt_name}: {', '.join(success_list)}\n"
        if already_target:
            msg += f"Đã có {tt_name} từ trước: {', '.join(already_target)}\n"
        if insufficient_balance:
            msg += f"Không đủ số dư để đk vé tháng: {', '.join(insufficient_balance)}\n"
            
        return bool(success_list), msg.strip()

    # ---- Thống kê ----

    def get_today_stats(self) -> dict:
        self._sync_count()
        stats = db.get_today_stats(self.db_name)
        stats["current_in_lot"] = self.parking_lot.current_count
        stats["available_slots"] = self.parking_lot.available_slots()
        return stats
