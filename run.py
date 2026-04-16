# ============================================================
# RUN.PY — Điểm khởi động duy nhất của ứng dụng
# ============================================================
# Chạy file này để khởi động Flask API server.
# Lệnh: python run.py
# ============================================================

from app import create_app
from app.models.article import create_tables
from app.models.user import create_users_table
app = create_app()    # ← "Lắp ráp phi thuyền" — tạo ra biến app từ bản thiết kế

if __name__ == "__main__":
    # Tạo bảng DB nếu chưa có
    create_tables()
    create_users_table()

    print("\n🚀 Flask API Server đang chạy!")
    print("=" * 50)
    print("📖 Endpoints:")
    print("   GET  /api/news             → Tất cả tin tức")
    print("   GET  /api/news?topic=...   → Lọc theo chủ đề")
    print("   GET  /api/news/<id>        → Chi tiết 1 bài")
    print("   GET  /api/stats            → Thống kê")
    print("   GET  /api/health           → Health check")
    print("=" * 50)
    print("🌐 Mở trình duyệt: http://localhost:5000/api/news")

    app.run(debug=True, port=5000)
