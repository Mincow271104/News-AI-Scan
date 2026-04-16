# ============================================================
# APP/__INIT__.PY — App Factory + Scheduler (Dynamic)
# ============================================================
# Phiên bản hỗ trợ:
# 1. Cập nhật giờ quét động (reschedule)
# 2. Quét thủ công (manual scan) qua background thread
# ============================================================

import os
from flask import Flask
from flask_cors import CORS

# Biến global để các route có thể truy cập scheduler
_scheduler = None

def get_scheduler():
    """Trả về scheduler object để reschedule từ route."""
    return _scheduler

def create_app():
    """Hàm tạo Flask app — App Factory Pattern."""
    global _scheduler

    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.secret_key = os.getenv("SECRET_KEY", "my-super-secret-key-2026")
    CORS(app)

    # ── Đăng ký Blueprint ──────────────────────────────────
    from app.routes.news_routes import news_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.page_routes import pages_bp
    app.register_blueprint(news_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(pages_bp)

    # ── Khởi động Scheduler (CÓ BẢO VỆ) ──────────────────
    if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        from apscheduler.schedulers.background import BackgroundScheduler

        scheduler = BackgroundScheduler()
        scheduler.add_job(
            func=lambda: daily_refresh(app),
            trigger="cron",
            hour=7,
            minute=0,
            id="daily_refresh_job",
            replace_existing=True
        )
        scheduler.start()
        _scheduler = scheduler  # Lưu vào biến global
        print("⏰ Scheduler đã khởi động: Tự động cập nhật lúc 7:00 AM")

    return app

# ── Hàm chạy tự động mỗi sáng ─────────────────────────────

def daily_refresh(app):
    """Chạy theo lịch Scheduler hoặc khi user nhấn 'Quét ngay'."""
    with app.app_context():
        print("\n🌅 ═══ SCHEDULER: BẮT ĐẦU LÀM MỚI BẢN TIN ═══")

        from app.models.article import delete_old_articles, create_tables
        from main import process_news

        create_tables()
        deleted = delete_old_articles()
        print(f"🗑️ Đã xóa {deleted} bài cũ")
        process_news()

        print("🌅 ═══ SCHEDULER: HOÀN THÀNH! ═══\n")
