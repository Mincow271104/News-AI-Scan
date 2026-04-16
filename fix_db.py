import os
import sys

# Thêm đường dẫn thư mục hiện tại để Python hiểu module app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from app.models.article import get_connection
except ImportError as e:
    print(f"Lỗi import: {e}")
    sys.exit(1)

def fix_github_articles():
    conn = get_connection()
    if not conn:
        print("Không kết nối được database!")
        return
    
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM articles WHERE source_type='github'")
        conn.commit()
        print("✅ Đã xóa bài viết GitHub cũ thành công!")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    fix_github_articles()
