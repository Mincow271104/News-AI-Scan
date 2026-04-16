# ============================================================
# APP/SERVICES/GITHUB_SERVICE.PY — Lấy repo từ GitHub
# ============================================================
# 2 chế độ:
# 1. Có keywords → GitHub Search API (tìm repo theo keyword)
# 2. Không có keywords → Scrape trang Trending (mặc định)
# ============================================================

import requests
import re
from bs4 import BeautifulSoup

def _get_last_push_date(repo_name):
    """Gọi GitHub API để lấy ngày push gần nhất."""
    try:
        api_url = f"https://api.github.com/repos/{repo_name}"
        res = requests.get(api_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if res.status_code == 200:
            data = res.json()
            pushed_at = data.get("pushed_at", "")
            if pushed_at:
                return pushed_at[:19].replace("T", " ")
    except Exception:
        pass
    return ""


# ═════════════════════════════════════════════════════════════
# Chế độ 1: GitHub Search API (khi có keywords)
# ═════════════════════════════════════════════════════════════

def _search_github_repos(keywords, limit=30):
    """
    Dùng GitHub Search API để tìm repos theo keywords.
    Sắp xếp theo stars, chỉ lấy repos cập nhật gần đây.
    """
    url = "https://api.github.com/search/repositories"
    params = {
        "q": keywords,
        "sort": "stars",
        "order": "desc",
        "per_page": min(limit, 30),  # GitHub API max 30/page
    }
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/vnd.github.v3+json",
    }

    try:
        res = requests.get(url, params=params, headers=headers, timeout=15)
        if res.status_code != 200:
            print(f"  ⚠️ GitHub Search API lỗi: {res.status_code}")
            return []
        
        data = res.json()
        items = data.get("items", [])
        
        articles = []
        for repo in items[:limit]:
            name = repo.get("full_name", "")
            stars = repo.get("stargazers_count", 0)
            description = repo.get("description", "") or ""
            pushed_at = repo.get("pushed_at", "")
            if pushed_at:
                pushed_at = pushed_at[:19].replace("T", " ")
            
            print(f"  🔍 {name} → ⭐ {stars:,} stars")
            
            articles.append({
                "title": name,
                "url": repo.get("html_url", f"https://github.com/{name}"),
                "source": "GitHub Search",
                "source_type": "github",
                "description": description[:500],
                "hot_score": stars,
                "stars_today": stars,  # Search API: dùng total stars vì không có "stars today"
                "comments_count": repo.get("forks_count", 0),
                "image_url": f"https://opengraph.githubassets.com/1/{name}",
                "published_at": pushed_at,
            })
        
        return articles
    except Exception as e:
        print(f"  ⚠️ GitHub Search lỗi: {e}")
        return []


# ═════════════════════════════════════════════════════════════
# Chế độ 2: Scrape GitHub Trending (khi không có keywords)
# ═════════════════════════════════════════════════════════════

def _scrape_trending_page(language="", since="daily", max_items=25):
    """Scrape 1 trang GitHub Trending."""
    if language:
        url = f"https://github.com/trending/{language}?since={since}"
    else:
        url = f"https://github.com/trending?since={since}"

    try:
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        response.raise_for_status()
    except Exception as e:
        print(f"  ⚠️ Lỗi scrape trending ({language or 'all'}): {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    articles = []

    for repo in soup.select("article.Box-row")[:max_items]:
        name_tag = repo.select_one("h2 a")
        if not name_tag:
            continue
        name = name_tag.get("href", "").strip("/")

        desc_tag = repo.select_one("p")
        description = desc_tag.text.strip() if desc_tag else ""

        star_tag = repo.select_one("a[href*='stargazers']")
        stars = 0
        if star_tag:
            star_text = star_tag.text.strip().replace(",", "")
            stars = int(star_text) if star_text.isdigit() else 0

        stars_today = 0
        all_spans = repo.find_all("span")
        for s in all_spans:
            txt = s.get_text(strip=True)
            match = re.search(r"([\d,]+)\s+stars?\s+(today|this week|this month)", txt)
            if match:
                stars_today = int(match.group(1).replace(",", ""))
                break

        articles.append({
            "name": name,
            "url": f"https://github.com/{name}",
            "description": description,
            "stars": stars,
            "stars_today": stars_today,
        })

    return articles


def _scrape_trending_multi(limit=30):
    """Scrape từ nhiều trang trending để đủ limit."""
    seen_urls = set()
    all_repos = []

    pages = [("", "daily"), ("python", "daily"), ("javascript", "daily")]

    for lang, since in pages:
        if len(all_repos) >= limit:
            break
        label = lang or "all"
        print(f"  🔍 Đang scrape GitHub Trending ({label})...")
        repos = _scrape_trending_page(language=lang, since=since, max_items=30)
        for repo in repos:
            if repo["url"] not in seen_urls and len(all_repos) < limit:
                seen_urls.add(repo["url"])
                all_repos.append(repo)

    articles = []
    for repo in all_repos:
        pushed_at = _get_last_push_date(repo["name"])
        if pushed_at:
            print(f"  📅 {repo['name']} → ⭐ +{repo['stars_today']} stars")

        articles.append({
            "title": repo["name"],
            "url": repo["url"],
            "source": "GitHub Trending",
            "source_type": "github",
            "description": repo["description"],
            "hot_score": repo["stars"],
            "stars_today": repo["stars_today"],
            "comments_count": 0,
            "image_url": f"https://opengraph.githubassets.com/1/{repo['name']}",
            "published_at": pushed_at,
        })

    return articles


# ═════════════════════════════════════════════════════════════
# Entry point chính
# ═════════════════════════════════════════════════════════════

def fetch_github_trending(language="python", limit=10, keywords=None):
    """
    Lấy repos từ GitHub:
    - Có keywords → Search API (tìm repo theo keyword)
    - Không keywords → Scrape Trending (mặc định)
    - Fallback: nếu Search trả 0 → dùng Trending
    """
    if keywords:
        print(f"  🔑 GitHub: Tìm theo keywords '{keywords[:50]}...'")
        articles = _search_github_repos(keywords, limit=limit)
        if articles:
            print(f"✅ GitHub Search: {len(articles)}/{limit} repos!")
            return articles
        else:
            print(f"  ⚠️ Không tìm thấy repo theo keyword — bỏ qua (không fallback)")
            return []

    # Không có keywords → scrape trending
    articles = _scrape_trending_multi(limit=limit)
    print(f"✅ GitHub Trending: {len(articles)}/{limit} repos!")
    return articles
