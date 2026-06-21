import customtkinter as ctk
from models import DeviceManager
from gui_login import LoginFrame
from gui_main import MainFrame
from gui_user import UserFrame

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Quản lý Thiết bị")
        self.geometry("1200x700")
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.manager = DeviceManager()
        self.frames = {}

        # Màn hình chọn role
        self.role_frame = ctk.CTkFrame(self.container)
        self.role_frame.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(self.role_frame, text="CHỌN CHẾ ĐỘ", font=("Arial",28,"bold")).pack(pady=(50,30))
        ctk.CTkButton(self.role_frame, text="👨‍💼 ADMIN", width=200, height=50, command=self.select_admin).pack(pady=20)
        ctk.CTkButton(self.role_frame, text="👤 NHÂN VIÊN (Mượn/Trả)", width=200, height=50, command=self.select_user).pack(pady=20)

        # Các frame chức năng
        self.frames["LoginFrame"] = LoginFrame(self.container, self, self.manager)
        self.frames["MainFrame"] = MainFrame(self.container, self, self.manager)
        self.frames["UserFrame"] = UserFrame(self.container, self, self.manager)
        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("RoleFrame")

    def show_frame(self, name):
        if name == "RoleFrame":
            self.role_frame.tkraise()
        else:
            self.frames[name].tkraise()

    def select_admin(self):
        self.show_frame("LoginFrame")

    def select_user(self):
        self.show_frame("UserFrame")

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = App()
    app.mainloop()