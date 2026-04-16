# ============================================================
# APP/SERVICES/AI_SERVICE.PY — Tóm tắt và phân loại bằng Groq AI
# ============================================================
# "Nhân viên số 3" — chuyên gia tóm tắt bằng AI
# ============================================================

import json
from groq import Groq
from app.config import GROQ_API_KEY, AI_MODEL, AI_TEMPERATURE, AI_MAX_TOKENS

client = Groq(api_key=GROQ_API_KEY)

def summarize_article(title, description, active_keywords_list=None, api_key=None):
    """
    Dùng AI để:
    1. Tóm tắt bài báo (tiếng Việt)
    2. Phân loại chủ đề (CHỈ ĐƯỢC CHỌN TỪ TỪ KHOÁ CỦA USER MÀ BÀI VIẾT NÓI ĐẾN)
    3. Chấm điểm tác động (1-10)

    Trả về:
        dict: {"summary_vi": str, "topic": str, "impact_score": int}
    """
    # Nếu có custom key từ DB, dùng client riêng
    current_client = client
    if api_key:
        try:
            current_client = Groq(api_key=api_key)
        except Exception as e:
            print(f"⚠️ Lỗi khởi tạo custom Groq client: {e}")
            current_client = client

    # Chuẩn bị danh sách keyword cho prompt
    keyword_prompt = ""
    if active_keywords_list and len(active_keywords_list) > 0:
        kw_str = ", ".join([f'"{k}"' for k in active_keywords_list])
        keyword_prompt = f"""
2. Categorize into a SHORT topic label. YOU MUST STRICTLY PICK EXACTLY ONE KEYWORD FROM THIS LIST THAT BEST MATCHES THE ARTICLE: [{kw_str}]. 
   Do NOT invent new topics. If the article doesn't fit any keyword in the list, use "Tin khác" as the topic.
"""
    else:
        keyword_prompt = """
2. Categorize into a SHORT topic label (1-3 words, Vietnamese) that best describes this article's subject (e.g. "Bóng đá", "Công nghệ").
"""

    prompt = f"""
You are a multilingual news analyst. Given the following article:

Title: {title}
Description: {description}

Please do 3 things:
1. Write a 2-3 sentence summary in Vietnamese (tiếng Việt).
{keyword_prompt}
3. Rate the impact/importance of this news from 1 to 10:
   - 1-3: Minor news, small updates
   - 4-6: Notable news, worth attention
   - 7-9: Major news, significant impact
   - 10: Revolutionary, game-changing news

Respond ONLY in this JSON format:
{{"summary_vi": "...", "topic": "...", "impact_score": 5}}
"""
    try:
        response = current_client.chat.completions.create(
            model=AI_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful AI news summarizer. Always respond in valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=AI_TEMPERATURE,
            max_tokens=AI_MAX_TOKENS,
        )

        raw_text = response.choices[0].message.content

        # Làm sạch response (bỏ ``` nếu có)
        if "```json" in raw_text:
            raw_text = raw_text.split("```json")[1].split("```")[0].strip()
        elif "```" in raw_text:
            raw_text = raw_text.split("```")[1].split("```")[0].strip()

        result = json.loads(raw_text)
        return {
            "summary_vi": result.get("summary_vi", "Không thể tóm tắt"),
            "topic": result.get("topic", "Tin khác"),
            "impact_score": result.get("impact_score", 5),    # ← MỚI
        }
    except Exception as e:
        print(f"⚠️ AI lỗi cho bài: {title[:50]}... ({e})")
        return {
            "summary_vi": "Không thể tóm tắt bài này.",
            "topic": "Tin khác",
            "impact_score": 5,    # ← MỚI (mặc định = 5 nếu AI lỗi)
        }


def suggest_keywords(topic):
    """
    Dùng AI để gợi ý 8-10 keywords liên quan đến một chủ đề bao quát.
    
    Input: "AI" → ["AI model", "GPT", "LLM", "machine learning", ...]
    Input: "Ca sĩ" → ["Vpop", "K-pop", "concert", "album mới", ...]
    """
    prompt = f"""Given the broad topic: "{topic}"

Suggest 8-10 specific search keywords related to this topic that would be useful for finding trending news articles. 
The keywords should be diverse and cover different aspects of the topic.
Keep each keyword short (1-3 words).

Respond ONLY with a JSON array of strings, nothing else.
Example: ["keyword1", "keyword2", "keyword3"]"""

    try:
        response = client.chat.completions.create(
            model=AI_MODEL,
            messages=[
                {"role": "system", "content": "You are a keyword research assistant. Always respond with a valid JSON array of strings only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=200,
        )

        raw_text = response.choices[0].message.content.strip()

        # Làm sạch
        if "```json" in raw_text:
            raw_text = raw_text.split("```json")[1].split("```")[0].strip()
        elif "```" in raw_text:
            raw_text = raw_text.split("```")[1].split("```")[0].strip()

        keywords = json.loads(raw_text)
        if isinstance(keywords, list):
            return [str(k).strip() for k in keywords if k]
        return []
    except Exception as e:
        print(f"⚠️ AI suggest lỗi: {e}")
        return []
