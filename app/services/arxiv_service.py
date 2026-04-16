# ============================================================
# APP/SERVICES/ARXIV_SERVICE.PY — Lấy paper từ arXiv
# ============================================================

import feedparser

def fetch_arxiv_papers(query="artificial intelligence", max_results=10):
    """
    Lấy paper nghiên cứu AI mới nhất từ arXiv.
    arXiv cung cấp API dạng Atom feed (XML) → dùng feedparser để parse.

    Trả về: list[dict]
    """
    # Thay khoảng trắng bằng + cho URL
    query_encoded = query.replace(" ", "+")

    url = (
        "https://export.arxiv.org/api/query?"
        "search_query=all:" + query_encoded +
        "&max_results=" + str(max_results) +
        "&sortBy=submittedDate"
        "&sortOrder=descending"
    )

    print(f"  🔗 arXiv URL: {url}")

    try:
        feed = feedparser.parse(url)
    except Exception as e:
        print(f"❌ Lỗi arXiv parse: {e}")
        return []

    # Debug: kiểm tra feed có dữ liệu không
    if not feed.entries:
        print(f"  ⚠️ arXiv trả về 0 entries. Status: {feed.get('status', 'N/A')}")
        if hasattr(feed, 'bozo_exception'):
            print(f"  ⚠️ Feed error: {feed.bozo_exception}")
        return []

    articles = []
    for entry in feed.entries:
        # Lấy ngày published an toàn
        pub_date = ""
        if hasattr(entry, 'published') and entry.published:
            pub_date = entry.published[:19].replace("T", " ")

        articles.append({
            "title": entry.title.replace("\n", " ").strip(),
            "url": entry.link,
            "source": "arXiv",
            "source_type": "arxiv",
            "description": entry.summary[:500].replace("\n", " ").strip() if hasattr(entry, 'summary') else "",
            "hot_score": 0,
            "comments_count": 0,
            "image_url": "",
            "published_at": pub_date,
        })

    print(f"✅ arXiv: Lấy được {len(articles)} paper!")
    return articles
