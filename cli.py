"""
cli.py - Giao diện dòng lệnh (CLI) cho hệ thống quản lý bãi xe.

Menu chính:
1. Thêm sinh viên
2. Quẹt thẻ (vào/ra)
3. Xem danh sách xe trong bãi
4. Thống kê
5. Xem danh sách sinh viên
0. Thoát
"""

from services import ParkingService


def print_header():
    """In banner chương trình."""
    print("\n" + "=" * 55)
    print("  🅿️  HỆ THỐNG QUẢN LÝ BÃI GIỮ XE SINH VIÊN  🅿️")
    print("=" * 55)


def print_menu():
    """In menu chính."""
    print("\n--- MENU ---")
    print("  1. Thêm sinh viên")
    print("  2. Quẹt thẻ (vào/ra)")
    print("  3. Xem danh sách xe trong bãi")
    print("  4. Thống kê hôm nay")
    print("  5. Xem danh sách sinh viên")
    print("  0. Thoát")
    print("-" * 30)


def handle_add_student(service: ParkingService):
    """Xử lý thêm sinh viên mới."""
    print("\n--- THÊM SINH VIÊN ---")
    sid = input("  Mã sinh viên: ").strip()
    name = input("  Tên sinh viên: ").strip()

    while True:
        ttype = input("  Loại vé (day/month): ").strip().lower()
        if ttype in ("day", "month"):
            break
        print("  ⚠ Vui lòng nhập 'day' hoặc 'month'!")

    success, msg = service.add_student(sid, name, ttype)
    prefix = "✅" if success else "❌"
    print(f"\n  {prefix} {msg}")


def handle_scan_card(service: ParkingService):
    """Xử lý quẹt thẻ sinh viên."""
    print("\n--- QUẸT THẺ ---")
    sid = input("  Nhập mã sinh viên: ").strip()

    if not sid:
        print("  ⚠ Mã sinh viên không được để trống!")
        return

    success, msg = service.scan_card(sid)
    prefix = "✅" if success else "❌"
    print(f"\n  {prefix} {msg}")


def handle_view_lot(service: ParkingService):
    """Hiển thị danh sách xe đang trong bãi."""
    print("\n--- XE ĐANG TRONG BÃI ---")

    status = service.get_parking_status()
    print(f"  Tổng: {status['current_count']}/{status['capacity']} "
          f"| Còn trống: {status['available']}")
    print("-" * 60)

    vehicles = service.get_vehicles_in_lot()
    if not vehicles:
        print("  (Bãi xe trống)")
        return

    print(f"  {'STT':<5} {'Mã SV':<10} {'Tên':<20} {'Loại vé':<10} {'Giờ vào'}")
    print("  " + "-" * 58)
    for i, v in enumerate(vehicles, 1):
        vtype = "Tháng" if v["type"] == "month" else "Ngày"
        print(f"  {i:<5} {v['student_id']:<10} {v['name']:<20} "
              f"{vtype:<10} {v['checkin_time']}")


def handle_stats(service: ParkingService):
    """Hiển thị thống kê trong ngày."""
    print("\n--- THỐNG KÊ HÔM NAY ---")
    stats = service.get_today_stats()

    print(f"  📊 Tổng xe vào hôm nay  : {stats['total_vehicles']}")
    print(f"  💰 Tổng doanh thu       : {stats['total_revenue']:,}đ")
    print(f"  🚗 Xe đang trong bãi    : {stats['current_in_lot']}")
    print(f"  📍 Chỗ còn trống        : {stats['available_slots']}")


def handle_list_students(service: ParkingService):
    """Hiển thị danh sách tất cả sinh viên."""
    print("\n--- DANH SÁCH SINH VIÊN ---")
    students = service.get_all_students()

    if not students:
        print("  (Chưa có sinh viên nào)")
        return

    print(f"  {'STT':<5} {'Mã SV':<10} {'Tên':<25} {'Loại vé'}")
    print("  " + "-" * 45)
    for i, s in enumerate(students, 1):
        vtype = "Vé tháng" if s["type"] == "month" else "Vé ngày"
        print(f"  {i:<5} {s['id']:<10} {s['name']:<25} {vtype}")


def run_cli():
    """Hàm chính chạy giao diện CLI."""
    service = ParkingService()
    print_header()

    while True:
        print_menu()
        choice = input("  Chọn chức năng: ").strip()

        if choice == "1":
            handle_add_student(service)
        elif choice == "2":
            handle_scan_card(service)
        elif choice == "3":
            handle_view_lot(service)
        elif choice == "4":
            handle_stats(service)
        elif choice == "5":
            handle_list_students(service)
        elif choice == "0":
            print("\n  👋 Tạm biệt! Hẹn gặp lại.\n")
            break
        else:
            print("\n  ⚠ Lựa chọn không hợp lệ! Vui lòng chọn 0-5.")


if __name__ == "__main__":
    run_cli()
