import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import csv
import sqlite3
import shutil
import os
from services import ParkingService


class ParkingGUI:
    """Class chính tạo giao diện Tkinter."""

    def __init__(self):
        self.service = ParkingService()

        # Cửa sổ chính
        self.root = tk.Tk()
        self.root.title("Hệ thống quản lý bãi giữ xe sinh viên")
        self.root.geometry("850x650")
        self.root.resizable(True, True)

        self._build_menu()
        self._build_ui()
        self._refresh_all()

    # ---- Xây dựng giao diện ----

    def _build_menu(self):
        """Tạo thanh menu."""
        menubar = tk.Menu(self.root)

        # Menu File
        file_menu = tk.Menu(menubar, tearoff=0)
        
        import_menu = tk.Menu(file_menu, tearoff=0)
        import_menu.add_command(label="Từ file .csv", command=lambda: self._import_data("csv"))
        import_menu.add_command(label="Từ cơ sở dữ liệu (.db)", command=lambda: self._import_data("db"))
        file_menu.add_cascade(label="Nhập (Import)", menu=import_menu)
        
        export_menu = tk.Menu(file_menu, tearoff=0)
        export_menu.add_command(label="Danh sách sinh viên (CSV)", command=lambda: self._export_data("students_csv"))
        export_menu.add_command(label="Nhật ký hoạt động (CSV)", command=lambda: self._export_data("logs_csv"))
        export_menu.add_command(label="Toàn bộ cơ sở dữ liệu (DB)", command=lambda: self._export_data("db"))
        file_menu.add_cascade(label="Xuất (Export)", menu=export_menu)
        
        menubar.add_cascade(label="File", menu=file_menu)

        # Menu Quản lý
        manage_menu = tk.Menu(menubar, tearoff=0)
        manage_menu.add_command(label="Thêm sinh viên", command=self._open_add_student)
        manage_menu.add_command(label="Danh sách sinh viên", command=self._open_student_list)
        manage_menu.add_separator()
        manage_menu.add_command(label="Thoát", command=self.root.quit)
        menubar.add_cascade(label="Quản lý", menu=manage_menu)

        # Menu Thống kê
        stats_menu = tk.Menu(menubar, tearoff=0)
        stats_menu.add_command(label="Thống kê hôm nay", command=self._open_stats)
        menubar.add_cascade(label="Thống kê", menu=stats_menu)

        # Menu Chỉnh sửa
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Cài đặt hệ thống", command=self._open_settings)
        menubar.add_cascade(label="Chỉnh sửa", menu=edit_menu)

        self.root.config(menu=menubar)

    def _build_ui(self):
        """Xây dựng giao diện chính."""

        # === Frame trên: Quẹt thẻ ===
        frame_top = ttk.LabelFrame(self.root, text="Quẹt thẻ sinh viên", padding=10)
        frame_top.pack(fill=tk.X, padx=10, pady=(10, 5))

        ttk.Label(frame_top, text="Mã sinh viên:").pack(side=tk.LEFT)

        self.entry_id = ttk.Entry(frame_top, width=20, font=("Arial", 12))
        self.entry_id.pack(side=tk.LEFT, padx=(5, 10))
        # Enter key triggers check_in by default
        self.entry_id.bind("<Return>", lambda e: self._on_check_in())

        ttk.Button(frame_top, text="🟢 Gửi xe", command=self._on_check_in).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame_top, text="🔴 Lấy xe", command=self._on_check_out).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame_top, text="Làm mới", command=self._refresh_all).pack(side=tk.LEFT, padx=15)

        # === Frame giữa: Trạng thái ===
        frame_mid = ttk.LabelFrame(self.root, text="Trạng thái", padding=10)
        frame_mid.pack(fill=tk.X, padx=10, pady=5)

        # Label hiển thị số xe
        self.lbl_status = ttk.Label(frame_mid, text="", font=("Arial", 11))
        self.lbl_status.pack(anchor=tk.W)

        # Label hiển thị kết quả thao tác
        self.lbl_result = tk.Label(frame_mid, text="Sẵn sàng.", font=("Arial", 10), fg="gray", wraplength=700, justify=tk.LEFT)
        self.lbl_result.pack(anchor=tk.W, pady=(5, 0))

        # === Frame dưới: Danh sách xe & Nhật ký ===
        frame_bot = ttk.LabelFrame(self.root, text="Dữ liệu bãi xe", padding=10)
        frame_bot.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 10))

        self.notebook = ttk.Notebook(frame_bot)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Tab 1: Xe đang trong bãi
        self.tab_vehicles = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_vehicles, text="Xe đang trong bãi")

        top_f_v = ttk.Frame(self.tab_vehicles)
        top_f_v.pack(fill=tk.X, pady=5)
        
        def checkout_selected():
            to_checkout = [self.tree.set(item, "student_id") for item in self.tree.get_children() if self.tree.set(item, "check") == "☑"]
            if not to_checkout:
                messagebox.showwarning("Chú ý", "Chưa chọn xe nào để lấy ra!")
                return
            if messagebox.askyesno("Xác nhận", f"Lấy {len(to_checkout)} xe đã chọn?"):
                for sid in to_checkout:
                    success, msg = self.service.check_out_vehicle(sid)
                    if not success:
                        messagebox.showerror("Lỗi", msg)
                self._refresh_all(keep_msg=True)

        def report_lost_selected():
            to_report = [self.tree.set(item, "student_id") for item in self.tree.get_children() if self.tree.set(item, "check") == "☑"]
            if not to_report:
                messagebox.showwarning("Chú ý", "Chưa chọn xe nào để báo mất vé!")
                return
            if messagebox.askyesno("Cảnh báo", f"Báo mất vé cho {len(to_report)} xe?\n\nPhạt 50,000đ/xe và xe sẽ được lấy ra khỏi bãi."):
                for sid in to_report:
                    success, msg = self.service.report_lost_ticket(sid)
                    if success:
                        messagebox.showinfo("Báo mất vé", msg)
                    else:
                        messagebox.showerror("Lỗi", msg)
                self._refresh_all(keep_msg=True)

        ttk.Button(top_f_v, text="Lấy xe đã chọn", command=checkout_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_f_v, text="Báo mất vé đã chọn", command=report_lost_selected).pack(side=tk.LEFT, padx=5)

        columns = ("check", "stt", "student_id", "name", "type", "checkin_time")
        self.tree = ttk.Treeview(self.tab_vehicles, columns=columns, show="headings", height=10)
        self.tree.heading("check", text="☑")
        self.tree.heading("stt", text="STT")
        self.tree.heading("student_id", text="Mã SV")
        self.tree.heading("name", text="Tên")
        self.tree.heading("type", text="Loại vé")
        self.tree.heading("checkin_time", text="Giờ vào")

        self.tree.column("check", width=30, stretch=tk.NO, anchor=tk.CENTER)
        self.tree.column("stt", width=50, anchor=tk.CENTER)
        self.tree.column("student_id", width=100, anchor=tk.CENTER)
        self.tree.column("name", width=200)
        self.tree.column("type", width=80, anchor=tk.CENTER)
        self.tree.column("checkin_time", width=180, anchor=tk.CENTER)

        v_scroll = ttk.Scrollbar(self.tab_vehicles, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=v_scroll.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def on_v_click(event):
            region = self.tree.identify_region(event.x, event.y)
            if region == "cell":
                column = self.tree.identify_column(event.x)
                item = self.tree.identify_row(event.y)
                if column == "#1": # check
                    current = self.tree.set(item, "check")
                    new_val = "☑" if current == "☐" else "☐"
                    self.tree.set(item, "check", new_val)
                else:
                    sid = self.tree.set(item, "student_id")
                    self.entry_id.delete(0, tk.END)
                    self.entry_id.insert(0, sid)

        self.tree.bind('<ButtonRelease-1>', on_v_click)

        # Tab 2: Danh sách sinh viên
        self.tab_main_students = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_main_students, text="Danh sách sinh viên")
        
        main_student_cols = ("stt", "id", "class_name", "name", "type", "balance")
        self.main_student_tree = ttk.Treeview(self.tab_main_students, columns=main_student_cols, show="headings", height=10)
        self.main_student_tree.heading("stt", text="STT")
        self.main_student_tree.heading("id", text="Mã SV")
        self.main_student_tree.heading("class_name", text="Lớp")
        self.main_student_tree.heading("name", text="Tên")
        self.main_student_tree.heading("type", text="Loại vé")
        self.main_student_tree.heading("balance", text="Số dư")
        
        self.main_student_tree.column("stt", width=40, anchor=tk.CENTER)
        self.main_student_tree.column("id", width=80, anchor=tk.W)
        self.main_student_tree.column("class_name", width=80, anchor=tk.W)
        self.main_student_tree.column("name", width=150, anchor=tk.W)
        self.main_student_tree.column("type", width=80, anchor=tk.CENTER)
        self.main_student_tree.column("balance", width=80, anchor=tk.W)

        s_scroll = ttk.Scrollbar(self.tab_main_students, orient=tk.VERTICAL, command=self.main_student_tree.yview)
        self.main_student_tree.configure(yscrollcommand=s_scroll.set)
        self.main_student_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        s_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def on_s_click(event):
            region = self.main_student_tree.identify_region(event.x, event.y)
            if region == "cell":
                item = self.main_student_tree.identify_row(event.y)
                if item:
                    sid = self.main_student_tree.set(item, "id")
                    self.entry_id.delete(0, tk.END)
                    self.entry_id.insert(0, sid)

        self.main_student_tree.bind('<ButtonRelease-1>', on_s_click)

        # Tab 3: Nhật ký hoạt động
        self.tab_logs = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_logs, text="Nhật ký hoạt động")

        log_cols = ("date", "student_id", "name", "type", "checkin", "checkout")
        self.log_tree = ttk.Treeview(self.tab_logs, columns=log_cols, show="headings", height=10)
        self.log_tree.heading("date", text="Ngày/Tháng/Năm")
        self.log_tree.heading("student_id", text="Mã SV")
        self.log_tree.heading("name", text="Tên")
        self.log_tree.heading("type", text="Loại vé")
        self.log_tree.heading("checkin", text="Giờ vào")
        self.log_tree.heading("checkout", text="Giờ ra")

        self.log_tree.column("date", width=100, anchor=tk.CENTER)
        self.log_tree.column("student_id", width=80, anchor=tk.CENTER)
        self.log_tree.column("name", width=150)
        self.log_tree.column("type", width=80, anchor=tk.CENTER)
        self.log_tree.column("checkin", width=120, anchor=tk.CENTER)
        self.log_tree.column("checkout", width=120, anchor=tk.CENTER)

        l_scroll = ttk.Scrollbar(self.tab_logs, orient=tk.VERTICAL, command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=l_scroll.set)
        self.log_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        l_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    # ---- Xử lý sự kiện ----

    def _on_check_in_again(self, sid):
        self.entry_id.delete(0, tk.END)
        self.entry_id.insert(0, sid)
        self._on_check_in()

    def _on_check_in(self):
        sid = self.entry_id.get().strip()
        if not sid:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập mã sinh viên!")
            return
        success, msg = self.service.check_in_vehicle(sid)
        if not success and "Không tìm thấy sinh viên với mã" in msg:
            if messagebox.askyesno("Thêm sinh viên", f"Mã sinh viên '{sid}' chưa có trong danh sách. Bạn có muốn thêm vào danh sách không?"):
                self._open_add_student(default_sid=sid, refresh_callback=lambda: self._on_check_in_again(sid))
                return
        if success:
            self.lbl_result.config(text=msg, fg="green")
        else:
            self.lbl_result.config(text=msg, fg="red")
        self._refresh_after_action()

    def _on_check_out(self):
        sid = self.entry_id.get().strip()
        if not sid:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập mã sinh viên!")
            return
        success, msg = self.service.check_out_vehicle(sid)
        if success:
            self.lbl_result.config(text=msg, fg="green")
        else:
            self.lbl_result.config(text=msg, fg="red")
        self._refresh_after_action()

    def _refresh_after_action(self):
        self.entry_id.delete(0, tk.END)
        self.entry_id.focus()
        self._refresh_all(keep_msg=True)

    def _refresh_all(self, keep_msg=False):
        """Làm mới toàn bộ giao diện."""
        self._refresh_status()
        self._refresh_tables()
        if not keep_msg:
            self.lbl_result.config(text="Đã làm mới.", fg="gray")
            self.entry_id.delete(0, tk.END)
            self.entry_id.focus()

    def _refresh_status(self):
        """Cập nhật label trạng thái bãi xe."""
        status = self.service.get_parking_status()
        self.lbl_status.config(
            text=(
                f"Xe trong bãi: {status['current_count']}/{status['capacity']}"
                f"  |  Còn trống: {status['available']}"
            )
        )

    def _refresh_tables(self):
        """Cập nhật bảng danh sách xe và nhật ký."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        for i, v in enumerate(self.service.get_vehicles_in_lot(), 1):
            vtype = "Tháng" if v["type"] == "month" else "Ngày"
            self.tree.insert("", tk.END, values=("☐", i, v["student_id"], v["name"], vtype, v["checkin_time"]))

        for item in self.main_student_tree.get_children():
            self.main_student_tree.delete(item)
        all_students = self.service.get_all_students()
        all_students.sort(key=lambda x: (x['name'].split()[-1] if x['name'].split() else "", x['name']))
        for i, s in enumerate(all_students, 1):
            vtype = "Tháng" if s["type"] == "month" else "Ngày"
            self.main_student_tree.insert("", tk.END, values=(i, s["id"], s.get("class_name", ""), s["name"], vtype, f"{s.get('balance', 0):,}đ"))

        for item in self.log_tree.get_children():
            self.log_tree.delete(item)
        for log in self.service.get_all_logs():
            vtype = "Tháng" if log["type"] == "month" else "Ngày"
            dt = ""
            time_in = ""
            time_out = ""
            if log["checkin_time"]:
                try:
                    date_part, time_part = log["checkin_time"].split(" ")
                    y, m, d = date_part.split("-")
                    dt = f"{d}/{m}/{y}"
                    time_in = time_part
                except:
                    dt = log["checkin_time"].split(" ")[0]
                    time_in = log["checkin_time"].split(" ")[-1] if " " in log["checkin_time"] else log["checkin_time"]
            if log["checkout_time"]:
                try:
                    time_out = log["checkout_time"].split(" ")[1]
                except:
                    time_out = log["checkout_time"].split(" ")[-1] if " " in log["checkout_time"] else log["checkout_time"]
            self.log_tree.insert("", tk.END, values=(
                dt, log["student_id"], log["name"], vtype, time_in, time_out
            ))

    # ---- Chức năng File ----

    def _import_data(self, file_type="csv"):
        import database as db
        ftypes = (("CSV Files", "*.csv"),) if file_type == "csv" else (("Database Files", "*.db"),)
        filepath = filedialog.askopenfilename(
            title=f"Chọn file danh sách sinh viên ({file_type})",
            filetypes=ftypes
        )
        if not filepath: return
        try:
            if file_type == "csv":
                target_path = "students.csv"
                
                # Backup cũ
                if os.path.exists(target_path):
                    if os.path.exists("students_OLD.csv"):
                        os.remove("students_OLD.csv")
                    os.rename(target_path, "students_OLD.csv")
                
                # Copy file mới vào
                shutil.copy2(filepath, target_path)

                with open(target_path, 'r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        sid = row.get('id', '')
                        name = row.get('name', '')
                        class_name = row.get('class_name', '')
                        ttype = row.get('type', 'day')
                        try:
                            balance = int(row.get('balance', 0))
                        except ValueError:
                            balance = 0

                        if not sid: continue
                        
                        existing = self.service.find_student(sid)
                        if existing:
                            self.service.update_student(sid, name, class_name, ttype)
                            balance_diff = balance - existing.get('balance', 0)
                            if balance_diff != 0:
                                db.update_student_balance([sid], balance_diff, self.service.db_name)
                        else:
                            db.insert_student(sid, name, class_name, ttype, balance, self.service.db_name)
                
                self.service.auto_save()
                
                logs_filepath = "parking_logs.csv"
                if os.path.exists(logs_filepath):
                    conn = sqlite3.connect(self.service.db_name)
                    cursor = conn.cursor()
                    with open(logs_filepath, 'r', encoding='utf-8-sig') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            log_id = row.get('log_id', '')
                            student_id = row.get('student_id', '')
                            checkin = row.get('checkin_time', '')
                            checkout = row.get('checkout_time', '')
                            fee = 0
                            if not checkout: checkout = None
                            
                            if log_id and student_id:
                                cursor.execute("SELECT id FROM parking_logs WHERE id=?", (log_id,))
                                if cursor.fetchone():
                                    cursor.execute("UPDATE parking_logs SET student_id=?, checkin_time=?, checkout_time=? WHERE id=?", (student_id, checkin, checkout, log_id))
                                else:
                                    cursor.execute("INSERT INTO parking_logs (id, student_id, checkin_time, checkout_time, fee) VALUES (?, ?, ?, ?, ?)", (log_id, student_id, checkin, checkout, fee))
                    conn.commit()
                    conn.close()
                    self.service.auto_save()
            else:
                conn = sqlite3.connect(filepath)
                cursor = conn.cursor()
                cursor.execute("PRAGMA table_info(students)")
                cols = [c[1] for c in cursor.fetchall()]
                cursor.execute("SELECT * FROM students")
                for row in cursor.fetchall():
                    s_id = row[0]
                    name = row[1]
                    class_name = row[cols.index('class_name')] if 'class_name' in cols else ''
                    s_type = row[cols.index('type')] if 'type' in cols else 'day'
                    balance = row[cols.index('balance')] if 'balance' in cols else 0
                    
                    existing = self.service.find_student(s_id)
                    if existing:
                        self.service.update_student(s_id, name, class_name, s_type)
                        balance_diff = balance - existing.get('balance', 0)
                        if balance_diff != 0:
                            db.update_student_balance([s_id], balance_diff, self.service.db_name)
                    else:
                        db.insert_student(s_id, name, class_name, s_type, balance, self.service.db_name)
                conn.close()
                self.service.auto_save()
            messagebox.showinfo("Thành công", "Nhập dữ liệu thành công!")
            self._refresh_all()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi nhập dữ liệu: {e}")

    def _export_data(self, file_type="students_csv"):
        try:
            if file_type == "students_csv":
                filepath = "students.csv"
                students = self.service.get_all_students()
                with open(filepath, "w", newline='', encoding="utf-8-sig") as f:
                    writer = csv.DictWriter(f, fieldnames=["id", "name", "class_name", "type", "balance"])
                    writer.writeheader()
                    writer.writerows(students)
            elif file_type == "logs_csv":
                filepath = "parking_logs.csv"
                logs = self.service.get_all_logs()
                with open(filepath, "w", newline='', encoding="utf-8-sig") as f:
                    writer = csv.DictWriter(f, fieldnames=["log_id", "student_id", "name", "type", "checkin_time", "checkout_time"])
                    writer.writeheader()
                    writer.writerows(logs)
            else:
                filepath = "parking_backup.db"
                shutil.copy2(self.service.db_name, filepath)
            messagebox.showinfo("Thành công", f"Xuất dữ liệu thành công ra {filepath}!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi xuất dữ liệu: {e}")

    # ---- Cửa sổ phụ ----

    def _open_add_student(self, refresh_callback=None, default_sid=""):
        win = tk.Toplevel(self.root)
        win.title("Thêm sinh viên")
        win.geometry("350x330")
        win.resizable(False, False)
        win.grab_set()

        frame = ttk.Frame(win, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Mã sinh viên:").grid(row=0, column=0, sticky=tk.W, pady=5)
        entry_sid = ttk.Entry(frame, width=25)
        entry_sid.grid(row=0, column=1, pady=5)
        if default_sid:
            entry_sid.insert(0, default_sid)
            entry_sid.config(state="readonly")
        entry_sid.focus()

        ttk.Label(frame, text="Tên sinh viên:").grid(row=1, column=0, sticky=tk.W, pady=5)
        entry_name = ttk.Entry(frame, width=25)
        entry_name.grid(row=1, column=1, pady=5)

        ttk.Label(frame, text="Lớp:").grid(row=2, column=0, sticky=tk.W, pady=5)
        entry_class = ttk.Entry(frame, width=25)
        entry_class.grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Loại vé:").grid(row=3, column=0, sticky=tk.W, pady=5)
        var_type = tk.StringVar(value="day")
        frame_radio = ttk.Frame(frame)
        frame_radio.grid(row=3, column=1, sticky=tk.W)
        ttk.Radiobutton(frame_radio, text="Vé ngày", variable=var_type, value="day").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(frame_radio, text="Vé tháng", variable=var_type, value="month").pack(side=tk.LEFT)

        ttk.Label(frame, text="Số dư (VNĐ):").grid(row=4, column=0, sticky=tk.W, pady=5)
        entry_balance = ttk.Entry(frame, width=25)
        entry_balance.insert(0, "0")
        entry_balance.grid(row=4, column=1, pady=5)

        lbl_msg = ttk.Label(frame, text="", foreground="gray", wraplength=300)
        lbl_msg.grid(row=5, column=0, columnspan=2, pady=5)

        def do_add():
            sid = entry_sid.get().strip()
            name = entry_name.get().strip()
            class_name = entry_class.get().strip()
            ttype = var_type.get()
            if not sid or not name:
                lbl_msg.config(text="Vui lòng điền mã và tên!", foreground="red")
                return
            try:
                b_str = entry_balance.get().strip()
                balance = int(b_str) if b_str else 0
            except ValueError:
                lbl_msg.config(text="Số dư phải là số hợp lệ!", foreground="red")
                return
                
            success, msg = self.service.add_student(sid, name, class_name, ttype, balance)
            if success:
                lbl_msg.config(text=msg, foreground="green")
                if not default_sid:
                    entry_sid.delete(0, tk.END)
                entry_name.delete(0, tk.END)
                entry_class.delete(0, tk.END)
                entry_balance.delete(0, tk.END)
                entry_balance.insert(0, "0")
                if not default_sid:
                    entry_sid.focus()
                self._refresh_all(keep_msg=True)
                if refresh_callback:
                    refresh_callback()
            else:
                lbl_msg.config(text=msg, foreground="red")

        ttk.Button(frame, text="Thêm", command=do_add).grid(row=6, column=0, columnspan=2, pady=10)

    def _open_student_list(self):
        win = tk.Toplevel(self.root)
        win.title("Danh sách sinh viên")
        win.geometry("800x500")
        win.grab_set()

        menubar = tk.Menu(win)
        view_menu = tk.Menu(menubar, tearoff=0)
        
        col_vars = {
            "check": tk.BooleanVar(value=True),
            "edit": tk.BooleanVar(value=True),
            "stt": tk.BooleanVar(value=True),
            "id": tk.BooleanVar(value=True),
            "class_name": tk.BooleanVar(value=True),
            "name": tk.BooleanVar(value=True),
            "type": tk.BooleanVar(value=True),
            "balance": tk.BooleanVar(value=True)
        }
        
        cols = ("check", "edit", "stt", "id", "class_name", "name", "type", "balance")

        def update_display_cols():
            display_cols = [col for col in cols if col_vars[col].get()]
            tree.configure(displaycolumns=display_cols)

        view_menu.add_checkbutton(label="☑ (Checkbox)", variable=col_vars["check"], command=update_display_cols)
        view_menu.add_checkbutton(label="Sửa", variable=col_vars["edit"], command=update_display_cols)
        view_menu.add_checkbutton(label="STT", variable=col_vars["stt"], command=update_display_cols)
        view_menu.add_checkbutton(label="Mã SV", variable=col_vars["id"], command=update_display_cols)
        view_menu.add_checkbutton(label="Lớp", variable=col_vars["class_name"], command=update_display_cols)
        view_menu.add_checkbutton(label="Tên", variable=col_vars["name"], command=update_display_cols)
        view_menu.add_checkbutton(label="Loại vé", variable=col_vars["type"], command=update_display_cols)
        view_menu.add_checkbutton(label="Số dư", variable=col_vars["balance"], command=update_display_cols)
        
        menubar.add_cascade(label="Xem", menu=view_menu)
        win.config(menu=menubar)

        top_f = ttk.Frame(win, padding=10)
        top_f.pack(fill=tk.X)
        
        def delete_selected():
            to_delete = [tree.set(item, "id") for item in tree.get_children() if tree.set(item, "check") == "☑"]
            if not to_delete:
                messagebox.showwarning("Chú ý", "Chưa chọn sinh viên nào để xóa!", parent=win)
                return
            if messagebox.askyesno("Xác nhận", f"Xóa {len(to_delete)} sinh viên?", parent=win):
                for sid in to_delete:
                    self.service.delete_student(sid)
                refresh_list()
                self._refresh_all(keep_msg=True)

        def recharge_selected():
            to_recharge = [tree.set(item, "id") for item in tree.get_children() if tree.set(item, "check") == "☑"]
            if not to_recharge:
                messagebox.showwarning("Chú ý", "Chưa chọn sinh viên nào để nạp tiền!", parent=win)
                return
            amount_str = simpledialog.askstring("Nạp tiền", f"Nhập số tiền muốn nạp cho {len(to_recharge)} sinh viên:", parent=win)
            if amount_str:
                try:
                    amount = int(amount_str)
                    success, msg = self.service.recharge_students(to_recharge, amount)
                    if success:
                        messagebox.showinfo("Thành công", msg, parent=win)
                        refresh_list()
                    else:
                        messagebox.showerror("Lỗi", msg, parent=win)
                except ValueError:
                    messagebox.showerror("Lỗi", "Số tiền không hợp lệ!", parent=win)

        def change_ticket(ttype):
            to_change = [tree.set(item, "id") for item in tree.get_children() if tree.set(item, "check") == "☑"]
            if not to_change:
                messagebox.showwarning("Chú ý", "Chưa chọn sinh viên nào!", parent=win)
                return
            tname = "vé tháng" if ttype == "month" else "vé ngày"
            if messagebox.askyesno("Xác nhận", f"Chuyển {len(to_change)} sinh viên sang {tname}?", parent=win):
                success, msg = self.service.change_ticket_type(to_change, ttype)
                if msg:
                    messagebox.showinfo("Kết quả", msg, parent=win)
                refresh_list()
                self._refresh_all(keep_msg=True)

        ttk.Button(top_f, text="Xóa đã chọn", command=delete_selected).pack(side=tk.LEFT)
        ttk.Button(top_f, text="Nạp tiền", command=recharge_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_f, text="Chuyển Vé Tháng", command=lambda: change_ticket("month")).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_f, text="Chuyển Vé Ngày", command=lambda: change_ticket("day")).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_f, text="Thêm sinh viên", command=lambda: self._open_add_student(refresh_callback=refresh_list)).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(top_f, text="Lọc theo loại vé:").pack(side=tk.LEFT, padx=(20, 5))
        var_filter = tk.StringVar(value="Tất cả")
        cb_filter = ttk.Combobox(top_f, textvariable=var_filter, values=["Tất cả", "Vé ngày", "Vé tháng"], state="readonly", width=10)
        cb_filter.pack(side=tk.LEFT)
        cb_filter.bind("<<ComboboxSelected>>", lambda e: refresh_list())

        tree = ttk.Treeview(win, columns=cols, show="headings", height=15)
        
        tree.heading("check", text="☑")
        tree.heading("edit", text="Sửa")
        tree.heading("stt", text="STT")
        tree.heading("id", text="Mã SV")
        tree.heading("type", text="Loại vé")
        tree.heading("balance", text="Số dư")

        tree.column("check", width=30, stretch=tk.NO, anchor=tk.CENTER)
        tree.column("edit", width=40, stretch=tk.NO, anchor=tk.CENTER)
        tree.column("stt", width=40, stretch=tk.NO, anchor=tk.CENTER)
        tree.column("id", width=100, anchor=tk.W)
        tree.column("class_name", width=120, anchor=tk.W)
        tree.column("name", width=200, anchor=tk.W)
        tree.column("type", width=80, anchor=tk.CENTER)
        tree.column("balance", width=100, anchor=tk.W)

        sort_states = {"class_name": False, "name": False}

        def treeview_sort_column(col):
            reverse = sort_states[col]
            l = [(tree.set(k, col), k) for k in tree.get_children('')]
            if col == "name":
                l.sort(key=lambda x: (x[0].split()[-1] if x[0].split() else "", x[0]), reverse=reverse)
            else:
                l.sort(reverse=reverse)
            for index, (val, k) in enumerate(l):
                tree.move(k, '', index)
            sort_states[col] = not reverse

        tree.heading("class_name", text="Lớp ↕", command=lambda: treeview_sort_column("class_name"))
        tree.heading("name", text="Tên ↕", command=lambda: treeview_sort_column("name"))

        def refresh_list():
            for item in tree.get_children():
                tree.delete(item)
            students = self.service.get_all_students()
            students.sort(key=lambda x: (x['name'].split()[-1] if x['name'].split() else "", x['name']))
            f_val = var_filter.get()
            for i, s in enumerate(students, 1):
                vtype = "Tháng" if s["type"] == "month" else "Ngày"
                if f_val == "Vé ngày" and s["type"] != "day": continue
                if f_val == "Vé tháng" and s["type"] != "month": continue
                tree.insert("", tk.END, values=("☐", "✏️", i, s["id"], s.get("class_name", ""), s["name"], vtype, f"{s.get('balance', 0):,}đ"))

        refresh_list()

        def on_click(event):
            region = tree.identify_region(event.x, event.y)
            if region == "cell":
                column = tree.identify_column(event.x)
                item = tree.identify_row(event.y)
                if column == "#1": # check
                    current = tree.set(item, "check")
                    new_val = "☑" if current == "☐" else "☐"
                    tree.set(item, "check", new_val)
                elif column == "#2": # edit
                    self._edit_student(tree.set(item, "id"), refresh_list)
        
        tree.bind('<ButtonRelease-1>', on_click)

        scrollbar = ttk.Scrollbar(win, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _edit_student(self, student_id, refresh_callback):
        student = self.service.find_student(student_id)
        if not student: return
        
        win = tk.Toplevel(self.root)
        win.title("Sửa sinh viên")
        win.geometry("350x260")
        win.resizable(False, False)
        win.grab_set()

        frame = ttk.Frame(win, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Mã sinh viên:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, text=student['id'], font=("Arial", 10, "bold")).grid(row=0, column=1, sticky=tk.W, pady=5)

        ttk.Label(frame, text="Tên sinh viên:").grid(row=1, column=0, sticky=tk.W, pady=5)
        entry_name = ttk.Entry(frame, width=25)
        entry_name.insert(0, student['name'])
        entry_name.grid(row=1, column=1, pady=5)

        ttk.Label(frame, text="Lớp:").grid(row=2, column=0, sticky=tk.W, pady=5)
        entry_class = ttk.Entry(frame, width=25)
        entry_class.insert(0, student.get('class_name', ''))
        entry_class.grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Loại vé:").grid(row=3, column=0, sticky=tk.W, pady=5)
        var_type = tk.StringVar(value=student['type'])
        frame_radio = ttk.Frame(frame)
        frame_radio.grid(row=3, column=1, sticky=tk.W)
        ttk.Radiobutton(frame_radio, text="Vé ngày", variable=var_type, value="day").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(frame_radio, text="Vé tháng", variable=var_type, value="month").pack(side=tk.LEFT)

        def do_save():
            name = entry_name.get().strip()
            class_name = entry_class.get().strip()
            ttype = var_type.get()
            success, msg = self.service.update_student(student['id'], name, class_name, ttype)
            if success:
                messagebox.showinfo("Thành công", "Đã cập nhật sinh viên!", parent=win)
                refresh_callback()
                self._refresh_all(keep_msg=True)
                win.destroy()
            else:
                messagebox.showerror("Lỗi", msg, parent=win)

        ttk.Button(frame, text="Lưu", command=do_save).grid(row=4, column=0, columnspan=2, pady=15)

    def _open_stats(self):
        win = tk.Toplevel(self.root)
        win.title("Thống kê hôm nay")
        win.geometry("350x200")
        win.resizable(False, False)
        win.grab_set()

        stats = self.service.get_today_stats()

        frame = ttk.Frame(win, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame, text="THỐNG KÊ HÔM NAY",
            font=("Arial", 13, "bold")
        ).pack(pady=(0, 15))

        info = (
            f"Tổng xe vào hôm nay:  {stats['total_vehicles']}\n"
            f"Tổng doanh thu:       {stats['total_revenue']:,}đ\n"
            f"Xe đang trong bãi:    {stats['current_in_lot']}\n"
            f"Chỗ còn trống:        {stats['available_slots']}"
        )
        ttk.Label(
            frame, text=info, font=("Consolas", 11), justify=tk.LEFT
        ).pack()

    def _open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Cài đặt hệ thống")
        win.geometry("350x250")
        win.resizable(False, False)
        win.grab_set()

        frame = ttk.Frame(win, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        settings = self.service.get_settings()

        ttk.Label(frame, text="Giới hạn chỗ đỗ xe:").grid(row=0, column=0, sticky=tk.W, pady=10)
        entry_capacity = ttk.Entry(frame, width=15)
        entry_capacity.insert(0, settings.get("capacity", 200))
        entry_capacity.grid(row=0, column=1, pady=10)

        ttk.Label(frame, text="Phí gửi 1 lần (Vé ngày):").grid(row=1, column=0, sticky=tk.W, pady=10)
        entry_fee_day = ttk.Entry(frame, width=15)
        entry_fee_day.insert(0, settings.get("fee_day", 3000))
        entry_fee_day.grid(row=1, column=1, pady=10)

        ttk.Label(frame, text="Phí đăng ký Vé tháng:").grid(row=2, column=0, sticky=tk.W, pady=10)
        entry_fee_month = ttk.Entry(frame, width=15)
        entry_fee_month.insert(0, settings.get("fee_month", 50000))
        entry_fee_month.grid(row=2, column=1, pady=10)

        def save_settings():
            try:
                cap = int(entry_capacity.get())
                f_day = int(entry_fee_day.get())
                f_month = int(entry_fee_month.get())
                self.service.update_settings(cap, f_day, f_month)
                messagebox.showinfo("Thành công", "Đã lưu cài đặt!", parent=win)
                self._refresh_all(keep_msg=True)
                win.destroy()
            except ValueError:
                messagebox.showerror("Lỗi", "Vui lòng nhập số hợp lệ!", parent=win)

        ttk.Button(frame, text="Lưu thay đổi", command=save_settings).grid(row=3, column=0, columnspan=2, pady=20)

    # ---- Chạy ----

    def run(self):
        """Khởi chạy vòng lặp chính của GUI."""
        self.entry_id.focus()
        self.root.mainloop()


def run_gui():
    """Hàm khởi chạy GUI."""
    app = ParkingGUI()
    app.run()


if __name__ == "__main__":
    run_gui()
