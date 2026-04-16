# ============================================================
# APP/MODELS/ARTICLE.PY — Quản lý bảng articles trong MySQL
# ============================================================
# File này là "kho hàng" — CHỈPFILE này nói chuyện trực tiếp với MySQL.
# Các file khác muốn lưu/lấy dữ liệu phải gọi qua các hàm ở đây.
# ============================================================

import mysql.connector
from mysql.connector import Error
from app.config import DB_CONFIG
# ── Hàm kết nối Database ──────────────────────────────────

def get_connection():
    """
    Tạo kết nối tới MySQL database.
    Trả về: connection object hoặc None nếu lỗi.
    """
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"❌ Lỗi kết nối MySQL: {e}")
        return None
# ── Tạo bảng ──────────────────────────────────────────────

def create_tables():
    """Tạo bảng articles nếu chưa tồn tại."""

    connection = get_connection()
    if not connection:
        return

    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(500) NOT NULL,
            source VARCHAR(200),
            url VARCHAR(1000),
            description TEXT,
            summary_vi TEXT,
            topic VARCHAR(100),
            hot_score INT DEFAULT 0,
            comments_count INT DEFAULT 0,
            click_count INT DEFAULT 0,
            ai_impact INT DEFAULT 0,
            image_url VARCHAR(1000),
            source_type VARCHAR(50) DEFAULT 'newsapi',
            published_at DATETIME,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Thêm cột mới nếu bảng đã tồn tại từ trước
    for col, definition in [
        ("click_count", "INT DEFAULT 0"),
        ("ai_impact", "INT DEFAULT 0"),
        ("image_url", "VARCHAR(1000)"),
        ("source_type", "VARCHAR(50) DEFAULT 'newsapi'"),
        ("stars_today", "INT DEFAULT 0"),
        ("trending_score", "INT DEFAULT 0"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE articles ADD COLUMN {col} {definition}")
            print(f"  ✅ Đã thêm cột '{col}' vào bảng articles.")
        except Error:
            pass
        # ── Bảng favorites (Yêu thích) ────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            article_id INT NOT NULL,
            article_title VARCHAR(500),
            article_url VARCHAR(1000),
            article_summary TEXT,
            article_image VARCHAR(1000),
            saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_fav (user_id, article_id)
        )
    """)

    # ── Bảng pinned (Ghim) ────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pinned (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            article_id INT NOT NULL,
            pinned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_pin (user_id, article_id)
        )
    """)
        # ── Bảng chat_messages ────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            article_id INT NOT NULL,
            role ENUM('user', 'assistant') NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_chat (user_id, article_id)
        )
    """)
        # ── Bảng user_api_keys ────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_api_keys (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL UNIQUE,
            groq_key VARCHAR(500),
            newsapi_key VARCHAR(500),
            reddit_client_id VARCHAR(500),
            reddit_client_secret VARCHAR(500),
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    """)

    # ── Bảng user_news_settings ────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_news_settings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL UNIQUE,
            github_limit INT DEFAULT 10,
            newsapi_limit INT DEFAULT 50,
            arxiv_limit INT DEFAULT 10,
            gnews_limit INT DEFAULT 20,
            scan_hour INT DEFAULT 7,
            scan_minute INT DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    """)

    # Đảm bảo có cột gnews_limit/bing_limit nếu bảng đã tồn tại từ trước
    try:
        cursor.execute("ALTER TABLE user_news_settings ADD COLUMN gnews_limit INT DEFAULT 20 AFTER arxiv_limit")
        print("  ✅ Đã thêm cột 'gnews_limit' vào bảng user_news_settings.")
    except Error:
        pass
        
    try:
        cursor.execute("ALTER TABLE user_news_settings ADD COLUMN bing_limit INT DEFAULT 20 AFTER gnews_limit")
        print("  ✅ Đã thêm cột 'bing_limit' vào bảng user_news_settings.")
    except Error:
        pass

    # ── Bảng user_keywords ─────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_keywords (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            keyword VARCHAR(200) NOT NULL,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uk_user_keyword (user_id, keyword)
        )
    """)

    # Đảm bảo có cột is_active nếu bảng đã tồn tại từ trước
    try:
        cursor.execute("ALTER TABLE user_keywords ADD COLUMN is_active BOOLEAN DEFAULT TRUE")
        print("  ✅ Đã cập nhật cột 'is_active' cho bảng user_keywords.")
    except Error:
        pass

    connection.commit()
    cursor.close()
    connection.close()
    print("✅ Đã tạo/cập nhật tất cả bảng thành công!")
    # ── Lưu bài viết ──────────────────────────────────────────

def save_article(article):
    """Lưu 1 bài viết vào database."""

    connection = get_connection()
    if not connection:
        return

    cursor = connection.cursor()

    sql = """
        INSERT INTO articles (title, source, url, description, summary_vi, topic, hot_score, comments_count, ai_impact, image_url, source_type, published_at, stars_today, trending_score)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (
        article.get("title"),
        article.get("source"),
        article.get("url"),
        article.get("description"),
        article.get("summary_vi"),
        article.get("topic"),
        article.get("hot_score", 0),
        article.get("comments_count", 0),
        article.get("ai_impact", 5),
        article.get("image_url", ""),
        article.get("source_type", "newsapi"),
        article.get("published_at"),
        article.get("stars_today", 0),
        article.get("trending_score", 0),
    )
    try:
        cursor.execute(sql, values)
        connection.commit()
    except Error as e:
        print(f"❌ Lỗi lưu bài: {e}")
    finally:
        cursor.close()
        connection.close()

def update_article_scores(url, stars_today, trending_score):
    """Cập nhật stars_today và trending_score cho bài đã tồn tại."""
    connection = get_connection()
    if not connection:
        return
    cursor = connection.cursor()
    try:
        cursor.execute("""
            UPDATE articles SET stars_today = %s, trending_score = %s WHERE url = %s
        """, (stars_today, trending_score, url))
        connection.commit()
    except Error as e:
        print(f"❌ Lỗi update score: {e}")
    finally:
        cursor.close()
        connection.close()

    # ── Lấy tất cả bài viết ───────────────────────────────────

def get_all_articles(topic=None, period=None, source=None):
    """
    Lấy tất cả bài viết, sắp xếp theo click_count giảm dần.
    
    Tham số:
        topic (str): Lọc theo chủ đề (tùy chọn)
        period (str): Lọc theo thời gian — "today", "week", "month" (tùy chọn)
        source (str): Lọc theo nguồn — "newsapi", "github", "arxiv" (tùy chọn)
    """

    connection = get_connection()
    if not connection:
        return []

    cursor = connection.cursor(dictionary=True)

    # Xây dựng câu lệnh SQL linh hoạt
    sql = "SELECT * FROM articles WHERE 1=1"
    params = []
    # Lọc theo chủ đề
    if topic:
        sql += " AND topic = %s"
        params.append(topic)

    # Lọc theo nguồn
    if source:
        sql += " AND source_type = %s"
        params.append(source)

    # Lọc theo thời gian
    if period == "today":
        sql += " AND DATE(published_at) = CURDATE()"
    elif period == "week":
        sql += " AND published_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)"
    elif period == "month":
        sql += " AND published_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)"
    sql += " ORDER BY trending_score DESC, created_at DESC"

    try:
        cursor.execute(sql, params)
        articles = cursor.fetchall()
        return articles
    except Error as e:
        print(f"❌ Lỗi đọc DB: {e}")
        return []
    finally:
        cursor.close()
        connection.close()


# ── Lấy 1 bài theo ID ─────────────────────────────────────

def get_article_by_id(article_id):
    """Lấy 1 bài viết theo ID."""

    connection = get_connection()
    if not connection:
        return None

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM articles WHERE id = %s", (article_id,))
        return cursor.fetchone()
    except Error as e:
        print(f"❌ Lỗi: {e}")
        return None
    finally:
        cursor.close()
        connection.close()
# ── Thống kê ───────────────────────────────────────────────

def get_stats(source=None):
    """Thống kê số bài theo từng chủ đề (có thể lọc theo source)."""

    connection = get_connection()
    if not connection:
        return {}

    cursor = connection.cursor(dictionary=True)

    try:
        if source:
            cursor.execute("""
                SELECT topic, COUNT(*) as count, AVG(hot_score) as avg_score
                FROM articles
                WHERE source_type = %s
                GROUP BY topic
                ORDER BY count DESC
            """, (source,))
        else:
            cursor.execute("""
                SELECT topic, COUNT(*) as count, AVG(hot_score) as avg_score
                FROM articles
                GROUP BY topic
                ORDER BY count DESC
            """)
        stats = cursor.fetchall()
        total = sum(s["count"] for s in stats)
        return {"total_articles": total, "by_topic": stats}
    except Error as e:
        print(f"❌ Lỗi: {e}")
        return {}
    finally:
        cursor.close()
        connection.close()
# ── Kiểm tra bài đã tồn tại ───────────────────────────────

def article_exists(url):
    """Kiểm tra bài viết (theo URL) đã có trong DB chưa."""

    connection = get_connection()
    if not connection:
        return False

    cursor = connection.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM articles WHERE url = %s", (url,))
        count = cursor.fetchone()[0]
        return count > 0
    except Error as e:
        return False
    finally:
        cursor.close()
        connection.close()
# ── Tăng số click ──────────────────────────────────────────

def increment_click(article_id):
    """
    Tăng click_count lên 1 khi user click vào bài viết.
    Giống "Máy đếm khách" ở cửa siêu thị — mỗi lần có người đi qua, đếm +1.
    """

    connection = get_connection()
    if not connection:
        return

    cursor = connection.cursor()

    try:
        cursor.execute(
            "UPDATE articles SET click_count = click_count + 1 WHERE id = %s",
            (article_id,)
        )
        connection.commit()
    except Error as e:
        print(f"❌ Lỗi tăng click: {e}")
    finally:
        cursor.close()
        connection.close()
# ── Cập nhật Hot Score tổng hợp ────────────────────────────

def update_hot_score(article_id, hn_score=0, click_count=0, ai_impact=0):
    """
    Tính hot_score tổng hợp từ nhiều nguồn.

    Công thức: hot_score = (HN × 2) + (Click × 3) + (AI Impact × 10)

    Tại sao có "trọng số"?
    - HN × 2: Điểm cộng đồng bên ngoài (tham khảo)
    - Click × 3: User CỦA BẠN quan tâm (quan trọng hơn)
    - AI × 10: AI đánh giá bài này có tác động lớn (quan trọng nhất)
    """

    hot = (hn_score * 2) + (click_count * 3) + (ai_impact * 10)

    connection = get_connection()
    if not connection:
        return

    cursor = connection.cursor()

    try:
        cursor.execute(
            "UPDATE articles SET hot_score = %s WHERE id = %s",
            (hot, article_id)
        )
        connection.commit()
    except Error as e:
        print(f"❌ Lỗi cập nhật hot_score: {e}")
    finally:
        cursor.close()
        connection.close()
# ── Toggle Yêu thích ──────────────────────────────────────

def toggle_favorite(user_id, article_id):
    """
    Thêm hoặc bỏ yêu thích.
    - Nếu chưa yêu thích → thêm vào → trả về True
    - Nếu đã yêu thích → xóa đi → trả về False

    Giống nút "Like" trên Facebook — bấm lần 1 = like, bấm lần 2 = unlike.
    """
    connection = get_connection()
    if not connection:
        return False

    cursor = connection.cursor(dictionary=True)

    try:
        # Kiểm tra đã yêu thích chưa
        cursor.execute(
            "SELECT id FROM favorites WHERE user_id = %s AND article_id = %s",
            (user_id, article_id)
        )
        existing = cursor.fetchone()

        if existing:
            # Đã có → xóa đi (bỏ yêu thích)
            cursor.execute(
                "DELETE FROM favorites WHERE user_id = %s AND article_id = %s",
                (user_id, article_id)
            )
            connection.commit()
            return False  # Không còn yêu thích

        else:
            # Chưa có → lấy thông tin bài viết rồi lưu vào favorites
            article = get_article_by_id(article_id)
            if not article:
                return False

            cursor.execute("""
                INSERT INTO favorites (user_id, article_id, article_title, article_url, article_summary, article_image)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                user_id, article_id,
                article.get("title", ""),
                article.get("url", ""),
                article.get("summary_vi", ""),
                article.get("image_url", ""),
            ))
            connection.commit()
            return True  # Đã yêu thích

    except Error as e:
        print(f"❌ Lỗi toggle favorite: {e}")
        return False
    finally:
        cursor.close()
        connection.close()

# ── Toggle Ghim ───────────────────────────────────────────

def toggle_pin(user_id, article_id):
    """
    Ghim hoặc bỏ ghim bài viết.
    - Ghim → bài luôn lên đầu dashboard (bất kể hot score)
    - Bỏ ghim → bài trở lại thứ tự bình thường
    """
    connection = get_connection()
    if not connection:
        return False

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id FROM pinned WHERE user_id = %s AND article_id = %s",
            (user_id, article_id)
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                "DELETE FROM pinned WHERE user_id = %s AND article_id = %s",
                (user_id, article_id)
            )
            connection.commit()
            return False  # Đã bỏ ghim
        else:
            cursor.execute(
                "INSERT INTO pinned (user_id, article_id) VALUES (%s, %s)",
                (user_id, article_id)
            )
            connection.commit()
            return True  # Đã ghim
    except Error as e:
        print(f"❌ Lỗi toggle pin: {e}")
        return False
    finally:
        cursor.close()
        connection.close()

# ── Lấy danh sách ID bài đã yêu thích / ghim ─────────────

def get_user_favorites(user_id):
    """Trả về set các article_id mà user đã yêu thích."""
    connection = get_connection()
    if not connection:
        return set()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT article_id FROM favorites WHERE user_id = %s", (user_id,))
        return {row[0] for row in cursor.fetchall()}
    except Error:
        return set()
    finally:
        cursor.close()
        connection.close()

def get_user_pins(user_id):
    """Trả về set các article_id mà user đã ghim."""
    connection = get_connection()
    if not connection:
        return set()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT article_id FROM pinned WHERE user_id = %s", (user_id,))
        return {row[0] for row in cursor.fetchall()}
    except Error:
        return set()
    finally:
        cursor.close()
        connection.close()
# ── Lưu tin nhắn chat ─────────────────────────────────────

def save_chat_message(user_id, article_id, role, content):
    """
    Lưu 1 tin nhắn vào DB.
    role: 'user' (người dùng) hoặc 'assistant' (AI)
    """
    connection = get_connection()
    if not connection:
        return
    cursor = connection.cursor()
    try:
        cursor.execute(
            "INSERT INTO chat_messages (user_id, article_id, role, content) VALUES (%s, %s, %s, %s)",
            (user_id, article_id, role, content)
        )
        connection.commit()
    except Error as e:
        print(f"❌ Lỗi lưu chat: {e}")
    finally:
        cursor.close()
        connection.close()

# ── Lấy lịch sử chat ─────────────────────────────────────

def get_chat_history(user_id, article_id, limit=20):
    """
    Lấy lịch sử chat giữa user và AI về 1 bài viết.
    Sắp xếp theo thời gian tăng dần (tin cũ trước, tin mới sau).
    limit: tối đa bao nhiêu tin (mặc định 20).
    """
    connection = get_connection()
    if not connection:
        return []
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT role, content, created_at
            FROM chat_messages
            WHERE user_id = %s AND article_id = %s
            ORDER BY created_at ASC
            LIMIT %s
        """, (user_id, article_id, limit))
        return cursor.fetchall()
    except Error as e:
        print(f"❌ Lỗi lấy chat: {e}")
        return []
    finally:
        cursor.close()
        connection.close()

# ── Lấy danh sách cuộc trò chuyện gần đây ─────────────────

def get_recent_chats(user_id, limit=20):
    """
    Lấy danh sách các bài viết mà user đã từng chat.
    Sắp xếp theo thời gian của tin nhắn mới nhất.
    """
    connection = get_connection()
    if not connection:
        return []
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT a.id, a.title, MAX(c.created_at) as last_chat
            FROM articles a
            JOIN chat_messages c ON a.id = c.article_id
            WHERE c.user_id = %s
            GROUP BY a.id, a.title
            ORDER BY last_chat DESC
            LIMIT %s
        """, (user_id, limit))
        return cursor.fetchall()
    except Error as e:
        print(f"❌ Lỗi lấy danh sách chat gần đây: {e}")
        return []
    finally:
        cursor.close()
        connection.close()
# ── Lưu API key ───────────────────────────────────────────

def save_user_api_keys(user_id, keys_dict):
    """
    Lưu hoặc cập nhật API keys của user.
    keys_dict: {"groq_key": "...", "newsapi_key": "...", ...}
    """
    connection = get_connection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        # INSERT ... ON DUPLICATE KEY UPDATE = "Nếu đã có thì cập nhật, chưa có thì tạo mới"
        cursor.execute("""
            INSERT INTO user_api_keys (user_id, groq_key, newsapi_key, reddit_client_id, reddit_client_secret)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                groq_key = VALUES(groq_key),
                newsapi_key = VALUES(newsapi_key),
                reddit_client_id = VALUES(reddit_client_id),
                reddit_client_secret = VALUES(reddit_client_secret)
        """, (
            user_id,
            keys_dict.get("groq_key", ""),
            keys_dict.get("newsapi_key", ""),
            keys_dict.get("reddit_client_id", ""),
            keys_dict.get("reddit_client_secret", ""),
        ))
        connection.commit()
        return True
    except Error as e:
        print(f"❌ Lỗi lưu API keys: {e}")
        return False
    finally:
        cursor.close()
        connection.close()

# ── Lấy API key ───────────────────────────────────────────

def get_user_api_keys(user_id):
    """Lấy API keys của user. Trả về dict hoặc None."""
    connection = get_connection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM user_api_keys WHERE user_id = %s", (user_id,))
        return cursor.fetchone()
    except Error:
        return None
    finally:
        cursor.close()
        connection.close()
# ── Xóa bài cũ (trừ favorites) ────────────────────────────

def delete_old_articles():
    """
    Xóa tất cả bài viết NGOẠI TRỪ bài đã được yêu thích.
    Chạy mỗi sáng trước khi lấy bài mới.
    """
    connection = get_connection()
    if not connection:
        return 0
    cursor = connection.cursor()
    try:
        cursor.execute("""
            DELETE FROM articles
            WHERE id NOT IN (
                SELECT article_id FROM favorites
            )
        """)
        deleted = cursor.rowcount
        connection.commit()
        print(f"🗑️ Đã xóa {deleted} bài cũ (giữ lại favorites)")
        return deleted
    except Error as e:
        print(f"❌ Lỗi xóa bài: {e}")
        return 0
    finally:
        cursor.close()
        connection.close()

def delete_stale_by_source(source_type, keep_urls):
    """
    Xóa bài cũ của 1 nguồn cụ thể mà KHÔNG CÒN trong batch mới.
    Giữ lại bài đã được yêu thích.

    Args:
        source_type: 'newsapi', 'github', 'arxiv'
        keep_urls: list[str] — URLs của bài mới (batch hiện tại)
    Returns:
        int — số bài đã xóa
    """
    connection = get_connection()
    if not connection:
        return 0
    cursor = connection.cursor()
    try:
        if keep_urls:
            # Tạo placeholders cho danh sách URLs
            placeholders = ", ".join(["%s"] * len(keep_urls))
            sql = f"""
                DELETE FROM articles
                WHERE source_type = %s
                AND url NOT IN ({placeholders})
                AND id NOT IN (SELECT article_id FROM favorites)
            """
            params = [source_type] + list(keep_urls)
        else:
            # Không có URL nào → xóa hết (trừ favorites)
            sql = """
                DELETE FROM articles
                WHERE source_type = %s
                AND id NOT IN (SELECT article_id FROM favorites)
            """
            params = [source_type]
        
        cursor.execute(sql, params)
        deleted = cursor.rowcount
        connection.commit()
        return deleted
    except Error as e:
        print(f"❌ Lỗi xóa bài cũ {source_type}: {e}")
        return 0
    finally:
        cursor.close()
        connection.close()

# ── Cài đặt số lượng tin + lịch quét ──────────────────────

def get_user_news_settings(user_id):
    """Lấy cài đặt tin tức của user. Trả về dict hoặc defaults."""
    connection = get_connection()
    if not connection:
        return {"github_limit": 10, "newsapi_limit": 50, "arxiv_limit": 10, "gnews_limit": 20, "bing_limit": 20, "scan_hour": 7, "scan_minute": 0}
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM user_news_settings WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()
        if row:
            # Đảm bảo gnews_limit luôn có
            if "gnews_limit" not in row:
                row["gnews_limit"] = 20
            if "bing_limit" not in row:
                row["bing_limit"] = 20
            return row
        return {"github_limit": 10, "newsapi_limit": 50, "arxiv_limit": 10, "gnews_limit": 20, "bing_limit": 20, "scan_hour": 7, "scan_minute": 0}
    except Error:
        return {"github_limit": 10, "newsapi_limit": 50, "arxiv_limit": 10, "gnews_limit": 20, "bing_limit": 20, "scan_hour": 7, "scan_minute": 0}
    finally:
        cursor.close()
        connection.close()

def save_user_news_settings(user_id, data):
    """Lưu cài đặt tin tức. Trả về True/False."""
    connection = get_connection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("""
            INSERT INTO user_news_settings (user_id, github_limit, newsapi_limit, arxiv_limit, gnews_limit, bing_limit, scan_hour, scan_minute)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                github_limit = VALUES(github_limit),
                newsapi_limit = VALUES(newsapi_limit),
                arxiv_limit = VALUES(arxiv_limit),
                gnews_limit = VALUES(gnews_limit),
                bing_limit = VALUES(bing_limit),
                scan_hour = VALUES(scan_hour),
                scan_minute = VALUES(scan_minute)
        """, (
            user_id,
            data.get("github_limit", 10),
            data.get("newsapi_limit", 50),
            data.get("arxiv_limit", 10),
            data.get("gnews_limit", 20),
            data.get("bing_limit", 20),
            data.get("scan_hour", 7),
            data.get("scan_minute", 0),
        ))
        connection.commit()
        return True
    except Error as e:
        print(f"❌ Lỗi lưu news settings: {e}")
        return False
    finally:
        cursor.close()
        connection.close()

# ── Keywords CRUD ──────────────────────────────────────────

def get_user_keywords(user_id):
    """Lấy tất cả keywords của user."""
    connection = get_connection()
    if not connection:
        return []
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM user_keywords WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
        return cursor.fetchall()
    except Error:
        return []
    finally:
        cursor.close()
        connection.close()

def add_user_keyword(user_id, keyword, is_active=True):
    """Thêm keyword. is_active=False → lưu vào thư viện chưa kích hoạt."""
    connection = get_connection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute(
            "INSERT IGNORE INTO user_keywords (user_id, keyword, is_active) VALUES (%s, %s, %s)",
            (user_id, keyword.strip(), is_active)
        )
        connection.commit()
        return cursor.rowcount > 0
    except Error as e:
        print(f"❌ Lỗi thêm keyword: {e}")
        return False
    finally:
        cursor.close()
        connection.close()

def delete_user_keyword(keyword_id, user_id):
    """Xóa keyword (chỉ xóa của chính user đó)."""
    connection = get_connection()
    if not connection:
        return False
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM user_keywords WHERE id = %s AND user_id = %s", (keyword_id, user_id))
        connection.commit()
        return cursor.rowcount > 0
    except Error:
        return False
    finally:
        cursor.close()
        connection.close()

def toggle_keyword(keyword_id, user_id):
    """Bật/tắt keyword. Trả về trạng thái mới."""
    connection = get_connection()
    if not connection:
        return None
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("UPDATE user_keywords SET is_active = NOT is_active WHERE id = %s AND user_id = %s", (keyword_id, user_id))
        connection.commit()
        cursor.execute("SELECT is_active FROM user_keywords WHERE id = %s", (keyword_id,))
        row = cursor.fetchone()
        return row["is_active"] if row else None
    except Error:
        return None
    finally:
        cursor.close()
        connection.close()

def get_active_keywords_string(user_id):
    """Trả về chuỗi keywords active nối bằng OR. VD: 'AI OR GPT OR LLM'."""
    connection = get_connection()
    if not connection:
        return ""
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT keyword FROM user_keywords WHERE user_id = %s AND is_active = TRUE", (user_id,))
        rows = cursor.fetchall()
        if not rows:
            return ""
        return " OR ".join([r["keyword"] for r in rows])
    except Error:
        return ""
    finally:
        cursor.close()
        connection.close()
