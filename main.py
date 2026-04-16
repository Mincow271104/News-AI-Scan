# ============================================================
# MAIN.PY — Script thu thập + xử lý tin tức
# ============================================================
# Hỗ trợ:
# 1. Giới hạn từng nguồn (user settings)
# 2. Keywords tùy chỉnh (user keywords)
# 3. Fallback: nếu keyword không có kết quả → lấy trending
# 4. Callback progress cho live UI
# ============================================================

import time
from app.models.article import (
    create_tables, save_article, article_exists,
    delete_stale_by_source, update_article_scores
)
from app.services.news_service import fetch_news
from app.services.github_service import fetch_github_trending
from app.services.arxiv_service import fetch_arxiv_papers
from app.services.gnews_service import fetch_google_news
from app.services.bingnews_service import fetch_bing_news
from app.services.hackernews_service import get_discussion_score
from app.services.ai_service import summarize_article
from app.utils.helpers import truncate
from app.config import NEWS_KEYWORDS

def process_news(limits=None, keywords_string=None, on_progress=None, user_id=None):
    """
    Luồng chính: Lấy tin → Tóm tắt AI → Lưu DB → Dọn bài cũ.
    
    Args:
        limits: dict per-source limits
        keywords_string: "AI OR GPT OR LLM" — từ user keywords
        on_progress: callback(msg) cho live UI
        user_id: ID của user đang quét
    """

    # ── Lấy API keys của user nếu có ──
    user_api_key = None
    if user_id:
        from app.models.article import get_user_api_keys
        keys = get_user_api_keys(user_id)
        if keys and keys.get("groq_key"):
            user_api_key = keys["groq_key"]
            print(f"🔑 Dùng Groq Key từ database của user {user_id}")
    if not limits:
        limits = {"github_limit": 10, "newsapi_limit": 50, "arxiv_limit": 10, "gnews_limit": 20, "bing_limit": 20}
    
    # Dùng user keywords, fallback về config mặc định
    if not keywords_string:
        keywords_string = NEWS_KEYWORDS
    
    github_limit = limits.get("github_limit", 10)
    newsapi_limit = limits.get("newsapi_limit", 50)
    arxiv_limit = limits.get("arxiv_limit", 10)
    gnews_limit = limits.get("gnews_limit", 20)
    bing_limit = limits.get("bing_limit", 20)

    def log(msg):
        print(msg)
        if on_progress:
            on_progress(msg)

    log("🤖 BẮT ĐẦU QUÉT TIN TỨC")
    log(f"🔑 Keywords: {keywords_string[:80]}...")
    create_tables()

    # ═════════════════════════════════════════════════════
    # BƯỚC 1: Lấy tin từ tất cả nguồn
    # ═════════════════════════════════════════════════════

    # ── NewsAPI (dùng keywords) ──
    log(f"📰 [1/5] Đang lấy {newsapi_limit} tin từ NewsAPI...")
    news_articles = []
    if newsapi_limit > 0:
        news_articles = fetch_news(limit=newsapi_limit, keywords=keywords_string)
        log(f"📰 NewsAPI: Lấy được {len(news_articles)} bài")
    else:
        log("📰 NewsAPI: Bỏ qua (limit=0)")

    # ── GitHub (dùng keywords nếu có) ──
    log(f"🐱 [2/5] Đang lấy {github_limit} repo từ GitHub...")
    github_articles = []
    if github_limit > 0:
        try:
            github_articles = fetch_github_trending(language="python", limit=github_limit, keywords=keywords_string)
            log(f"🐱 GitHub: Lấy được {len(github_articles)} repos")
        except Exception as e:
            log(f"⚠️ Lỗi GitHub: {e}")
    else:
        log("🐱 GitHub: Bỏ qua (limit=0)")

    # ── arXiv Papers (dùng keywords) ──
    log(f"📄 [3/5] Đang lấy {arxiv_limit} paper từ arXiv...")
    arxiv_articles = []
    if arxiv_limit > 0:
        try:
            # Dùng keyword đầu tiên cho arXiv query
            arxiv_query = keywords_string.split(" OR ")[0] if keywords_string else "artificial intelligence"
            arxiv_articles = fetch_arxiv_papers(query=arxiv_query, max_results=arxiv_limit)
            if not arxiv_articles:
                log(f"📄 arXiv: Không tìm thấy paper cho '{arxiv_query}' — bỏ qua (không fallback)")
            else:
                log(f"📄 arXiv: Lấy được {len(arxiv_articles)} papers")
        except Exception as e:
            log(f"⚠️ Lỗi arXiv: {e}")
    else:
        log("📄 arXiv: Bỏ qua (limit=0)")

    # ── Google News RSS (đa ngôn ngữ, đa chủ đề) ──
    log(f"🌐 [4/5] Đang lấy {gnews_limit} tin từ Google News...")
    gnews_articles = []
    if gnews_limit > 0:
        try:
            gnews_articles = fetch_google_news(keywords=keywords_string, limit=gnews_limit)
            if not gnews_articles:
                log(f"🌐 Google News: Không tìm thấy tin cho keywords hiện tại")
            else:
                log(f"🌐 Google News: Lấy được {len(gnews_articles)} bài")
        except Exception as e:
            log(f"⚠️ Lỗi Google News: {e}")
    else:
        log("🌐 Google News: Bỏ qua (limit=0)")

    # ── Bing News RSS (đa ngôn ngữ, đa chủ đề) ──
    log(f"🟦 [5/5] Đang lấy {bing_limit} tin từ Bing News...")
    bing_articles = []
    if bing_limit > 0:
        try:
            bing_articles = fetch_bing_news(keywords=keywords_string, limit=bing_limit)
            if not bing_articles:
                log(f"🟦 Bing News: Không tìm thấy tin cho keywords hiện tại")
            else:
                log(f"🟦 Bing News: Lấy được {len(bing_articles)} bài")
        except Exception as e:
            log(f"⚠️ Lỗi Bing News: {e}")
    else:
        log("🟦 Bing News: Bỏ qua (limit=0)")

    # Tổng hợp + báo cáo từng nguồn
    all_articles = news_articles + github_articles + arxiv_articles + gnews_articles + bing_articles
    total = len(all_articles)
    log(f"📊 Tổng cộng: {total} bài từ tất cả nguồn")
    # Báo cáo nguồn nào không có tin
    source_report = {
        "NewsAPI": len(news_articles), "GitHub": len(github_articles),
        "arXiv": len(arxiv_articles), "Google News": len(gnews_articles), "Bing News": len(bing_articles)
    }
    for name, count in source_report.items():
        if count == 0:
            log(f"ℹ️ {name}: Không có tin phù hợp keyword — sẽ hiện hot trending của nguồn nếu có")

    if not all_articles:
        log("❌ Không lấy được tin nào. Dừng.")
        return 0

    # ═════════════════════════════════════════════════════
    # BƯỚC 2: Xử lý + Lưu từng bài
    # ═════════════════════════════════════════════════════
    processed_count = 0
    skipped_count = 0

    news_urls = [a.get("url", "") for a in news_articles]
    github_urls = [a.get("url", "") for a in github_articles]
    arxiv_urls = [a.get("url", "") for a in arxiv_articles]
    gnews_urls = [a.get("url", "") for a in gnews_articles]
    bing_urls = [a.get("url", "") for a in bing_articles]

    for i, article in enumerate(all_articles):
        title_short = truncate(article['title'], 50)

        if article_exists(article.get("url", "")):
            skipped_count += 1
            # Cập nhật stars/trending cho bài đã có (đặc biệt GitHub)
            src = article.get("source_type", "newsapi")
            if src == "github":
                st = article.get("stars_today", 0)
                hs = article.get("hot_score", 0)
                ts = st if st > 0 else hs
                update_article_scores(article.get("url", ""), st, ts)
            log(f"⏭️ [{i+1}/{total}] Cập nhật: {title_short}")
            continue

        if article.get("source_type") == "newsapi":
            scores = get_discussion_score(article["title"])
            article["hot_score"] = scores["hot_score"]
            article["comments_count"] = scores["comments_count"]

        log(f"🤖 [{i+1}/{total}] Đang xử lý: {title_short}")
        
        # Create list from string "A OR B OR C"
        active_keywords_list = [kw.strip() for kw in keywords_string.split(" OR ") if kw.strip()] if keywords_string else []
        # Retry AI summarization nếu bị rate limit
        ai_result = None
        for attempt in range(3):
            ai_result = summarize_article(
                title=article["title"],
                description=article.get("description", ""),
                active_keywords_list=active_keywords_list,
                api_key=user_api_key
            )
            if ai_result["summary_vi"] != "Không thể tóm tắt bài này.":
                break
            if attempt < 2:
                log(f"  ⏳ Rate limit, chờ 8s rồi thử lại...")
                time.sleep(8)
        
        article["summary_vi"] = ai_result["summary_vi"]
        article["topic"] = ai_result["topic"]
        article["ai_impact"] = ai_result["impact_score"]

        source_type = article.get("source_type", "newsapi")
        if source_type == "github":
            stars_today = article.get("stars_today", 0)
            total_stars = article.get("hot_score", 0)
            # Search API không có stars_today → dùng total stars
            trending = stars_today if stars_today > 0 else total_stars
        elif source_type == "newsapi":
            trending = article.get("hot_score", 0) + article.get("comments_count", 0) * 2
        elif source_type == "arxiv":
            trending = ai_result["impact_score"] * 10
        else:
            trending = article.get("hot_score", 0)
        article["trending_score"] = trending

        save_article(article)
        processed_count += 1
        log(f"✅ [{i+1}/{total}] Đã lưu! (Trending: {trending}) — {title_short}")

        if i < total - 1:
            time.sleep(2)

    # ═════════════════════════════════════════════════════
    # BƯỚC 3: Dọn dẹp bài cũ
    # ═════════════════════════════════════════════════════
    log("🧹 Đang dọn dẹp bài cũ...")
    d1 = delete_stale_by_source("newsapi", news_urls)
    if d1: log(f"🗑️ Đã xóa {d1} bài NewsAPI cũ")
    d2 = delete_stale_by_source("github", github_urls)
    if d2: log(f"🗑️ Đã xóa {d2} bài GitHub cũ")
    d3 = delete_stale_by_source("arxiv", arxiv_urls)
    if d3: log(f"🗑️ Đã xóa {d3} bài arXiv cũ")
    d4 = delete_stale_by_source("gnews", gnews_urls)
    if d4: log(f"🗑️ Đã xóa {d4} bài Google News cũ")
    d5 = delete_stale_by_source("bingnews", bing_urls)
    if d5: log(f"🗑️ Đã xóa {d5} bài Bing News cũ")
    total_deleted = d1 + d2 + d3 + d4 + d5
    log(f"🧹 Dọn xong: Xóa {total_deleted} bài cũ (giữ favorites)")
    log(f"🎉 Hoàn thành! Xử lý {processed_count} bài mới, bỏ qua {skipped_count} bài trùng, xóa {total_deleted} bài cũ.")
    return processed_count


if __name__ == "__main__":
    process_news()
