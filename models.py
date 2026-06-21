import datetime
import hashlib
from database import Database

class DeviceManager:
    def __init__(self):
        self.db = Database()
        self.current_user = None
        self.current_user_id = None
    
    def login(self, username, password):
        hashed = hashlib.sha256(password.encode()).hexdigest()
        user = self.db.query("SELECT id, username, role FROM users WHERE username=? AND password_hash=?", (username, hashed))
        if user:
            self.current_user = user[0][1]
            self.current_user_id = user[0][0]
            self._log_activity('LOGIN', 'user', str(user[0][0]), f"Đăng nhập với role {user[0][2]}")
            return user[0][2]
        return None
    
    def get_groups(self):
        return self.db.query("SELECT id, name FROM device_groups ORDER BY name")
    
    # ---------- Device CRUD ----------
    def add_device(self, asset_code, name, group_id, status, description=''):
        exist = self.db.query("SELECT id FROM devices WHERE asset_code=?", (asset_code,))
        if exist:
            raise Exception("Mã tài sản đã tồn tại!")
        self.db.execute("INSERT INTO devices (asset_code, name, group_id, status, description) VALUES (?,?,?,?,?)",
                        (asset_code, name, group_id, status, description))
        device_id = self.db.cursor.lastrowid
        self._log_activity('CREATE_DEVICE', 'device', str(device_id), f"Thêm thiết bị {asset_code}")
        return device_id
    
    def update_device(self, device_id, asset_code, name, group_id, status, description=''):
        exist = self.db.query("SELECT id FROM devices WHERE asset_code=? AND id!=?", (asset_code, device_id))
        if exist:
            raise Exception("Mã tài sản đã tồn tại!")
        self.db.execute("UPDATE devices SET asset_code=?, name=?, group_id=?, status=?, description=?, created_at=? WHERE id=?",
                        (asset_code, name, group_id, status, description, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), device_id))
        self._log_activity('UPDATE_DEVICE', 'device', str(device_id), f"Sửa thiết bị {device_id}")
    
    def delete_device(self, device_id):
        borrowed = self.db.query("SELECT * FROM borrow_items WHERE device_id=? AND return_status='pending'", (device_id,))
        if borrowed:
            self.db.execute("DELETE FROM devices WHERE id=?", (device_id,))
            self._log_activity('DELETE_DEVICE', 'device', str(device_id), "Xóa thiết bị (đang mượn)")
        else:
            self.db.execute("DELETE FROM devices WHERE id=?", (device_id,))
            self._log_activity('DELETE_DEVICE', 'device', str(device_id), "Xóa thiết bị")
        return True
    
    def get_devices(self, search=''):
        if search:
            like = f'%{search}%'
            sql = "SELECT d.id, d.asset_code, d.name, g.name as group_name, d.status, d.description FROM devices d LEFT JOIN device_groups g ON d.group_id=g.id WHERE d.asset_code LIKE ? OR d.name LIKE ? ORDER BY d.id"
            return self.db.query(sql, (like, like))
        else:
            sql = "SELECT d.id, d.asset_code, d.name, g.name as group_name, d.status, d.description FROM devices d LEFT JOIN device_groups g ON d.group_id=g.id ORDER BY d.id"
            return self.db.query(sql)
    
    # ---------- Borrow slip management (admin) ----------
    def get_borrow_slips(self, search='', from_date='', to_date=''):
        conditions = ["is_deleted = 0"]
        params = []
        if search:
            conditions.append("(slip_code LIKE ? OR borrower_name LIKE ?)")
            like = f'%{search}%'
            params.extend([like, like])
        if from_date:
            conditions.append("date(borrow_at) >= ?")
            params.append(from_date)
        if to_date:
            conditions.append("date(borrow_at) <= ?")
            params.append(to_date)
        where_clause = " AND ".join(conditions)
        sql = f"SELECT id, slip_code, borrower_name, destination, status, borrow_at FROM borrow_slips WHERE {where_clause} ORDER BY borrow_at DESC"
        return self.db.query(sql, params)
    
    def update_borrow_slip(self, slip_id, borrower_name, destination, status):
        self.db.execute("UPDATE borrow_slips SET borrower_name=?, destination=?, status=?, borrow_at=? WHERE id=?",
                        (borrower_name, destination, status, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), slip_id))
        self._log_activity('UPDATE_SLIP', 'borrow_slip', str(slip_id), f"Sửa phiếu {slip_id}")
    
    def soft_delete_borrow_slip(self, slip_id):
        self.db.execute("UPDATE borrow_slips SET is_deleted=1, status='DELETED' WHERE id=?", (slip_id,))
        self._log_activity('DELETE_SLIP', 'borrow_slip', str(slip_id), f"Xóa mềm phiếu {slip_id}")
    
    def get_borrow_slip(self, slip_id):
        res = self.db.query("SELECT id, slip_code, borrower_name, destination, status, notes_borrow, notes_return, created_at, borrow_at FROM borrow_slips WHERE id=?", (slip_id,))
        return res[0] if res else None
    
    # ---------- Staff functions ----------
    def get_available_devices_grouped(self):
        rows = self.db.query("""
            SELECT d.id, d.asset_code, d.name, d.description, g.name as group_name
            FROM devices d LEFT JOIN device_groups g ON d.group_id=g.id
            WHERE d.status = 'available'
            ORDER BY g.name, d.name
        """)
        groups = {}
        for r in rows:
            group_name = r[4] if r[4] else "Chưa phân nhóm"
            groups.setdefault(group_name, []).append((r[0], r[1], r[2], r[3]))
        return groups
    
    def search_open_slips(self, keyword=''):
        like = f'%{keyword}%'
        return self.db.query("""
            SELECT id, slip_code, borrower_name, borrow_at
            FROM borrow_slips
            WHERE status = 'OPEN' AND is_deleted = 0
            AND (slip_code LIKE ? OR borrower_name LIKE ? OR date(borrow_at) LIKE ?)
            ORDER BY borrow_at DESC
        """, (like, like, like))
    
    def get_unreturned_items(self, slip_id):
        return self.db.query("""
            SELECT d.id, d.asset_code, d.name, bi.scanned_out_at
            FROM borrow_items bi
            JOIN devices d ON bi.device_id = d.id
            WHERE bi.slip_id = ? AND bi.scanned_in_at IS NULL
        """, (slip_id,))
    
    def return_devices(self, slip_id, device_ids):
        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        for dev_id in device_ids:
            self.db.execute("UPDATE borrow_items SET scanned_in_at=?, return_status='returned' WHERE slip_id=? AND device_id=?", (now, slip_id, dev_id))
            self.db.execute("UPDATE devices SET status='available' WHERE id=?", (dev_id,))
            self._log_activity('RETURN_DEVICE', 'device', str(dev_id), f"Trả thiết bị trong phiếu {slip_id}")
        remaining = self.db.query("SELECT COUNT(*) FROM borrow_items WHERE slip_id=? AND scanned_in_at IS NULL", (slip_id,))[0][0]
        if remaining == 0:
            self.db.execute("UPDATE borrow_slips SET status='CLOSE', return_at=? WHERE id=?", (now, slip_id))
            self._log_activity('CLOSE_SLIP', 'borrow_slip', str(slip_id), "Đóng phiếu (đã trả hết)")
    
    def reopen_devices(self, slip_id, device_ids):
        """Admin mở lại mượn cho các thiết bị đã trả"""
        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        for dev_id in device_ids:
            # Kiểm tra thiết bị đã trả chưa
            check = self.db.query("SELECT scanned_in_at FROM borrow_items WHERE slip_id=? AND device_id=?", (slip_id, dev_id))
            if not check or check[0][0] is None:
                continue
            self.db.execute("""
                UPDATE borrow_items 
                SET scanned_in_at = NULL, return_status = 'pending'
                WHERE slip_id = ? AND device_id = ?
            """, (slip_id, dev_id))
            self.db.execute("UPDATE devices SET status = 'borrowed' WHERE id = ?", (dev_id,))
            self._log_activity('REOPEN_DEVICE', 'device', str(dev_id), f"Admin mở lại mượn thiết bị {dev_id} trong phiếu {slip_id}")
        # Nếu phiếu đang CLOSE thì mở lại thành OPEN
        slip_status = self.db.query("SELECT status FROM borrow_slips WHERE id=?", (slip_id,))[0][0]
        if slip_status == 'CLOSE':
            self.db.execute("UPDATE borrow_slips SET status = 'OPEN', return_at = NULL WHERE id = ?", (slip_id,))
            self._log_activity('REOPEN_SLIP', 'borrow_slip', str(slip_id), "Admin mở lại phiếu (do có thiết bị được mở lại mượn)")
    
    def create_borrow_slip_with_items(self, borrower_name, destination, notes, device_ids):
        slip_code = f"PM{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.db.execute("""
            INSERT INTO borrow_slips (slip_code, borrower_name, destination, status, notes_borrow, created_at, borrow_at, created_by)
            VALUES (?, ?, ?, 'OPEN', ?, ?, ?, ?)
        """, (slip_code, borrower_name, destination, notes, now, now, self.current_user_id))
        slip_id = self.db.cursor.lastrowid
        for dev_id in device_ids:
            self.db.execute("INSERT INTO borrow_items (slip_id, device_id, scanned_out_at, return_status) VALUES (?, ?, ?, 'pending')", (slip_id, dev_id, now))
            self.db.execute("UPDATE devices SET status='borrowed' WHERE id=?", (dev_id,))
        self._log_activity('CREATE_SLIP', 'borrow_slip', str(slip_id), f"Tạo phiếu {slip_code} với {len(device_ids)} thiết bị")
        return slip_id
    
    # ---------- Audit log ----------
    def _log_activity(self, action, target_type, target_id, details):
        operator = self.current_user if self.current_user else "staff (no login)"
        self.db.execute("INSERT INTO audit_logs (operator, action, target_type, target_id, details) VALUES (?,?,?,?,?)",
                        (operator, action, target_type, target_id, details))
    
    def get_audit_logs(self, limit=500):
        return self.db.query("SELECT timestamp, operator, action, target_type, target_id, details FROM audit_logs ORDER BY timestamp DESC LIMIT ?", (limit,))
    
    def close(self):
        self.db.close()