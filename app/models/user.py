# ============================================================
# APP/MODELS/USER.PY — Quản lý bảng users trong MySQL
# ============================================================
# File này quản lý việc tạo tài khoản, kiểm tra đăng nhập,
# và CRUD hồ sơ cá nhân (avatar, phone, bio).
# Mật khẩu được MÃ HÓA trước khi lưu (không lưu mật khẩu gốc).
# ============================================================

import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash
from app.config import DB_CONFIG

def get_connection():
    """Tạo kết nối MySQL."""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"❌ Lỗi kết nối MySQL: {e}")
        return None

# ── Tạo bảng users ─────────────────────────────────────────

def create_users_table():
    """Tạo bảng users nếu chưa tồn tại."""

    connection = get_connection()
    if not connection:
        return

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) NOT NULL UNIQUE,
            email VARCHAR(200) NOT NULL UNIQUE,
            password_hash VARCHAR(500) NOT NULL,
            phone VARCHAR(20) DEFAULT NULL,
            avatar VARCHAR(500) DEFAULT NULL,
            bio TEXT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Thêm cột mới nếu bảng đã tồn tại nhưng chưa có cột
    for col, definition in [
        ("phone", "VARCHAR(20) DEFAULT NULL"),
        ("avatar", "VARCHAR(500) DEFAULT NULL"),
        ("bio", "TEXT DEFAULT NULL"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {definition}")
            print(f"  ✅ Đã thêm cột '{col}' vào bảng users.")
        except Error:
            pass  # Cột đã tồn tại → bỏ qua

    connection.commit()
    cursor.close()
    connection.close()
    print("✅ Đã tạo bảng 'users' thành công!")

# ── Đăng ký (Tạo user mới) ─────────────────────────────────

def register_user(username, email, password):
    """
    Tạo tài khoản mới.

    Tham số:
        username (str): Tên đăng nhập
        email (str): Email
        password (str): Mật khẩu GỐC (sẽ được mã hóa trước khi lưu)

    Trả về:
        dict: {"success": True/False, "message": "..."}
    """

    connection = get_connection()
    if not connection:
        return {"success": False, "message": "Lỗi kết nối database"}

    cursor = connection.cursor()
    # Mã hóa mật khẩu trước khi lưu
    hashed = generate_password_hash(password)
    try:
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
            (username, email, hashed)
        )
        connection.commit()
        return {"success": True, "message": "Đăng ký thành công!"}

    except Error as e:
        if "Duplicate entry" in str(e):
            return {"success": False, "message": "Username hoặc Email đã tồn tại!"}
        return {"success": False, "message": f"Lỗi: {e}"}

    finally:
        cursor.close()
        connection.close()

# ── Đăng nhập (Kiểm tra tài khoản) ─────────────────────────

def login_user(username, password):
    """
    Kiểm tra đăng nhập.
    Trả về dict user bao gồm avatar, phone, bio.
    """

    connection = get_connection()
    if not connection:
        return {"success": False, "message": "Lỗi kết nối database"}

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM users WHERE username = %s",
            (username,)
        )
        user = cursor.fetchone()
        if not user:
            return {"success": False, "message": "Tên đăng nhập không tồn tại!"}
        if not check_password_hash(user["password_hash"], password):
            return {"success": False, "message": "Mật khẩu không đúng!"}
        return {
            "success": True,
            "message": "Đăng nhập thành công!",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "phone": user.get("phone", ""),
                "avatar": user.get("avatar", ""),
                "bio": user.get("bio", ""),
            }
        }

    except Error as e:
        return {"success": False, "message": f"Lỗi: {e}"}

    finally:
        cursor.close()
        connection.close()

# ── Lấy thông tin user theo ID ─────────────────────────────

def get_user_by_id(user_id):
    """Trả về dict đầy đủ thông tin user."""
    connection = get_connection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, username, email, phone, avatar, bio, created_at FROM users WHERE id = %s", (user_id,))
        return cursor.fetchone()
    except Error as e:
        print(f"❌ Lỗi lấy user: {e}")
        return None
    finally:
        cursor.close()
        connection.close()

# ── Cập nhật hồ sơ cá nhân ────────────────────────────────

def update_user_profile(user_id, data_dict):
    """
    Cập nhật username, email, phone, bio.
    Trả về {"success": True/False, "message": "..."}
    """
    connection = get_connection()
    if not connection:
        return {"success": False, "message": "Lỗi kết nối database"}
    cursor = connection.cursor()
    try:
        cursor.execute("""
            UPDATE users
            SET username = %s, email = %s, phone = %s, bio = %s
            WHERE id = %s
        """, (
            data_dict.get("username"),
            data_dict.get("email"),
            data_dict.get("phone", ""),
            data_dict.get("bio", ""),
            user_id
        ))
        connection.commit()
        return {"success": True, "message": "Cập nhật hồ sơ thành công!"}
    except Error as e:
        if "Duplicate entry" in str(e):
            return {"success": False, "message": "Username hoặc Email đã tồn tại!"}
        return {"success": False, "message": f"Lỗi: {e}"}
    finally:
        cursor.close()
        connection.close()

# ── Cập nhật avatar ────────────────────────────────────────

def update_user_avatar(user_id, avatar_path):
    """Cập nhật đường dẫn ảnh đại diện."""
    connection = get_connection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("UPDATE users SET avatar = %s WHERE id = %s", (avatar_path, user_id))
        connection.commit()
        return True
    except Error as e:
        print(f"❌ Lỗi cập nhật avatar: {e}")
        return False
    finally:
        cursor.close()
        connection.close()

# ── Đổi mật khẩu ──────────────────────────────────────────

def change_password(user_id, old_password, new_password):
    """
    Kiểm tra mật khẩu cũ, nếu đúng thì đổi sang mật khẩu mới.
    """
    connection = get_connection()
    if not connection:
        return {"success": False, "message": "Lỗi kết nối database"}
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT password_hash FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        if not user:
            return {"success": False, "message": "User không tồn tại!"}
        if not check_password_hash(user["password_hash"], old_password):
            return {"success": False, "message": "Mật khẩu cũ không đúng!"}
        new_hash = generate_password_hash(new_password)
        cursor.execute("UPDATE users SET password_hash = %s WHERE id = %s", (new_hash, user_id))
        connection.commit()
        return {"success": True, "message": "Đổi mật khẩu thành công!"}
    except Error as e:
        return {"success": False, "message": f"Lỗi: {e}"}
    finally:
        cursor.close()
        connection.close()
