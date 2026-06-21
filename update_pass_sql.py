import hashlib
import sqlite3

# Kết nối database
conn = sqlite3.connect('device_manager.db')
cursor = conn.cursor()

# Mật khẩu mới (sửa lại nếu muốn)
new_password = "12345"
hashed = hashlib.sha256(new_password.encode()).hexdigest()

# Cập nhật
cursor.execute("UPDATE users SET password_hash = ? WHERE username = 'admin'", (hashed,))
conn.commit()
conn.close()

print("Đã cập nhật mật khẩu admin thành:", new_password)