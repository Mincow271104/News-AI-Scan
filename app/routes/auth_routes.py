# ============================================================
# APP/ROUTES/AUTH_ROUTES.PY — Xử lý Đăng nhập / Đăng ký
# ============================================================

from flask import Blueprint, request, redirect, url_for, session, flash, render_template
from app.models.user import login_user, register_user

auth_bp = Blueprint("auth", __name__)
# ── Đăng ký ────────────────────────────────────────────────

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    GET  /register → Hiển thị form đăng ký
    POST /register → Xử lý dữ liệu đăng ký
    """

    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        # Kiểm tra dữ liệu
        if not username or not email or not password:
            flash("Vui lòng điền đầy đủ thông tin!", "error")
            return redirect(url_for("auth.register"))
        result = register_user(username, email, password)

        if result["success"]:
            flash(result["message"], "success")
            return redirect(url_for("auth.login"))
        else:
            flash(result["message"], "error")
            return redirect(url_for("auth.register"))

    # GET request → Hiển thị form
    return render_template("register.html")
# ── Đăng nhập ──────────────────────────────────────────────

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    GET  /login → Hiển thị form đăng nhập
    POST /login → Xử lý đăng nhập
    """

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            flash("Vui lòng nhập username và password!", "error")
            return redirect(url_for("auth.login"))

        result = login_user(username, password)

        if result["success"]:
            # Lưu thông tin user vào session (Thẻ ra vào)
            session["user"] = result["user"]
            flash(f"Chào mừng {username}! 🎉", "success")
            return redirect(url_for("pages.dashboard"))
        else:
            flash(result["message"], "error")
            return redirect(url_for("auth.login"))

    return render_template("login.html")
# ── Đăng xuất ──────────────────────────────────────────────

@auth_bp.route("/logout")
def logout():
    """Đăng xuất — xóa session."""

    session.pop("user", None)
    flash("Đã đăng xuất!", "success")
    return redirect(url_for("auth.login"))
