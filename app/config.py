# ============================================================
# APP/CONFIG.PY — Cấu hình chung cho toàn bộ project
# ============================================================
# File này giống như "bảng công tắc" của cả nhà.
# Tất cả file khác đều đến đây để lấy thông tin cần thiết.
# ============================================================

import os
from dotenv import load_dotenv
load_dotenv()
# ── API Keys ───────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
# ── Database Config ────────────────────────────────────────
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "ai_news_db"),
}
# ── Groq AI Config ─────────────────────────────────────────
AI_MODEL = "llama-3.3-70b-versatile"
AI_TEMPERATURE = 0.3       # Thấp = chính xác hơn (tóm tắt cần chính xác)
AI_MAX_TOKENS = 500
# ── News Config ────────────────────────────────────────────
NEWS_KEYWORDS = "artificial intelligence OR AI model OR GPT OR Gemini OR LLM OR machine learning OR Claude OR OpenClaw OR DeepSeek OR Agent Skills"
NEWS_LANGUAGE = ""  # Rỗng = tất cả ngôn ngữ (hỗ trợ keyword đa ngôn ngữ)
NEWS_PAGE_SIZE = 100
