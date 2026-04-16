# ============================================================
# APP/SERVICES/NEWS_SERVICE.PY — Thu thập tin tức từ NewsAPI
# ============================================================
# "Nhân viên số 1" — chuyên đi lấy tin tức mới nhất
# Dùng HTTP GET request tới newsapi.org
# ============================================================

import requests
from app.config import NEWS_API_KEY, NEWS_KEYWORDS, NEWS_LANGUAGE, NEWS_PAGE_SIZE
def fetch_news(limit=None, keywords=None):
    """
    Gọi NewsAPI để lấy tin tức mới nhất.
    Trả về: list[dict] — Danh sách bài báo (đã lọc theo keyword)
    """
    page_size = limit if limit else NEWS_PAGE_SIZE
    search_query = keywords if keywords else NEWS_KEYWORDS

    # Lấy danh sách từ khóa riêng lẻ để lọc sau
    keyword_list = []
    if search_query:
        keyword_list = [kw.strip().lower() for kw in search_query.split(" OR ") if kw.strip()]

    url = "https://newsapi.org/v2/everything"

    params = {
        "q": search_query,
        "pageSize": min(page_size * 2, 100),  # Lấy gấp đôi để sau khi lọc vẫn đủ
        "sortBy": "publishedAt",
        "apiKey": NEWS_API_KEY,
    }
    if NEWS_LANGUAGE:
        params["language"] = NEWS_LANGUAGE
    print(f"📰 Đang lấy tin tức từ NewsAPI... (query: {search_query[:60]})")

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        articles = data.get("articles", [])
        print(f"📰 NewsAPI trả về {len(articles)} bài, đang lọc theo keyword...")
        
        cleaned = []
        for article in articles:
            title = article.get("title", "") or ""
            desc = article.get("description", "") or ""
            check_text = (title + " " + desc).lower()
            
            # Lọc: bài phải chứa ít nhất 1 keyword trong title hoặc description
            if keyword_list:
                matched = any(kw in check_text for kw in keyword_list)
                if not matched:
                    continue  # Bỏ qua bài không liên quan
            
            cleaned.append({
                "title": title or "Không có tiêu đề",
                "source": article.get("source", {}).get("name", "Unknown"),
                "url": article.get("url", ""),
                "description": desc,
                "published_at": article.get("publishedAt", ""),
                "image_url": article.get("urlToImage", ""),
                "source_type": "newsapi",
            })
            
            if len(cleaned) >= page_size:
                break  # Đủ số lượng yêu cầu

        print(f"✅ Sau lọc: {len(cleaned)} bài phù hợp keyword!")
        return cleaned
    except requests.exceptions.RequestException as e:
        print(f"❌ Lỗi khi gọi NewsAPI: {e}")
        return []

