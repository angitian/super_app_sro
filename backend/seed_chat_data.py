import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.database.connection import DBConnection

def seed_chat_data():
    """Seed mock chat data into real database for testing"""
    print('🌱 Seeding chat data into database...')
    
    db = DBConnection()
    
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check existing tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            required_tables = ['core_projects', 'sources', 'chat_threads', 'chat_thread_sources']
            missing_tables = [t for t in required_tables if t not in tables]
            
            if missing_tables:
                print(f"❌ Missing tables: {missing_tables}")
                return False
            
            # Insert test projects if needed
            cursor.execute("SELECT COUNT(*) FROM core_projects WHERE id IN (1, 2, 3)")
            project_count = cursor.fetchone()[0]
            
            if project_count < 3:
                print("📁 Creating test projects...")
                cursor.execute("""
                    INSERT OR IGNORE INTO core_projects (id, project_name, user_id, objective, status, created_at) VALUES 
                    (1, 'AI Research', 1, 'Research on Artificial Intelligence and Machine Learning', 'active', datetime('now')),
                    (2, 'Medical Studies', 1, 'Medical and Healthcare Research Studies', 'active', datetime('now')),
                    (3, 'Climate Change', 1, 'Climate Change and Environmental Research', 'active', datetime('now'))
                """)
            
            # Insert test sources if needed
            cursor.execute("SELECT COUNT(*) FROM sources WHERE id IN (1001, 1002, 1003, 2001, 2002, 2003, 3001, 3002, 3003)")
            source_count = cursor.fetchone()[0]
            
            if source_count < 9:
                print("📄 Creating test sources...")
                cursor.execute("""
                    INSERT OR IGNORE INTO sources (id, user_id, project_id, filename, status, metadata_json, created_at) VALUES
                    (1001, 1, 1, 'AI_Fundamentals.pdf', 'completed', '{"title": "AI Fundamentals", "pages": 50}', datetime('now', '-7 days')),
                    (1002, 1, 1, 'Machine_Learning_Basics.pdf', 'completed', '{"title": "Machine Learning Basics", "pages": 60}', datetime('now', '-6 days')),
                    (1003, 1, 1, 'Deep_Learning_Advanced.pdf', 'completed', '{"title": "Deep Learning Advanced", "pages": 80}', datetime('now', '-5 days')),
                    (2001, 1, 2, 'Medical_AI_Review.pdf', 'completed', '{"title": "Medical AI Review", "pages": 70}', datetime('now', '-7 days')),
                    (2002, 1, 2, 'Healthcare_Analytics.pdf', 'completed', '{"title": "Healthcare Analytics", "pages": 56}', datetime('now', '-6 days')),
                    (2003, 1, 2, 'Clinical_Research.pdf', 'completed', '{"title": "Clinical Research", "pages": 64}', datetime('now', '-5 days')),
                    (3001, 1, 3, 'Climate_Modeling.pdf', 'completed', '{"title": "Climate Modeling", "pages": 90}', datetime('now', '-7 days')),
                    (3002, 1, 3, 'Global_Warming.pdf', 'completed', '{"title": "Global Warming", "pages": 76}', datetime('now', '-6 days')),
                    (3003, 1, 3, 'Environmental_AI.pdf', 'completed', '{"title": "Environmental AI", "pages": 66}', datetime('now', '-5 days'))
                """)
            
            # Insert chat threads
            print("💬 Creating chat threads...")
            cursor.execute("""
                INSERT OR IGNORE INTO chat_threads (id, title, created_at) VALUES 
                (1, 'AI ในการวินิจฉัยทางการแพทย์', datetime('now', '-2 days')),
                (2, 'Machine Learning สำหรับพยากรณ์สภาพอากาศ', datetime('now', '-1 day')),
                (3, 'การวิเคราะห์ข้ามโดเมนวิจัย', datetime('now', '-3 hours')),
                (4, 'ปัญญาประดิษฐ์กับการดูแลสุขภาพ', datetime('now', '-5 hours')),
                (5, 'เทคนิค Deep Learning ขั้นสูง', datetime('now', '-1 hour'))
            """)
            
            # Insert thread-source mappings (cross-project)
            print("🔗 Creating thread-source mappings...")
            cursor.execute("""
                INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id, created_at) VALUES
                (1, 1001, datetime('now', '-2 days')),
                (1, 1002, datetime('now', '-2 days')),
                (1, 2001, datetime('now', '-2 days')),
                (1, 2002, datetime('now', '-2 days')),
                (2, 1003, datetime('now', '-1 day')),
                (2, 3001, datetime('now', '-1 day')),
                (2, 3002, datetime('now', '-1 day')),
                (3, 1001, datetime('now', '-3 hours')),
                (3, 2002, datetime('now', '-3 hours')),
                (3, 3003, datetime('now', '-3 hours')),
                (4, 1001, datetime('now', '-5 hours')),
                (4, 2001, datetime('now', '-5 hours')),
                (4, 2003, datetime('now', '-5 hours')),
                (5, 1002, datetime('now', '-1 hour')),
                (5, 1003, datetime('now', '-1 hour'))
            """)
            
            conn.commit()
            
            # Verify data
            cursor.execute("SELECT COUNT(*) FROM core_projects WHERE id IN (1, 2, 3)")
            projects = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM sources WHERE id IN (1001, 1002, 1003, 2001, 2002, 2003, 3001, 3002, 3003)")
            sources = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chat_threads")
            threads = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chat_thread_sources")
            thread_sources = cursor.fetchone()[0]
            
            print('✅ Chat data seeding completed!')
            print(f"   📁 Projects: {projects}")
            print(f"   📄 Sources: {sources}")
            print(f"   💬 Threads: {threads}")
            print(f"   🔗 Thread Sources: {thread_sources}")
            
            # Show thread details
            cursor.execute("""
                SELECT ct.id, ct.title, ct.created_at, COUNT(cts.source_id) as source_count
                FROM chat_threads ct
                LEFT JOIN chat_thread_sources cts ON ct.id = cts.thread_id
                GROUP BY ct.id, ct.title, ct.created_at
                ORDER BY ct.created_at DESC
            """)
            
            threads_info = cursor.fetchall()
            print(f"\n📋 Thread Details:")
            for thread in threads_info:
                print(f"   - [{thread[0]}] {thread[1]} ({thread[3]} sources) - {thread[2]}")
            
            return True
            
    except Exception as e:
        print(f"❌ Seeding error: {e}")
        return False

if __name__ == "__main__":
    seed_chat_data()
