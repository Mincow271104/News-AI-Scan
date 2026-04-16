# ============================================================
# APP/SERVICES/BINGNEWS_SERVICE.PY — Lấy tin từ Bing News RSS
# ============================================================
# Nguồn tin tức đa năng: hỗ trợ MỌI keyword, MỌI ngôn ngữ
# Quét được báo Việt Nam & Quốc tế. Không chặn rate limit, miễn phí.
# ============================================================

import feedparser
import re
from datetime import datetime
from email.utils import parsedate_to_datetime

def fetch_bing_news(keywords=None, limit=20, language="vi-VN"):
    """
    Lấy tin tức từ Bing News RSS feed.

    Args:
        keywords: str — "Vpop OR Ca sĩ OR Nhạc mới"
        limit: int — Số bài tối đa
        language: str — Mã ngôn ngữ (vi-VN, en-US)
    
    Returns: list[dict]
    """
    if not keywords:
        print("⚠️ Bing News: Không có keyword, bỏ qua")
        return []

    # Tách keywords
    keyword_list = [kw.strip() for kw in keywords.split(" OR ") if kw.strip()]
    
    all_articles = []
    seen_urls = set()
    per_keyword = max(5, limit // len(keyword_list)) if keyword_list else limit

    for kw in keyword_list:
        query = kw.replace(" ", "+")
        # cc=vn loc=vn
        url = f"https://www.bing.com/news/search?q={query}&format=rss&mkt={language}&cc=VN"
        
        print(f"  🔍 Bing News: Tìm '{kw}'...")
        
        try:
            feed = feedparser.parse(url)
            
            if not feed.entries:
                print(f"  ⚠️ Bing News: 0 kết quả cho '{kw}'")
                continue
            
            count = 0
            for entry in feed.entries:
                if count >= per_keyword:
                    break
                
                link = entry.get("link", "")
                
                # Tránh lấy bài trùng lặp
                if link in seen_urls:
                    continue
                seen_urls.add(link)
                
                # Parse ngày tháng pubDate
                pub_date = ""
                if hasattr(entry, "published") and entry.published:
                    try:
                        dt = parsedate_to_datetime(entry.published)
                        pub_date = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except Exception:
                        pub_date = entry.published[:19]
                        
                # Tựa đề
                title = entry.get("title", "Không có tiêu đề")
                
                # Mô tả (desc)
                desc = entry.get("summary", entry.get("description", ""))
                desc = re.sub(r"<[^>]+>", "", desc).strip()
                if len(desc) > 500:
                    desc = desc[:500]
                    
                # Nguồn. Bing news thường lưu tên báo ở thẻ tag riêng biệt, nhưng ko có trong feed rss chuẩn.
                source_name = "Bing News"
                
                # Hình đại diện (thường ở trong thẻ image / enclosure với url)
                image_url = ""
                if hasattr(entry, 'links'):
                    for l in entry.links:
                        if getattr(l, "rel", "") == "enclosure" and getattr(l, "type", "").startswith("image/"):
                            image_url = getattr(l, "href", "")
                            break
                            
                all_articles.append({
                    "title": title,
                    "url": link,
                    "source": source_name,
                    "source_type": "bingnews",
                    "description": desc,
                    "hot_score": 0,
                    "comments_count": 0,
                    "image_url": image_url,
                    "published_at": pub_date,
                })
                count += 1
                
            print(f"  ✅ Bing News: {count} bài cho '{kw}'")
        except Exception as e:
            print(f"  ❌ Lỗi Bing News ({kw}): {e}")
            continue
            
    # Giới hạn lấy tối đa `limit` bài
    result = all_articles[:limit]
    print(f"✅ Bing News tổng: {len(result)}/{limit} bài!")
    return result
