import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.database.connection import DBConnection

def seed_test_data():
    """Seed test data for cross-project chat testing"""
    print('🌱 Seeding test data...')
    
    db = DBConnection()
    
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if data already exists
            cursor.execute("SELECT COUNT(*) FROM core_projects WHERE id IN (1, 2, 3)")
            project_count = cursor.fetchone()[0]
            
            if project_count >= 3:
                print("✅ Test data already exists")
                return True
            
            # Insert test projects
            print("📁 Creating test projects...")
            cursor.execute("""
                INSERT OR IGNORE INTO core_projects (id, project_name, user_id, objective, status, created_at) VALUES 
                (1, 'AI Research', 1, 'Research on Artificial Intelligence and Machine Learning', 'active', datetime('now')),
                (2, 'Medical Studies', 1, 'Medical and Healthcare Research Studies', 'active', datetime('now')),
                (3, 'Climate Change', 1, 'Climate Change and Environmental Research', 'active', datetime('now'))
            """)
            
            # Insert test sources
            print("📄 Creating test sources...")
            cursor.execute("""
                INSERT OR IGNORE INTO sources (id, user_id, project_id, filename, status, metadata_json) VALUES
                (1001, 1, 1, 'AI_Fundamentals.pdf', 'completed', '{"ai_title": "AI Fundamentals", "pages": 50}'),
                (1002, 1, 1, 'Machine_Learning_Basics.pdf', 'completed', '{"ai_title": "Machine Learning Basics", "pages": 60}'),
                (1003, 1, 1, 'Deep_Learning_Advanced.pdf', 'completed', '{"ai_title": "Deep Learning Advanced", "pages": 80}'),
                (2001, 1, 2, 'Medical_AI_Review.pdf', 'completed', '{"ai_title": "Medical AI Review", "pages": 70}'),
                (2002, 1, 2, 'Healthcare_Analytics.pdf', 'completed', '{"ai_title": "Healthcare Analytics", "pages": 56}'),
                (2003, 1, 2, 'Clinical_Research.pdf', 'completed', '{"ai_title": "Clinical Research", "pages": 64}'),
                (3001, 1, 3, 'Climate_Modeling.pdf', 'completed', '{"ai_title": "Climate Modeling", "pages": 90}'),
                (3002, 1, 3, 'Global_Warming.pdf', 'completed', '{"ai_title": "Global Warming", "pages": 76}'),
                (3003, 1, 3, 'Environmental_AI.pdf', 'completed', '{"ai_title": "Environmental AI", "pages": 66}')
            """)
            
            # Insert sample chat threads
            print("💬 Creating sample chat threads...")
            cursor.execute("""
                INSERT OR IGNORE INTO chat_threads (id, title, created_at) VALUES 
                (1, 'AI applications in medical diagnosis', datetime('now', '-2 days')),
                (2, 'Machine learning for climate prediction', datetime('now', '-1 day')),
                (3, 'Cross-domain research synthesis', datetime('now', '-3 hours'))
            """)
            
            # Insert thread sources (cross-project mapping)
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
                (3, 3003, datetime('now', '-3 hours'))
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
            
            print(f"✅ Seeding completed!")
            print(f"   📁 Projects: {projects}")
            print(f"   📄 Sources: {sources}")
            print(f"   💬 Threads: {threads}")
            print(f"   🔗 Thread Sources: {thread_sources}")
            
            return True
            
    except Exception as e:
        print(f"❌ Seeding error: {e}")
        return False

if __name__ == "__main__":
    seed_test_data()
