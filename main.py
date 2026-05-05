"""
main.py - Điểm khởi chạy chính của hệ thống quản lý bãi giữ xe.

Cách dùng:
    python main.py          → Chạy CLI (mặc định)
    python main.py cli      → Chạy CLI
    python main.py gui      → Chạy GUI (Tkinter)
    python main.py seed     → Tạo dữ liệu mẫu
"""

import sys


def main():
    """
    Hàm main xử lý tham số dòng lệnh.
    Mặc định chạy CLI nếu không có tham số.
    """
    # Lấy tham số mode (mặc định là "cli")
    mode = sys.argv[1].lower() if len(sys.argv) > 1 else "cli"

    if mode == "cli":
        from cli import run_cli
        run_cli()

    elif mode == "gui":
        from gui import run_gui
        run_gui()

    elif mode == "seed":
        from seed_data import seed
        seed()

    else:
        print(f"⚠ Mode không hợp lệ: '{mode}'")
        print("Sử dụng: python main.py [cli|gui|seed]")
        sys.exit(1)


if __name__ == "__main__":
    main()
