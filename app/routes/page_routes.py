# ============================================================
# APP/ROUTES/PAGE_ROUTES.PY — Hiển thị trang HTML
# ============================================================
# File này lo việc "bưng bê" trang web ra cho user xem.
# Nó lấy dữ liệu từ DB rồi "nhét" vào HTML template.
# ============================================================

from flask import Blueprint, render_template, session, redirect, url_for, flash, request, jsonify
from groq import Groq
from app.config import GROQ_API_KEY, AI_MODEL
from app.models.article import get_all_articles, get_stats, get_article_by_id, increment_click
from app.models.article import (
    get_all_articles, get_stats, get_article_by_id, increment_click,
    toggle_favorite, toggle_pin, get_user_favorites, get_user_pins,save_chat_message, get_chat_history,save_user_api_keys, get_user_api_keys, get_recent_chats
)
from app.utils.helpers import convert_datetime

pages_bp = Blueprint("pages", __name__)
# ── Trang chủ — Chuyển hướng ───────────────────────────────

@pages_bp.route("/")
def home():
    """Trang chủ — nếu đã login thì vào dashboard, chưa thì về login."""

    if "user" in session:
        return redirect(url_for("pages.dashboard"))
    return redirect(url_for("auth.login"))
# ── Dashboard — Trang chính hiển thị tin tức ───────────────

@pages_bp.route("/dashboard")
def dashboard():
    """Trang chính — CHỈ user đã đăng nhập mới vào được."""

    if "user" not in session:
        flash("Bạn cần đăng nhập trước!", "error")
        return redirect(url_for("auth.login"))
    
    import math
    
    # Đọc bộ lọc từ URL
    topic = request.args.get("topic")
    period = request.args.get("period")
    source = request.args.get("source", "newsapi")  # Mặc định hiện NewsAPI
    page = request.args.get("page", 1, type=int)

    # Lấy dữ liệu từ DB (có lọc)
    articles = get_all_articles(topic=topic, period=period, source=source)
    articles = [convert_datetime(a) for a in articles]

    # Lấy active keywords để tính stats theo keyword
    user_id = session["user"]["id"]
    from app.models.article import get_user_keywords
    all_keywords = get_user_keywords(user_id)
    active_keywords = [kw for kw in all_keywords if kw.get("is_active")]
    
    # Tính keyword-based stats: đếm bài chứa mỗi keyword
    keyword_stats = []
    for kw_obj in active_keywords:
        kw = kw_obj["keyword"].lower()
        count = 0
        for a in articles:
            text = ((a.get("title") or "") + " " + (a.get("description") or "") + " " + (a.get("summary_vi") or "")).lower()
            if kw in text:
                count += 1
        keyword_stats.append({"topic": kw_obj["keyword"], "count": count})
    keyword_stats.sort(key=lambda x: x["count"], reverse=True)
    
    stats = {
        "total_articles": len(articles),
        "by_topic": keyword_stats
    }

    # Lấy danh sách bài đã yêu thích / ghim của user này
    fav_ids = get_user_favorites(user_id)   # set: {3, 7, 12}
    pin_ids = get_user_pins(user_id)        # set: {5}

    # Gắn cờ is_favorite, is_pinned vào từng bài
    for article in articles:
        article["is_favorite"] = article["id"] in fav_ids
        article["is_pinned"] = article["id"] in pin_ids

    # Sắp xếp: bài ghim lên đầu, còn lại giữ nguyên thứ tự
    articles.sort(key=lambda a: a["is_pinned"], reverse=True)

    # ── PHÂN TRANG (PAGINATION) ──
    total_articles = len(articles)
    per_page = 12
    total_pages = math.ceil(total_articles / per_page) if total_articles > 0 else 1
    
    # Đảm bảo page hợp lệ
    if page < 1: page = 1
    elif page > total_pages: page = total_pages
    
    # Cắt mảng lấy 12 bài cho trang hiện tại
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_articles = articles[start_idx:end_idx]

    return render_template(
        "dashboard.html",
        articles=paginated_articles,
        stats=stats,
        user=session["user"],
        current_topic=topic,
        current_period=period,
        current_source=source,
        current_page=page,
        total_pages=total_pages
    )

# ── Đếm Click + Chuyển hướng ──────────────────────────────

@pages_bp.route("/track/<int:article_id>")
def track_click(article_id):
    """
    Khi user click vào bài viết:
    1. Tăng click_count lên 1
    2. Chuyển hướng tới URL gốc của bài báo

    Giống "Cổng soát vé" — bạn phải quẹt thẻ (đếm click)
    trước khi được vào xem phim (mở bài báo).
    """

    article = get_article_by_id(article_id)

    if not article:
        flash("Bài viết không tồn tại!", "error")
        return redirect(url_for("pages.dashboard"))

    # Đếm +1 click
    increment_click(article_id)

    # Chuyển hướng tới bài báo gốc
    return redirect(article["url"])

# ── API Yêu thích ─────────────────────────────────────────

@pages_bp.route("/api/favorite/<int:article_id>", methods=["POST"])
def api_toggle_favorite(article_id):
    """
    User bấm nút ⭐ → JavaScript gọi POST đến route này.
    Trả về JSON để JS cập nhật giao diện (không reload trang).
    """
    if "user" not in session:
        return {"success": False, "message": "Chưa đăng nhập"}, 401

    user_id = session["user"]["id"]
    is_fav = toggle_favorite(user_id, article_id)
    return {"success": True, "is_favorite": is_fav}

# ── API Ghim ──────────────────────────────────────────────

@pages_bp.route("/api/pin/<int:article_id>", methods=["POST"])
def api_toggle_pin(article_id):
    """
    User bấm nút 📌 → JavaScript gọi POST đến route này.
    Reload trang để bài ghim nhảy lên đầu.
    """
    if "user" not in session:
        return {"success": False, "message": "Chưa đăng nhập"}, 401

    user_id = session["user"]["id"]
    is_pinned = toggle_pin(user_id, article_id)
    return {"success": True, "is_pinned": is_pinned}
# ── Trang chat AI ─────────────────────────────────────────

@pages_bp.route("/chat/<int:article_id>")
def chat_page(article_id):
    """
    Trang chat AI về 1 bài viết cụ thể.

    Flow:
    1. Lấy bài viết từ DB
    2. Lấy lịch sử chat cũ (nếu có)
    3. Render trang chat.html
    """
    if "user" not in session:
        return redirect(url_for("auth.login"))

    article = get_article_by_id(article_id)
    if not article:
        flash("Bài viết không tồn tại!", "error")
        return redirect(url_for("pages.dashboard"))

    user_id = session["user"]["id"]
    
    # Lấy thông tin Ghim & Yêu thích
    fav_ids = get_user_favorites(user_id)
    pin_ids = get_user_pins(user_id)
    article["is_favorite"] = article["id"] in fav_ids
    article["is_pinned"] = article["id"] in pin_ids
    
    history = get_chat_history(user_id, article_id)
    recent_chats = get_recent_chats(user_id)  # Lấy danh sách sidebar

    return render_template("chat.html",
        article=article,
        history=history,
        recent_chats=recent_chats,
        user=session["user"]
    )

# ── API gửi tin nhắn chat ─────────────────────────────────

@pages_bp.route("/api/chat/<int:article_id>", methods=["POST"])
def api_send_chat(article_id):
    """
    Nhận tin nhắn từ user → gọi Groq AI → trả lời.

    Flow:
    1. Nhận message từ JavaScript (JSON)
    2. Lấy bài viết + lịch sử chat cũ
    3. Tạo system prompt (bao gồm nội dung bài)
    4. Gọi Groq AI
    5. Lưu cả tin user + tin AI vào DB
    6. Trả JSON về cho JavaScript hiển thị
    """
    if "user" not in session:
        return {"error": "Chưa đăng nhập"}, 401

    user_id = session["user"]["id"]
    user_message = request.json.get("message", "").strip()
    if not user_message:
        return {"error": "Tin nhắn trống"}, 400

    # Lấy nội dung bài viết
    article = get_article_by_id(article_id)
    if not article:
        return {"error": "Bài viết không tồn tại"}, 404

    # Tạo system prompt — "nhồi" nội dung bài vào cho AI biết
    system_prompt = f"""Bạn là AI assistant thông minh, chuyên phân tích tin tức AI.
User đang đọc bài viết sau:

📰 Tiêu đề: {article['title']}
📝 Tóm tắt: {article.get('summary_vi', 'Không có tóm tắt')}
🏢 Nguồn: {article.get('source', 'Unknown')}
📅 Ngày: {article.get('published_at', 'N/A')}
📊 Điểm tác động: {article.get('ai_impact', 5)}/10

Hãy trả lời câu hỏi liên quan đến bài viết này bằng tiếng Việt.
Nếu user hỏi ngoài chủ đề, vẫn trả lời nhưng nhắc quay lại chủ đề chính.
Nếu user yêu cần trả lời chi tiết về vấn đề gì đó liên quan đến bài viết, hãy tìm hiểu lại kĩ và trả lời chi tiết cho user. Còn không thì giữ câu trả lời ngắn gọn (2-4 câu), dễ hiểu.
Lưu ý: Bạn phải luôn trả lời xuống dòng rõ ràng, mỗi ý một đoạn, dùng dấu đầu dòng (-) khi liệt kê. Hoàn toàn KHÔNG dùng * hoặc ** để in đậm hay làm danh sách. Chỉ giữ văn bản sạch sẽ, tự nhiên. Nếu thấy mình dùng nhiều * hoặc viết liền mạch thì tự sửa ngay toàn bộ trước khi gửi.
"""

    # Lấy lịch sử chat (tối đa 10 tin gần nhất)
    history = get_chat_history(user_id, article_id, limit=10)

    # Xây dựng messages cho Groq API
    messages = [{"role": "system", "content": system_prompt}]
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    # Gọi Groq AI
    try:
        client = Groq(api_key=GROQ_API_KEY)
        response = client.chat.completions.create(
            model=AI_MODEL,
            messages=messages,
            max_tokens=500,
            temperature=0.7    # Cao hơn bình thường → chat tự nhiên hơn
        )
        ai_reply = response.choices[0].message.content
    except Exception as e:
        print(f"❌ Lỗi Groq: {e}")
        ai_reply = "Xin lỗi, tôi đang gặp lỗi. Hãy thử lại sau!"

    # Lưu cả 2 tin nhắn vào DB
    save_chat_message(user_id, article_id, "user", user_message)
    save_chat_message(user_id, article_id, "assistant", ai_reply)

    return {"reply": ai_reply}
    
# ── Trang cài đặt API key ─────────────────────────────────
@pages_bp.route("/settings")
def settings_page():
    """Hiển thị form nhập API keys."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    user_id = session["user"]["id"]
    keys = get_user_api_keys(user_id)
    return render_template("settings.html", keys=keys, user=session["user"])
@pages_bp.route("/settings/save", methods=["POST"])
def save_settings():
    """Lưu API keys từ form."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    user_id = session["user"]["id"]
    keys_dict = {
        "groq_key": request.form.get("groq_key", ""),
        "newsapi_key": request.form.get("newsapi_key", ""),
        "reddit_client_id": request.form.get("reddit_client_id", ""),
        "reddit_client_secret": request.form.get("reddit_client_secret", ""),
    }
    if save_user_api_keys(user_id, keys_dict):
        flash("✅ Đã lưu API Keys!", "success")
    else:
        flash("❌ Lỗi khi lưu API Keys!", "error")
    return redirect(url_for("pages.settings_page"))

# ── Trang hồ sơ cá nhân ───────────────────────────────────
@pages_bp.route("/profile")
def profile_page():
    """Hiển thị trang hồ sơ cá nhân."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    user_id = session["user"]["id"]
    
    from app.models.user import get_user_by_id
    user_data = get_user_by_id(user_id)
    if not user_data:
        flash("Không tìm thấy thông tin user!", "error")
        return redirect(url_for("pages.dashboard"))
    
    return render_template("profile.html", profile=user_data, user=session["user"])

# ── Cập nhật hồ sơ cá nhân ─────────────────────────────────
@pages_bp.route("/profile/update", methods=["POST"])
def update_profile():
    """Cập nhật thông tin cá nhân."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    user_id = session["user"]["id"]
    
    from app.models.user import update_user_profile
    data = {
        "username": request.form.get("username", "").strip(),
        "email": request.form.get("email", "").strip(),
        "phone": request.form.get("phone", "").strip(),
        "bio": request.form.get("bio", "").strip(),
    }
    
    if not data["username"] or not data["email"]:
        flash("Username và Email không được để trống!", "error")
        return redirect(url_for("pages.profile_page"))
    
    result = update_user_profile(user_id, data)
    if result["success"]:
        # Cập nhật session với thông tin mới
        session["user"]["username"] = data["username"]
        session["user"]["email"] = data["email"]
        session["user"]["phone"] = data["phone"]
        session["user"]["bio"] = data["bio"]
        flash(result["message"], "success")
    else:
        flash(result["message"], "error")
    
    return redirect(url_for("pages.profile_page"))

# ── Upload avatar ──────────────────────────────────────────
@pages_bp.route("/profile/avatar", methods=["POST"])
def upload_avatar():
    """Upload ảnh đại diện."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    
    user_id = session["user"]["id"]
    file = request.files.get("avatar")
    
    if not file or file.filename == "":
        flash("Chưa chọn file ảnh!", "error")
        return redirect(url_for("pages.profile_page"))
    
    # Kiểm tra đuôi file hợp lệ
    import os
    allowed = {"png", "jpg", "jpeg", "gif", "webp"}
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in allowed:
        flash("Chỉ chấp nhận file ảnh (png, jpg, jpeg, gif, webp)!", "error")
        return redirect(url_for("pages.profile_page"))
    
    # Lưu file
    filename = f"user_{user_id}.{ext}"
    upload_dir = os.path.join("app", "static", "uploads", "avatars")
    os.makedirs(upload_dir, exist_ok=True)
    filepath = os.path.join(upload_dir, filename)
    file.save(filepath)
    
    # Cập nhật DB
    avatar_url = f"uploads/avatars/{filename}"
    from app.models.user import update_user_avatar
    if update_user_avatar(user_id, avatar_url):
        session["user"]["avatar"] = avatar_url
        flash("✅ Đã cập nhật ảnh đại diện!", "success")
    else:
        flash("❌ Lỗi khi lưu ảnh!", "error")
    
    return redirect(url_for("pages.profile_page"))

# ── Đổi mật khẩu ──────────────────────────────────────────
@pages_bp.route("/profile/password", methods=["POST"])
def change_password_route():
    """Đổi mật khẩu."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    
    user_id = session["user"]["id"]
    old_pw = request.form.get("old_password", "")
    new_pw = request.form.get("new_password", "")
    confirm_pw = request.form.get("confirm_password", "")
    
    if not old_pw or not new_pw:
        flash("Vui lòng điền đầy đủ mật khẩu!", "error")
        return redirect(url_for("pages.profile_page"))
    
    if new_pw != confirm_pw:
        flash("Mật khẩu mới không khớp!", "error")
        return redirect(url_for("pages.profile_page"))
    
    if len(new_pw) < 6:
        flash("Mật khẩu mới phải ít nhất 6 ký tự!", "error")
        return redirect(url_for("pages.profile_page"))
    
    from app.models.user import change_password
    result = change_password(user_id, old_pw, new_pw)
    flash(result["message"], "success" if result["success"] else "error")
    
    return redirect(url_for("pages.profile_page"))

# ── Trang cài đặt tin tức ──────────────────────────────────
@pages_bp.route("/news-settings")
def news_settings_page():
    """Hiển thị trang cài đặt tin tức."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    user_id = session["user"]["id"]
    
    from app.models.article import get_user_news_settings, get_user_keywords
    settings = get_user_news_settings(user_id)
    keywords = get_user_keywords(user_id)
    
    return render_template("news_settings.html", settings=settings, keywords=keywords, user=session["user"])

# ── Lưu cài đặt tin tức ───────────────────────────────────
@pages_bp.route("/news-settings/save", methods=["POST"])
def save_news_settings():
    """Lưu cài đặt số lượng tin + lịch quét."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    user_id = session["user"]["id"]
    
    from app.models.article import save_user_news_settings
    data = {
        "github_limit": int(request.form.get("github_limit", 10)),
        "newsapi_limit": int(request.form.get("newsapi_limit", 50)),
        "arxiv_limit": int(request.form.get("arxiv_limit", 10)),
        "gnews_limit": int(request.form.get("gnews_limit", 20)),
        "bing_limit": int(request.form.get("bing_limit", 20)),
        "scan_hour": int(request.form.get("scan_hour", 7)),
        "scan_minute": int(request.form.get("scan_minute", 0)),
    }
    
    if save_user_news_settings(user_id, data):
        # Cập nhật Scheduler dynamically
        try:
            from app import get_scheduler
            scheduler = get_scheduler()
            if scheduler:
                scheduler.reschedule_job(
                    "daily_refresh_job",
                    trigger="cron",
                    hour=data["scan_hour"],
                    minute=data["scan_minute"]
                )
                print(f"⏰ Đã cập nhật lịch quét: {data['scan_hour']:02d}:{data['scan_minute']:02d}")
        except Exception as e:
            print(f"⚠️ Không cập nhật được scheduler: {e}")
        
        flash(f"✅ Đã lưu cài đặt! Lịch quét: {data['scan_hour']:02d}:{data['scan_minute']:02d}", "success")
    else:
        flash("❌ Lỗi khi lưu cài đặt!", "error")
    
    return redirect(url_for("pages.news_settings_page"))

# ── Quét tin tức thủ công (SSE live progress) ──────────────
@pages_bp.route("/news-settings/scan-now", methods=["POST"])
def scan_now():
    """Stream progress quét tin tức qua Server-Sent Events."""
    if "user" not in session:
        return jsonify({"success": False, "message": "Chưa đăng nhập"}), 401
    
    user_id = session["user"]["id"]
    
    # Đọc user limits
    from app.models.article import get_user_news_settings, create_tables, get_active_keywords_string
    settings = get_user_news_settings(user_id)
    limits = {
        "github_limit": settings.get("github_limit", 10),
        "newsapi_limit": settings.get("newsapi_limit", 50),
        "arxiv_limit": settings.get("arxiv_limit", 10),
        "gnews_limit": settings.get("gnews_limit", 20),
        "bing_limit": settings.get("bing_limit", 20),
    }
    
    # Đọc keywords
    keywords_string = get_active_keywords_string(user_id)
    
    from flask import Response
    import queue, threading
    
    log_queue = queue.Queue()
    
    def progress_callback(msg):
        log_queue.put(msg)
    
    def run_scan():
        from main import process_news
        create_tables()
        process_news(limits=limits, keywords_string=keywords_string, on_progress=progress_callback, user_id=user_id)
        log_queue.put("__DONE__")
    
    # Chạy scan trong background thread
    t = threading.Thread(target=run_scan, daemon=True)
    t.start()
    
    def event_stream():
        while True:
            try:
                msg = log_queue.get(timeout=300)  # 5 phút timeout
                if msg == "__DONE__":
                    yield f"data: __DONE__\n\n"
                    break
                yield f"data: {msg}\n\n"
            except queue.Empty:
                yield f"data: ⏳ Timeout — quét quá lâu\n\n"
                break
    
    return Response(event_stream(), mimetype="text/event-stream")

# ── Keyword API ────────────────────────────────────────────

@pages_bp.route("/keywords/suggest", methods=["POST"])
def suggest_keywords_route():
    """AI gợi ý keywords từ chủ đề bao quát."""
    if "user" not in session:
        return jsonify({"success": False}), 401
    topic = request.json.get("topic", "").strip()
    if not topic:
        return jsonify({"success": False, "keywords": []})
    
    from app.services.ai_service import suggest_keywords
    keywords = suggest_keywords(topic)
    return jsonify({"success": True, "keywords": keywords})

@pages_bp.route("/keywords/add", methods=["POST"])
def add_keyword_route():
    """Thêm keyword vào danh sách user."""
    if "user" not in session:
        return jsonify({"success": False}), 401
    keyword = request.json.get("keyword", "").strip()
    is_active = request.json.get("is_active", True)
    if not keyword:
        return jsonify({"success": False})
    
    from app.models.article import add_user_keyword
    result = add_user_keyword(session["user"]["id"], keyword, is_active=is_active)
    return jsonify({"success": result})

@pages_bp.route("/keywords/delete/<int:keyword_id>", methods=["POST"])
def delete_keyword_route(keyword_id):
    """Xóa keyword."""
    if "user" not in session:
        return jsonify({"success": False}), 401
    
    from app.models.article import delete_user_keyword
    result = delete_user_keyword(keyword_id, session["user"]["id"])
    return jsonify({"success": result})

@pages_bp.route("/keywords/toggle/<int:keyword_id>", methods=["POST"])
def toggle_keyword_route(keyword_id):
    """Bật/tắt keyword."""
    if "user" not in session:
        return jsonify({"success": False}), 401
    
    from app.models.article import toggle_keyword
    new_state = toggle_keyword(keyword_id, session["user"]["id"])
    return jsonify({"success": new_state is not None, "is_active": bool(new_state)})
