# ============================================================
# APP/ROUTES/NEWS_ROUTES.PY — Các API endpoint cho tin tức
# ============================================================
# "Quầy phục vụ" — nơi user/frontend gọi API để lấy dữ liệu
# ============================================================

from flask import Blueprint, jsonify, request
from app.models.article import get_all_articles, get_article_by_id, get_stats
from app.utils.helpers import convert_datetime
# Tạo Blueprint
news_bp = Blueprint("news", __name__)
# ── Endpoint 1: Lấy tất cả tin tức ────────────────────────

@news_bp.route("/api/news", methods=["GET"])
def get_news():
    """
    GET /api/news            → Tất cả tin
    GET /api/news?topic=...  → Lọc theo chủ đề
    """

    topic = request.args.get("topic")
    articles = get_all_articles(topic=topic)

    # Chuyển datetime → string cho JSON
    articles = [convert_datetime(a) for a in articles]

    return jsonify({
        "total": len(articles),
        "topic_filter": topic,
        "articles": articles,
    })
# ── Endpoint 2: Lấy 1 bài theo ID ─────────────────────────

@news_bp.route("/api/news/<int:article_id>", methods=["GET"])
def get_news_detail(article_id):
    """GET /api/news/5"""

    article = get_article_by_id(article_id)

    if not article:
        return jsonify({"error": "Không tìm thấy bài viết"}), 404

    article = convert_datetime(article)
    return jsonify(article)
# ── Endpoint 3: Thống kê ──────────────────────────────────

@news_bp.route("/api/stats", methods=["GET"])
def get_statistics():
    """GET /api/stats"""

    stats = get_stats()
    return jsonify(stats)
# ── Endpoint 4: Health Check ──────────────────────────────

@news_bp.route("/api/health", methods=["GET"])
def health_check():
    """GET /api/health — Kiểm tra server có đang chạy không"""

    return jsonify({"status": "ok", "message": "🚀 Server đang chạy!"})
