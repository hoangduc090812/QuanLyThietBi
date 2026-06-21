import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, BooleanVar, StringVar
import datetime

class MainFrame(ctk.CTkFrame):
    def __init__(self, master, controller, manager):
        super().__init__(master)
        self.controller = controller
        self.manager = manager

        # Header
        self.header_frame = ctk.CTkFrame(self, height=60, corner_radius=0)
        self.header_frame.pack(fill="x")
        ctk.CTkLabel(self.header_frame, text="QUẢN LÝ THIẾT BỊ (ADMIN)", font=("Arial",24,"bold")).pack(side="left", padx=20)
        self.lbl_user = ctk.CTkLabel(self.header_frame, text="", font=("Arial",14))
        self.lbl_user.pack(side="right", padx=20)
        ctk.CTkButton(self.header_frame, text="Đăng xuất", command=self.logout).pack(side="right", padx=10)
        self.update_user_label()

        self.tabview = ctk.CTkTabview(self, corner_radius=10)
        self.tabview.pack(fill="both", expand=True, padx=15, pady=15)
        self.tabview.add("📦 Thiết bị")
        self.tabview.add("📄 Phiếu mượn")
        self.tabview.add("📜 Nhật ký")

        self.setup_device_tab()
        self.setup_slip_tab()
        self.setup_log_tab()

    def update_user_label(self):
        user = self.manager.current_user if self.manager.current_user else "Admin"
        self.lbl_user.configure(text=f"Xin chào, {user}")

    def logout(self):
        self.manager.current_user = None
        self.manager.current_user_id = None
        self.controller.show_frame("RoleFrame")
        self.controller.frames["LoginFrame"].clear_entries()

    # ---------- TAB THIẾT BỊ ----------
    def setup_device_tab(self):
        tab = self.tabview.tab("📦 Thiết bị")
        search_frame = ctk.CTkFrame(tab)
        search_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(search_frame, text="Tìm kiếm:").pack(side="left", padx=(10,5))
        self.device_search_var = StringVar()
        ctk.CTkEntry(search_frame, textvariable=self.device_search_var, width=250, placeholder_text="Mã hoặc tên...").pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="🔍 Tìm", width=80, command=self.refresh_devices).pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="➕ Thêm thiết bị", width=120, fg_color="#2196F3", command=self.add_device_dialog).pack(side="right", padx=10)

        self.device_container = ctk.CTkScrollableFrame(tab, label_text="Danh sách thiết bị (chọn checkbox)")
        self.device_container.pack(fill="both", expand=True, padx=15, pady=10)
        btn_frame = ctk.CTkFrame(tab)
        btn_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkButton(btn_frame, text="✏️ Sửa thiết bị được chọn", width=200, command=self.edit_selected_device).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🗑️ Xóa các thiết bị được chọn", width=200, fg_color="#f44336", command=self.delete_selected_devices).pack(side="left", padx=5)

        self.device_checkboxes = {}
        self.device_info = {}
        self.refresh_devices()

    def refresh_devices(self):
        for w in self.device_container.winfo_children():
            w.destroy()
        self.device_checkboxes.clear()
        self.device_info.clear()
        search = self.device_search_var.get().strip()
        devices = self.manager.get_devices(search)
        groups = {}
        for d in devices:
            grp = d[3] if d[3] else "Chưa phân nhóm"
            groups.setdefault(grp, []).append(d)
        for grp_name, dev_list in groups.items():
            group_frame = ctk.CTkFrame(self.device_container, corner_radius=8, border_width=1)
            group_frame.pack(fill="x", padx=5, pady=5)
            title_frame = ctk.CTkFrame(group_frame, fg_color="transparent")
            title_frame.pack(fill="x")
            is_open = BooleanVar(value=True)
            btn_toggle = ctk.CTkButton(title_frame, text="▼", width=30,
                                    command=lambda f=group_frame, var=is_open: self.toggle_group_device(f, var))
            btn_toggle.pack(side="left", padx=5)
            ctk.CTkLabel(title_frame, text=grp_name, font=("Arial",14,"bold")).pack(side="left")
            items_frame = ctk.CTkFrame(group_frame, fg_color="transparent")
            items_frame.pack(fill="x", padx=30, pady=5)
            group_frame.items_frame = items_frame
            group_frame.is_open = is_open
            for dev in dev_list:
                dev_id, asset, name, _, status, desc = dev
                status_text = {'available':'✅ Sẵn sàng','borrowed':'📤 Đang mượn','maintenance':'🔧 Bảo trì','retired':'📦 Thanh lý'}.get(status, status)
                label = f"{asset} - {name} [{status_text}]"
                if desc:
                    label += f" - {desc}"
                var = BooleanVar()
                chk = ctk.CTkCheckBox(items_frame, text=label, variable=var)
                chk.pack(anchor="w", padx=5, pady=2)
                self.device_checkboxes[dev_id] = var
                self.device_info[dev_id] = (dev_id, asset, name, status, desc)

    def toggle_group_device(self, group_frame, is_open):
        if is_open.get():
            group_frame.items_frame.pack_forget()
            is_open.set(False)
            for child in group_frame.winfo_children():
                if isinstance(child, ctk.CTkFrame):
                    for btn in child.winfo_children():
                        if isinstance(btn, ctk.CTkButton):
                            btn.configure(text="▶")
                            break
                    break
        else:
            group_frame.items_frame.pack(fill="x", padx=30, pady=5)
            is_open.set(True)
            for child in group_frame.winfo_children():
                if isinstance(child, ctk.CTkFrame):
                    for btn in child.winfo_children():
                        if isinstance(btn, ctk.CTkButton):
                            btn.configure(text="▼")
                            break
                    break

    def get_selected_device_ids(self):
        return [did for did, var in self.device_checkboxes.items() if var.get()]

    def edit_selected_device(self):
        sel = self.get_selected_device_ids()
        if not sel:
            messagebox.showwarning("Chọn thiết bị", "Vui lòng chọn một thiết bị để sửa")
            return
        if len(sel) > 1:
            messagebox.showwarning("Chỉ được chọn một", "Vui lòng chỉ chọn một thiết bị")
            return
        dev_id = sel[0]
        dev = self.manager.db.query("SELECT id, asset_code, name, group_id, status, description FROM devices WHERE id=?", (dev_id,))
        if not dev:
            messagebox.showerror("Lỗi", "Không tìm thấy thiết bị")
            return
        self._edit_device_dialog(dev[0])

    def _edit_device_dialog(self, dev):
        dev_id, old_asset, old_name, old_group_id, old_status, old_desc = dev
        groups = self.manager.get_groups()
        if not groups:
            messagebox.showerror("Lỗi", "Chưa có nhóm thiết bị")
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title("Sửa thiết bị")
        dialog.geometry("500x550")
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="SỬA THIẾT BỊ", font=("Arial",18,"bold")).pack(pady=(20,15))
        frame = ctk.CTkFrame(dialog)
        frame.pack(padx=30, pady=10, fill="both", expand=True)

        ctk.CTkLabel(frame, text="Mã tài sản (*):").pack(anchor="w", pady=(10,2))
        entry_code = ctk.CTkEntry(frame, width=350)
        entry_code.insert(0, old_asset)
        entry_code.pack(fill="x")
        ctk.CTkLabel(frame, text="Tên thiết bị (*):").pack(anchor="w", pady=(10,2))
        entry_name = ctk.CTkEntry(frame, width=350)
        entry_name.insert(0, old_name)
        entry_name.pack(fill="x")
        ctk.CTkLabel(frame, text="Nhóm:").pack(anchor="w", pady=(10,2))
        group_var = StringVar()
        group_list = [f"{g[0]} - {g[1]}" for g in groups]
        group_combo = ctk.CTkComboBox(frame, values=group_list, width=350, variable=group_var)
        for g in groups:
            if g[0] == old_group_id:
                group_var.set(f"{g[0]} - {g[1]}")
                break
        if not group_var.get() and group_list:
            group_var.set(group_list[0])
        group_combo.pack(fill="x")
        ctk.CTkLabel(frame, text="Trạng thái:").pack(anchor="w", pady=(10,2))
        status_var = StringVar(value=old_status)
        status_combo = ctk.CTkComboBox(frame, values=["available","borrowed","maintenance","retired"], width=350, variable=status_var)
        status_combo.pack(fill="x")
        ctk.CTkLabel(frame, text="Mô tả:").pack(anchor="w", pady=(10,2))
        text_desc = ctk.CTkTextbox(frame, height=100, width=350)
        if old_desc:
            text_desc.insert("1.0", old_desc)
        text_desc.pack(fill="x")

        def save():
            code = entry_code.get().strip()
            name = entry_name.get().strip()
            if not code or not name:
                messagebox.showerror("Lỗi", "Mã và tên không được trống")
                return
            group_str = group_var.get()
            group_id = int(group_str.split(" - ")[0]) if group_str else None
            status = status_var.get()
            desc = text_desc.get("1.0","end").strip()
            try:
                self.manager.update_device(dev_id, code, name, group_id, status, desc)
                messagebox.showinfo("Thành công", "Cập nhật thiết bị")
                dialog.destroy()
                self.refresh_devices()
            except Exception as e:
                messagebox.showerror("Lỗi", str(e))
        ctk.CTkButton(dialog, text="Cập nhật", width=150, command=save).pack(pady=20)

    def delete_selected_devices(self):
        sel = self.get_selected_device_ids()
        if not sel:
            messagebox.showwarning("Chọn thiết bị", "Chọn ít nhất một thiết bị để xóa")
            return
        if messagebox.askyesno("Xác nhận xóa", f"Xóa {len(sel)} thiết bị?"):
            for did in sel:
                self.manager.delete_device(did)
            messagebox.showinfo("Thành công", "Đã xóa thiết bị")
            self.refresh_devices()

    def add_device_dialog(self):
        groups = self.manager.get_groups()
        if not groups:
            messagebox.showerror("Lỗi", "Chưa có nhóm thiết bị. Vui lòng tạo nhóm trong database trước.")
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title("Thêm thiết bị")
        dialog.geometry("500x550")
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="THÊM THIẾT BỊ", font=("Arial",18,"bold")).pack(pady=(20,15))
        frame = ctk.CTkFrame(dialog)
        frame.pack(padx=30, pady=10, fill="both", expand=True)

        ctk.CTkLabel(frame, text="Mã tài sản (*):").pack(anchor="w", pady=(10,2))
        entry_code = ctk.CTkEntry(frame, width=350)
        entry_code.pack(fill="x")
        ctk.CTkLabel(frame, text="Tên thiết bị (*):").pack(anchor="w", pady=(10,2))
        entry_name = ctk.CTkEntry(frame, width=350)
        entry_name.pack(fill="x")
        ctk.CTkLabel(frame, text="Nhóm:").pack(anchor="w", pady=(10,2))
        group_var = StringVar()
        group_combo = ctk.CTkComboBox(frame, values=[f"{g[0]} - {g[1]}" for g in groups], width=350, variable=group_var)
        group_combo.pack(fill="x")
        if groups:
            group_combo.set(f"{groups[0][0]} - {groups[0][1]}")
        ctk.CTkLabel(frame, text="Trạng thái:").pack(anchor="w", pady=(10,2))
        status_var = StringVar(value="available")
        status_combo = ctk.CTkComboBox(frame, values=["available","borrowed","maintenance","retired"], width=350, variable=status_var)
        status_combo.pack(fill="x")
        ctk.CTkLabel(frame, text="Mô tả:").pack(anchor="w", pady=(10,2))
        text_desc = ctk.CTkTextbox(frame, height=100, width=350)
        text_desc.pack(fill="x")

        def save():
            code = entry_code.get().strip()
            name = entry_name.get().strip()
            if not code or not name:
                messagebox.showerror("Lỗi", "Mã và tên không được trống")
                return
            group_str = group_var.get()
            group_id = int(group_str.split(" - ")[0]) if group_str else None
            status = status_var.get()
            desc = text_desc.get("1.0","end").strip()
            try:
                self.manager.add_device(code, name, group_id, status, desc)
                messagebox.showinfo("Thành công", "Đã thêm thiết bị")
                dialog.destroy()
                self.refresh_devices()
            except Exception as e:
                messagebox.showerror("Lỗi", str(e))
        ctk.CTkButton(dialog, text="Lưu", width=150, command=save).pack(pady=20)

    # ---------- TAB PHIẾU MƯỢN ----------
    def setup_slip_tab(self):
        tab = self.tabview.tab("📄 Phiếu mượn")

        search_frame = ctk.CTkFrame(tab)
        search_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(search_frame, text="Tìm theo mã/người mượn:").pack(side="left", padx=5)
        self.slip_search_var = StringVar()
        ctk.CTkEntry(search_frame, textvariable=self.slip_search_var, width=200).pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="🔍 Tìm", command=self.refresh_slip_list).pack(side="left", padx=5)
        ctk.CTkLabel(search_frame, text="Từ ngày:").pack(side="left", padx=(20,5))
        self.from_date_var = StringVar()
        ctk.CTkEntry(search_frame, textvariable=self.from_date_var, width=120, placeholder_text="YYYY-MM-DD").pack(side="left", padx=5)
        ctk.CTkLabel(search_frame, text="Đến ngày:").pack(side="left", padx=5)
        self.to_date_var = StringVar()
        ctk.CTkEntry(search_frame, textvariable=self.to_date_var, width=120, placeholder_text="YYYY-MM-DD").pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="Lọc theo ngày", command=self.refresh_slip_list).pack(side="left", padx=5)

        main_paned = ctk.CTkFrame(tab)
        main_paned.pack(fill="both", expand=True, padx=15, pady=10)
        main_paned.grid_columnconfigure(0, weight=1)
        main_paned.grid_columnconfigure(1, weight=2)
        main_paned.grid_rowconfigure(0, weight=1)

        left_frame = ctk.CTkFrame(main_paned, corner_radius=8)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0,5))
        ctk.CTkLabel(left_frame, text="📋 Danh sách phiếu mượn", font=("Arial",14,"bold")).pack(pady=5)
        self.slip_listbox = tk.Listbox(left_frame, bg="#2b2b2b", fg="white", selectbackground="#1f538d",
                                    font=("Arial",11), height=15, exportselection=False)
        self.slip_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        self.slip_listbox.bind('<<ListboxSelect>>', self.on_slip_selected_admin)

        right_frame = ctk.CTkFrame(main_paned, corner_radius=8)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(5,0))
        ctk.CTkLabel(right_frame, text="🔧 Chi tiết thiết bị trong phiếu", font=("Arial",14,"bold")).pack(pady=5)
        self.slip_info_label = ctk.CTkLabel(right_frame, text="", justify="left")
        self.slip_info_label.pack(anchor="w", padx=10, pady=5)
        self.device_detail_container = ctk.CTkScrollableFrame(right_frame, label_text="Thiết bị trong phiếu")
        self.device_detail_container.pack(fill="both", expand=True, padx=10, pady=10)
        btn_frame = ctk.CTkFrame(right_frame)
        btn_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(btn_frame, text="✏️ Sửa thông tin phiếu", command=self.edit_slip_admin).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🗑️ Xóa mềm phiếu", fg_color="#f44336", command=self.soft_delete_slip_admin).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="✅ Trả các thiết bị đã chọn", command=self.return_devices_admin).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔒 Đóng phiếu (trả tất cả)", fg_color="#2196F3", command=self.close_slip_admin).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔄 Mở lại mượn (thiết bị đã chọn)", fg_color="#ff8c00", command=self.reopen_devices_admin).pack(side="left", padx=5)

        self.slip_list_data = []
        self.current_slip_id = None
        self.slip_details = None
        self.device_items_vars = {}
        self.device_items_info = {}
        self.refresh_slip_list()

    def refresh_slip_list(self):
        keyword = self.slip_search_var.get().strip()
        from_date = self.from_date_var.get().strip()
        to_date = self.to_date_var.get().strip()
        slips = self.manager.get_borrow_slips(keyword, from_date, to_date)
        self.slip_listbox.delete(0, tk.END)
        self.slip_list_data.clear()
        for s in slips:
            slip_id, code, borrower, _, status, bdate = s
            icon = "📖" if status == "OPEN" else "✅" if status == "CLOSE" else "🗑️"
            display = f"{icon} {code} | {borrower} | {bdate if bdate else '?'} | {status}"
            self.slip_listbox.insert(tk.END, display)
            self.slip_list_data.append((slip_id, display))
        self.clear_slip_detail()
        self.current_slip_id = None

    def clear_slip_detail(self):
        for w in self.device_detail_container.winfo_children():
            w.destroy()
        self.device_items_vars.clear()
        self.device_items_info.clear()
        self.slip_info_label.configure(text="")

    def on_slip_selected_admin(self, event):
        selection = self.slip_listbox.curselection()
        if not selection:
            return
        idx = selection[0]
        slip_id, _ = self.slip_list_data[idx]
        self.current_slip_id = slip_id
        self.load_slip_detail_admin(slip_id)

    def load_slip_detail_admin(self, slip_id):
        self.clear_slip_detail()
        slip = self.manager.get_borrow_slip(slip_id)
        if not slip:
            messagebox.showerror("Lỗi", "Không tìm thấy phiếu")
            return
        self.slip_details = slip
        info = f"Mã phiếu: {slip[1]}\nNgười mượn: {slip[2]}\nCông trình: {slip[3]}\nTrạng thái: {slip[4]}\nNgày tạo: {slip[7]}\nNgày mượn: {slip[8] if slip[8] else '?'}"
        self.slip_info_label.configure(text=info)

        items = self.manager.db.query("""
            SELECT bi.device_id, d.asset_code, d.name, bi.scanned_out_at, bi.scanned_in_at, bi.return_status
            FROM borrow_items bi
            JOIN devices d ON bi.device_id = d.id
            WHERE bi.slip_id = ?
        """, (slip_id,))
        if not items:
            ctk.CTkLabel(self.device_detail_container, text="Phiếu này không có thiết bị.").pack(pady=10)
            return
        for dev_id, asset, name, out_at, in_at, ret_status in items:
            status_text = "✅ Đã trả" if in_at else "📤 Chưa trả"
            display = f"{asset} - {name} (mượn: {out_at}) - {status_text}"
            var = BooleanVar()
            chk = ctk.CTkCheckBox(self.device_detail_container, text=display, variable=var, font=("Arial",11))
            chk.pack(anchor="w", padx=5, pady=2)
            self.device_items_vars[dev_id] = var
            self.device_items_info[dev_id] = (dev_id, asset, name, out_at, in_at, ret_status)

    def get_selected_device_ids_admin(self):
        return [dev_id for dev_id, var in self.device_items_vars.items() if var.get()]

    def return_devices_admin(self):
        if not self.current_slip_id:
            messagebox.showwarning("Chú ý", "Chọn phiếu trước")
            return
        selected = self.get_selected_device_ids_admin()
        if not selected:
            messagebox.showwarning("Chú ý", "Chọn thiết bị cần trả")
            return
        # Kiểm tra chỉ chọn các thiết bị chưa trả
        already_returned = []
        for dev_id in selected:
            info = self.device_items_info.get(dev_id)
            if info and info[4] is not None:
                already_returned.append(dev_id)
        if already_returned:
            messagebox.showwarning("Chú ý", f"Các thiết bị {already_returned} đã được trả trước đó. Không thể trả lại.")
            return
        if messagebox.askyesno("Xác nhận", f"Trả {len(selected)} thiết bị?"):
            self.manager.return_devices(self.current_slip_id, selected)
            messagebox.showinfo("Thành công", "Đã cập nhật trạng thái thiết bị")
            self.load_slip_detail_admin(self.current_slip_id)
            self.refresh_slip_list()

    def close_slip_admin(self):
        if not self.current_slip_id:
            messagebox.showwarning("Chú ý", "Chọn phiếu trước")
            return
        if self.slip_details and self.slip_details[4] == 'CLOSE':
            messagebox.showinfo("Thông báo", "Phiếu này đã được đóng trước đó.")
            return
        if not messagebox.askyesno("Xác nhận", "Đóng phiếu sẽ trả toàn bộ thiết bị chưa trả. Bạn chắc chắn?"):
            return
        pending = self.manager.db.query("SELECT device_id FROM borrow_items WHERE slip_id = ? AND scanned_in_at IS NULL", (self.current_slip_id,))
        pending_ids = [row[0] for row in pending]
        if pending_ids:
            self.manager.return_devices(self.current_slip_id, pending_ids)
        else:
            now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.manager.db.execute("UPDATE borrow_slips SET status='CLOSE', return_at=? WHERE id=?", (now, self.current_slip_id))
            self.manager._log_activity('CLOSE_SLIP', 'borrow_slip', str(self.current_slip_id), "Admin đóng phiếu (không có thiết bị cần trả)")
        messagebox.showinfo("Thành công", "Đã đóng phiếu và cập nhật trạng thái thiết bị")
        self.load_slip_detail_admin(self.current_slip_id)
        self.refresh_slip_list()

    def reopen_devices_admin(self):
        if not self.current_slip_id:
            messagebox.showwarning("Chú ý", "Chọn phiếu trước")
            return
        selected = self.get_selected_device_ids_admin()
        if not selected:
            messagebox.showwarning("Chú ý", "Chọn thiết bị đã trả để mở lại mượn")
            return
        not_returned = []
        for dev_id in selected:
            info = self.device_items_info.get(dev_id)
            if info and info[4] is None:
                not_returned.append(dev_id)
        if not_returned:
            messagebox.showwarning("Chú ý", f"Các thiết bị {not_returned} chưa được trả, không thể mở lại mượn.")
            return
        if messagebox.askyesno("Xác nhận", f"Mở lại mượn {len(selected)} thiết bị?\nPhiếu sẽ chuyển về OPEN nếu đang CLOSE."):
            self.manager.reopen_devices(self.current_slip_id, selected)
            messagebox.showinfo("Thành công", "Đã mở lại mượn thiết bị")
            self.load_slip_detail_admin(self.current_slip_id)
            self.refresh_slip_list()

    def edit_slip_admin(self):
        if not self.current_slip_id:
            messagebox.showwarning("Chú ý", "Chọn phiếu cần sửa")
            return
        slip = self.slip_details
        if not slip:
            messagebox.showerror("Lỗi", "Không tìm thấy phiếu")
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title("Sửa phiếu mượn")
        dialog.geometry("500x500")
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="SỬA PHIẾU MƯỢN", font=("Arial",18,"bold")).pack(pady=(20,15))
        frame = ctk.CTkFrame(dialog)
        frame.pack(padx=30, pady=10, fill="both", expand=True)

        ctk.CTkLabel(frame, text="Mã phiếu (không sửa):").pack(anchor="w", pady=(10,2))
        ctk.CTkLabel(frame, text=slip[1]).pack(anchor="w", padx=10)
        ctk.CTkLabel(frame, text="Người mượn (*):").pack(anchor="w", pady=(10,2))
        entry_borrower = ctk.CTkEntry(frame, width=350)
        entry_borrower.insert(0, slip[2])
        entry_borrower.pack(fill="x")
        ctk.CTkLabel(frame, text="Công trình (*):").pack(anchor="w", pady=(10,2))
        entry_dest = ctk.CTkEntry(frame, width=350)
        entry_dest.insert(0, slip[3])
        entry_dest.pack(fill="x")
        ctk.CTkLabel(frame, text="Trạng thái phiếu:").pack(anchor="w", pady=(10,2))
        status_var = StringVar(value=slip[4])
        status_combo = ctk.CTkComboBox(frame, values=["OPEN","CLOSE","DELETED"], width=350, variable=status_var)
        status_combo.pack(fill="x")

        def save():
            b = entry_borrower.get().strip()
            d = entry_dest.get().strip()
            if not b or not d:
                messagebox.showerror("Lỗi", "Nhập đủ thông tin")
                return
            self.manager.update_borrow_slip(self.current_slip_id, b, d, status_var.get())
            messagebox.showinfo("Thành công", "Cập nhật phiếu thành công")
            dialog.destroy()
            self.load_slip_detail_admin(self.current_slip_id)
            self.refresh_slip_list()
        ctk.CTkButton(dialog, text="Lưu", width=150, command=save).pack(pady=20)

    def soft_delete_slip_admin(self):
        if not self.current_slip_id:
            messagebox.showwarning("Chú ý", "Chọn phiếu cần xóa")
            return
        slip_code = self.slip_details[1] if self.slip_details else "?"
        if messagebox.askyesno("Xác nhận", f"Xóa mềm phiếu {slip_code}?"):
            self.manager.soft_delete_borrow_slip(self.current_slip_id)
            messagebox.showinfo("Thành công", "Đã xóa mềm phiếu")
            self.refresh_slip_list()
            self.clear_slip_detail()

    # ---------- TAB NHẬT KÝ ----------
    def setup_log_tab(self):
        tab = self.tabview.tab("📜 Nhật ký")
        self.log_text = ctk.CTkTextbox(tab, wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=15, pady=10)
        self.log_text.insert("0.0", "Đang tải nhật ký...")
        self.refresh_logs()
        ctk.CTkButton(tab, text="🔄 Làm mới", command=self.refresh_logs).pack(pady=5)

    def refresh_logs(self):
        logs = self.manager.get_audit_logs(500)
        self.log_text.delete("0.0", "end")
        for log in logs:
            line = f"{log[0]} | {log[1]} | {log[2]} | {log[3]}:{log[4] or '-'} | {log[5]}\n"
            self.log_text.insert("end", line)