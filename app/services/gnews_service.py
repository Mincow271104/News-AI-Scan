# ============================================================
# APP/SERVICES/GNEWS_SERVICE.PY — Lấy tin từ Google News RSS
# ============================================================
# Nguồn tin tức đa năng: hỗ trợ MỌI keyword, MỌI ngôn ngữ
# Không cần API key, không rate limit
# ============================================================

import feedparser
import re
from datetime import datetime
from email.utils import parsedate_to_datetime


def fetch_google_news(keywords=None, limit=20, language="vi"):
    """
    Lấy tin tức từ Google News RSS feed.
    Hỗ trợ mọi chủ đề: Vpop, Bóng đá, Crypto, AI, Phim...

    Args:
        keywords: str — "Vpop OR Ca sĩ OR Nhạc mới"
        limit: int — Số bài tối đa
        language: str — Ngôn ngữ (vi, en, ...)
    
    Returns: list[dict]
    """
    if not keywords:
        print("⚠️ Google News: Không có keyword, bỏ qua")
        return []

    # Tách keywords và tìm từng cái, gộp kết quả
    keyword_list = [kw.strip() for kw in keywords.split(" OR ") if kw.strip()]
    
    all_articles = []
    seen_urls = set()
    per_keyword = max(5, limit // len(keyword_list)) if keyword_list else limit

    for kw in keyword_list:
        query = kw.replace(" ", "+")
        # Google News RSS hỗ trợ hl (ngôn ngữ), gl (quốc gia), ceid
        url = (
            f"https://news.google.com/rss/search?"
            f"q={query}&hl={language}&gl=VN&ceid=VN:{language}"
        )
        
        print(f"  🔍 Google News: Tìm '{kw}'...")
        
        try:
            feed = feedparser.parse(url)
            
            if not feed.entries:
                print(f"  ⚠️ Google News: 0 kết quả cho '{kw}'")
                continue
            
            count = 0
            for entry in feed.entries:
                if count >= per_keyword:
                    break
                
                # Lấy URL gốc (Google News wrap URL)
                link = entry.get("link", "")
                
                # Tránh trùng lặp
                if link in seen_urls:
                    continue
                seen_urls.add(link)
                
                # Parse ngày publish
                pub_date = ""
                if hasattr(entry, "published") and entry.published:
                    try:
                        dt = parsedate_to_datetime(entry.published)
                        pub_date = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except Exception:
                        pub_date = entry.published[:19]
                
                # Lấy tên nguồn từ title (Google News format: "Title - Source")
                title = entry.get("title", "Không có tiêu đề")
                source_name = "Google News"
                if " - " in title:
                    parts = title.rsplit(" - ", 1)
                    title = parts[0].strip()
                    source_name = parts[1].strip()
                
                # Description: Google News trả HTML, cần strip tags
                desc = entry.get("summary", entry.get("description", ""))
                desc = re.sub(r"<[^>]+>", "", desc).strip()  # Strip HTML tags
                if len(desc) > 500:
                    desc = desc[:500]
                
                all_articles.append({
                    "title": title,
                    "url": link,
                    "source": source_name,
                    "source_type": "gnews",
                    "description": desc,
                    "hot_score": 0,
                    "comments_count": 0,
                    "image_url": "",
                    "published_at": pub_date,
                })
                count += 1
            
            print(f"  ✅ Google News: {count} bài cho '{kw}'")
            
        except Exception as e:
            print(f"  ❌ Lỗi Google News ({kw}): {e}")
            continue
    
    # Giới hạn tổng số bài
    result = all_articles[:limit]
    print(f"✅ Google News tổng: {len(result)}/{limit} bài!")
    return result
