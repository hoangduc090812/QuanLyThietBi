import sqlite3
import hashlib

class Database:
    def __init__(self, db_name='device_manager.db'):
        self.conn = sqlite3.connect(db_name)
        #Nó trả về một đối tượng kết nối (connection)- > quản lý kết nối đến file database. Dùng để commit, rollback, đóng kết nối.
        self.cursor = self.conn.cursor() 
        #là phương thức của đối tượng kết nối, trả về một đối tượng con trỏ (cursor).
        # dùng để thực thi các câu lệnh SQL và lấy kết quả. Bạn gửi câu lệnh qua cursor.
        self.create_tables()
    
    def create_tables(self):
        # users
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'staff',
                full_name TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        # device_groups
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS device_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        ''')
        # devices
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                group_id INTEGER,
                status TEXT DEFAULT 'available',
                description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES device_groups(id) ON DELETE SET NULL
            )
        ''')
        # borrow_slips
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS borrow_slips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slip_code TEXT UNIQUE NOT NULL,
                borrower_name TEXT NOT NULL,
                destination TEXT NOT NULL,
                status TEXT DEFAULT 'OPEN',
                notes_borrow TEXT,
                notes_return TEXT,
                created_at TEXT NOT NULL,
                borrow_at TEXT,
                return_at TEXT,
                is_deleted INTEGER DEFAULT 0,
                created_by INTEGER
            )
        ''')
        # borrow_items
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS borrow_items (
                slip_id INTEGER,
                device_id INTEGER,
                scanned_out_at TEXT,
                scanned_in_at TEXT,
                return_status TEXT DEFAULT 'pending',
                PRIMARY KEY (slip_id, device_id),
                FOREIGN KEY (slip_id) REFERENCES borrow_slips(id) ON DELETE CASCADE,
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE SET NULL
            )
        ''')
        # audit_logs
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                operator TEXT NOT NULL,
                action TEXT NOT NULL,
                target_type TEXT,
                target_id TEXT,
                details TEXT
            )
        ''')
        self.conn.commit()
        self._create_default_admin()
    
    def _create_default_admin(self):
        self.cursor.execute("SELECT * FROM users WHERE username='admin'")
        #Kiểm tra trong bảng users xem đã có dòng nào với tên đăng nhập admin chưa.
        if not self.cursor.fetchone():
            #fetchone() trả về dòng đầu tiên của kết quả truy vấn. Nếu không có dòng nào (nghĩa là chưa có admin), điều kiện đúng.
            hashed = hashlib.sha256('admin123'.encode()).hexdigest()
            self.cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'admin')", ('admin', hashed))
            self.conn.commit()
    
    def execute(self, sql, params=()):
        self.cursor.execute(sql, params)
        self.conn.commit()
    
    def query(self, sql, params=()):
        self.cursor.execute(sql, params)
        return self.cursor.fetchall()
    
    def close(self):
        self.conn.close()