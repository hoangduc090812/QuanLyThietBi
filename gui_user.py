import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, BooleanVar, StringVar
import datetime

class UserFrame(ctk.CTkFrame):
    def __init__(self, master, controller, manager):
        super().__init__(master)
        self.controller = controller
        self.manager = manager
        self.manager.current_user = "staff"
        self.manager.current_user_id = 0

        header = ctk.CTkFrame(self, height=60, corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="MƯỢN / TRẢ THIẾT BỊ", font=("Arial", 24, "bold")).pack(side="left", padx=20)
        ctk.CTkButton(header, text="Quay lại", command=self.back_to_role).pack(side="right", padx=20)

        self.tabview = ctk.CTkTabview(self, corner_radius=10)
        self.tabview.pack(fill="both", expand=True, padx=15, pady=15)
        self.tabview.add("📥 MƯỢN")
        self.tabview.add("📤 TRẢ")

        self.setup_borrow_tab()
        self.setup_return_tab()

    def back_to_role(self):
        self.controller.show_frame("RoleFrame")

    # ========== TAB MƯỢN ==========
    def setup_borrow_tab(self):
        tab = self.tabview.tab("📥 MƯỢN")
        info_frame = ctk.CTkFrame(tab)
        info_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(info_frame, text="Người mượn:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.entry_borrower = ctk.CTkEntry(info_frame, width=200)
        self.entry_borrower.grid(row=0, column=1, padx=5, pady=5)
        ctk.CTkLabel(info_frame, text="Công trình:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.entry_dest = ctk.CTkEntry(info_frame, width=200)
        self.entry_dest.grid(row=0, column=3, padx=5, pady=5)
        ctk.CTkLabel(info_frame, text="Ghi chú:").grid(row=0, column=4, padx=5, pady=5, sticky="e")
        self.entry_notes = ctk.CTkEntry(info_frame, width=200)
        self.entry_notes.grid(row=0, column=5, padx=5, pady=5)

        self.borrow_container = ctk.CTkScrollableFrame(tab, label_text="Danh sách thiết bị có sẵn (chọn checkbox)")
        self.borrow_container.pack(fill="both", expand=True, padx=15, pady=10)
        self.borrow_checkboxes = {}
        self.load_available_devices()

        btn_frame = ctk.CTkFrame(tab)
        btn_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkButton(btn_frame, text="✅ Mượn các thiết bị đã chọn", width=200, command=self.borrow_selected).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔄 Làm mới", command=self.load_available_devices).pack(side="left", padx=5)

    def load_available_devices(self):
        for w in self.borrow_container.winfo_children():
            w.destroy()
        self.borrow_checkboxes.clear()
        groups = self.manager.get_available_devices_grouped()
        for grp_name, devices in groups.items():
            group_frame = ctk.CTkFrame(self.borrow_container, corner_radius=8, border_width=1)
            group_frame.pack(fill="x", padx=5, pady=5)
            title_frame = ctk.CTkFrame(group_frame, fg_color="transparent")
            title_frame.pack(fill="x")
            is_open = BooleanVar(value=True)
            btn_toggle = ctk.CTkButton(title_frame, text="▼", width=30,
                                    command=lambda f=group_frame, var=is_open: self.toggle_group(f, var))
            btn_toggle.pack(side="left", padx=5)
            ctk.CTkLabel(title_frame, text=grp_name, font=("Arial", 14, "bold")).pack(side="left")
            items_frame = ctk.CTkFrame(group_frame, fg_color="transparent")
            items_frame.pack(fill="x", padx=30, pady=5)
            group_frame.items_frame = items_frame
            group_frame.is_open = is_open
            for dev_id, asset, name, desc in devices:
                text = f"{asset} - {name}"
                if desc:
                    text += f" ({desc})"
                var = BooleanVar()
                chk = ctk.CTkCheckBox(items_frame, text=text, variable=var)
                chk.pack(anchor="w", padx=5, pady=2)
                self.borrow_checkboxes[dev_id] = var

    def toggle_group(self, group_frame, is_open):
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

    def borrow_selected(self):
        selected_ids = [dev_id for dev_id, var in self.borrow_checkboxes.items() if var.get()]
        if not selected_ids:
            messagebox.showwarning("Chú ý", "Chưa chọn thiết bị nào")
            return
        borrower = self.entry_borrower.get().strip()
        dest = self.entry_dest.get().strip()
        if not borrower or not dest:
            messagebox.showerror("Lỗi", "Nhập người mượn và công trình")
            return
        notes = self.entry_notes.get().strip()
        try:
            slip_id = self.manager.create_borrow_slip_with_items(borrower, dest, notes, selected_ids)
            messagebox.showinfo("Thành công", f"Đã tạo phiếu mượn với {len(selected_ids)} thiết bị.\nMã phiếu: PM{slip_id}")
            self.entry_borrower.delete(0, 'end')
            self.entry_dest.delete(0, 'end')
            self.entry_notes.delete(0, 'end')
            self.load_available_devices()
        except Exception as e:
            messagebox.showerror("Lỗi", str(e))

    # ========== TAB TRẢ (2 cột) ==========
    def setup_return_tab(self):
        return_tab = self.tabview.tab("📤 TRẢ")

        search_frame = ctk.CTkFrame(return_tab)
        search_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(search_frame, text="Tìm phiếu (mã, người mượn, ngày mượn):").pack(side="left", padx=5)
        self.return_search_var = StringVar()
        self.return_search_entry = ctk.CTkEntry(search_frame, textvariable=self.return_search_var, width=250)
        self.return_search_entry.pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="🔍 Tìm", command=self.load_slip_list).pack(side="left", padx=5)

        main_paned = ctk.CTkFrame(return_tab)
        main_paned.pack(fill="both", expand=True, padx=15, pady=10)
        main_paned.grid_columnconfigure(0, weight=1)
        main_paned.grid_columnconfigure(1, weight=2)
        main_paned.grid_rowconfigure(0, weight=1)

        left_frame = ctk.CTkFrame(main_paned, corner_radius=8)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0,5))
        ctk.CTkLabel(left_frame, text="📋 Danh sách phiếu đang mở", font=("Arial",14,"bold")).pack(pady=5)
        self.selected_slip_label = ctk.CTkLabel(left_frame, text="Chưa chọn phiếu", font=("Arial",10), text_color="gray")
        self.selected_slip_label.pack(pady=2)
        self.slip_listbox = tk.Listbox(left_frame, bg="#2b2b2b", fg="white", selectbackground="#1f538d",
                                    font=("Arial",11), height=12, exportselection=False)
        self.slip_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        self.slip_listbox.bind('<<ListboxSelect>>', self.on_slip_selected)

        right_frame = ctk.CTkFrame(main_paned, corner_radius=8)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(5,0))
        ctk.CTkLabel(right_frame, text="🔧 Thiết bị chưa trả", font=("Arial",14,"bold")).pack(pady=5)
        self.device_return_container = ctk.CTkScrollableFrame(right_frame, label_text="")
        self.device_return_container.pack(fill="both", expand=True, padx=5, pady=5)

        btn_frame = ctk.CTkFrame(return_tab)
        btn_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkButton(btn_frame, text="✅ Trả các thiết bị đã chọn", command=self.return_selected_devices).pack(side="left", padx=5)

        self.current_slip_id = None
        self.slip_list_data = []
        self.device_return_vars = {}

        self.load_slip_list()

    def load_slip_list(self):
        self.slip_listbox.delete(0, tk.END)
        self.slip_list_data.clear()
        keyword = self.return_search_var.get().strip()
        slips = self.manager.search_open_slips(keyword)
        for s in slips:
            slip_id, code, borrower, bdate = s
            display = f"{code} | {borrower} | {bdate if bdate else 'không rõ'}"
            self.slip_listbox.insert(tk.END, display)
            self.slip_list_data.append((slip_id, display))
        self.clear_device_list()
        self.current_slip_id = None
        self.selected_slip_label.configure(text="Chưa chọn phiếu", text_color="gray")

    def clear_device_list(self):
        for w in self.device_return_container.winfo_children():
            w.destroy()
        self.device_return_vars.clear()

    def on_slip_selected(self, event):
        selection = self.slip_listbox.curselection()
        if not selection:
            return
        idx = selection[0]
        slip_id, display = self.slip_list_data[idx]
        self.current_slip_id = slip_id
        self.selected_slip_label.configure(text=f"Đã chọn: {display}", text_color="lightgreen")
        self.show_unreturned_devices(slip_id)

    def show_unreturned_devices(self, slip_id):
        self.clear_device_list()
        items = self.manager.get_unreturned_items(slip_id)
        if not items:
            lbl = ctk.CTkLabel(self.device_return_container, text="Phiếu này đã trả hết thiết bị.", font=("Arial",12))
            lbl.pack(pady=10)
            return
        for dev in items:
            dev_id, asset_code, name, out_time = dev
            text = f"{asset_code} - {name} (mượn lúc {out_time})"
            var = BooleanVar()
            chk = ctk.CTkCheckBox(self.device_return_container, text=text, variable=var, font=("Arial",12))
            chk.pack(anchor="w", padx=5, pady=2)
            self.device_return_vars[dev_id] = var

    def return_selected_devices(self):
        if self.current_slip_id is None:
            messagebox.showwarning("Chú ý", "Bạn chưa chọn phiếu nào. Hãy click vào một phiếu trong danh sách bên trái.")
            return
        selected_ids = [dev_id for dev_id, var in self.device_return_vars.items() if var.get()]
        if not selected_ids:
            messagebox.showwarning("Chú ý", "Chọn ít nhất một thiết bị để trả")
            return
        if messagebox.askyesno("Xác nhận", f"Trả {len(selected_ids)} thiết bị?"):
            self.manager.return_devices(self.current_slip_id, selected_ids)
            messagebox.showinfo("Thành công", "Đã trả thiết bị")
            self.load_slip_list()