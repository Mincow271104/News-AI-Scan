# ============================================================
# APP/SERVICES/REDDIT_SERVICE.PY — Lấy tin từ Reddit
# ============================================================

import praw
from datetime import datetime

def fetch_reddit_posts(client_id, client_secret, limit=30):
    """
    Lấy bài viết hot từ các subreddit về AI.

    Tham số:
        client_id: Reddit API client ID (từ apps.reddit.com)
        client_secret: Reddit API secret
        limit: Tổng số bài lấy (chia đều cho các subreddit)

    Trả về: list[dict] — Danh sách bài viết đã chuẩn hóa
    """

    # Danh sách subreddit về AI
    subreddits = ["artificial", "MachineLearning", "ChatGPT", "OpenAI", "Claude","Anthropic"]

    # Tạo kết nối Reddit (read-only, không cần login)
    reddit = praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent="AI News Aggregator v1.0"
    )

    articles = []
    per_sub = max(1, limit // len(subreddits))  # Chia đều số bài

    for sub_name in subreddits:
        try:
            subreddit = reddit.subreddit(sub_name)
            for post in subreddit.hot(limit=per_sub):
                # Bỏ qua bài ghim (stickied) của moderator
                if post.stickied:
                    continue

                articles.append({
                    "title": post.title,
                    "url": post.url,
                    "source": f"r/{sub_name}",
                    "source_type": "reddit",
                    "hot_score": post.score,           # Số upvote thực
                    "comments_count": post.num_comments,
                    "description": (post.selftext[:500] if post.selftext else post.title),
                    "published_at": datetime.fromtimestamp(post.created_utc).strftime("%Y-%m-%d %H:%M:%S"),
                    "image_url": post.thumbnail if post.thumbnail.startswith("http") else "",
                })
        except Exception as e:
            print(f"⚠️ Lỗi lấy r/{sub_name}: {e}")

    print(f"✅ Reddit: Lấy được {len(articles)} bài!")
    return articles
