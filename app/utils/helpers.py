# ============================================================
# APP/UTILS/HELPERS.PY — Hàm phụ trợ dùng chung
# ============================================================

def convert_datetime(article):
    """
    Chuyển datetime object thành string ISO format.
    JSON không hiểu datetime → cần chuyển trước khi trả về API.

    Tham số:
        article (dict): Dictionary chứa dữ liệu bài viết

    Trả về:
        dict: Bài viết đã được chuyển đổi datetime
    """

    for key, value in article.items():
        if hasattr(value, 'isoformat'):
            article[key] = value.isoformat()

    return article
def truncate(text, max_length=60):
    """Cắt ngắn text + thêm ... nếu dài quá."""

    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."
