# ============================================================
# APP/SERVICES/HACKERNEWS_SERVICE.PY — Lấy điểm thảo luận
# ============================================================
# "Nhân viên số 2" — khảo sát độ hot của tin tức
# Dùng Algolia HN Search API (miễn phí, không cần key)
# ============================================================

import requests

def get_discussion_score(title):
    """
    Tìm bài viết trên HackerNews theo tiêu đề, lấy điểm thảo luận.

    Tham số:
        title (str): Tiêu đề bài báo

    Trả về:
        dict: {"hot_score": int, "comments_count": int}
    """

    url = "https://hn.algolia.com/api/v1/search"

    params = {
        "query": title,
        "tags": "story",
        "hitsPerPage": 3,
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        hits = data.get("hits", [])

        if hits:
            best = max(hits, key=lambda h: h.get("points", 0) or 0)
            return {
                "hot_score": best.get("points", 0) or 0,
                "comments_count": best.get("num_comments", 0) or 0,
            }

        return {"hot_score": 0, "comments_count": 0}
    except Exception as e:
        print(f"⚠️ Không lấy được điểm HN cho: {title[:50]}... ({e})")
        return {"hot_score": 0, "comments_count": 0}

