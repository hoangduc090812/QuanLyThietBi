import customtkinter as ctk
from tkinter import messagebox

class LoginFrame(ctk.CTkFrame):
    def __init__(self, master, controller, manager):
        super().__init__(master)
        self.controller = controller
        self.manager = manager
        self.frame = ctk.CTkFrame(self, corner_radius=15)
        self.frame.pack(expand=True, fill="both", padx=40, pady=40)
        ctk.CTkLabel(self.frame, text="ĐĂNG NHẬP ADMIN", font=("Arial",24,"bold")).pack(pady=(20,30))
        ctk.CTkLabel(self.frame, text="Tên đăng nhập:").pack(anchor="w", padx=20)
        self.entry_user = ctk.CTkEntry(self.frame, width=250, placeholder_text="admin")
        self.entry_user.pack(pady=(5,15), padx=20)
        ctk.CTkLabel(self.frame, text="Mật khẩu:").pack(anchor="w", padx=20)
        self.entry_pass = ctk.CTkEntry(self.frame, width=250, show="*", placeholder_text="•••••••")
        self.entry_pass.pack(pady=(5,20), padx=20)
        btn_frame = ctk.CTkFrame(self.frame, fg_color="transparent")
        btn_frame.pack(pady=10)
        self.btn_login = ctk.CTkButton(btn_frame, text="Đăng nhập", width=120, height=40, command=self.check_login)
        self.btn_login.pack(side="left", padx=10)
        self.btn_back = ctk.CTkButton(btn_frame, text="⬅ Quay lại", width=120, height=40, fg_color="gray", command=self.go_back)
        self.btn_back.pack(side="left", padx=10)
        self.bind('<Return>', lambda e: self.check_login())
        self.clear_entries()
    
    def clear_entries(self):
        self.entry_user.delete(0, 'end')
        self.entry_pass.delete(0, 'end')
        self.entry_user.focus()
    
    def check_login(self):
        user = self.entry_user.get().strip()
        pwd = self.entry_pass.get()
        role = self.manager.login(user, pwd)
        if role == 'admin':
            self.controller.show_frame("MainFrame")
        else:
            messagebox.showerror("Lỗi", "Sai tên/mật khẩu hoặc không phải admin")
    
    def go_back(self):
        self.clear_entries()
        self.controller.show_frame("RoleFrame")