import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.database.connection import DBConnection

def minimal_migration():
    """Create only necessary tables for chat system"""
    print("🔧 Running minimal migration for chat system...")
    
    db = DBConnection()
    
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check existing tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            existing_tables = [row[0] for row in cursor.fetchall()]
            print(f"Existing tables: {existing_tables}")
            
            # Create chat_thread_sources if not exists
            if 'chat_thread_sources' not in existing_tables:
                print("Creating chat_thread_sources table...")
                cursor.execute("""
                    CREATE TABLE chat_thread_sources (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        thread_id INTEGER NOT NULL,
                        source_id INTEGER NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(thread_id, source_id)
                    )
                """)
                print("✅ chat_thread_sources created")
            
            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_thread ON chat_thread_sources(thread_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_source ON chat_thread_sources(source_id)")
            
            # Check if core tables exist
            if 'core_projects' not in existing_tables:
                print("❌ core_projects table missing - cannot proceed")
                return False
            
            if 'sources' not in existing_tables:
                print("❌ sources table missing - cannot proceed")
                return False
                
            if 'chat_threads' not in existing_tables:
                print("❌ chat_threads table missing - cannot proceed")
                return False
            
            # Insert minimal test data if needed
            cursor.execute("SELECT COUNT(*) FROM core_projects WHERE id IN (1, 2, 3)")
            project_count = cursor.fetchone()[0]
            
            if project_count == 0:
                print("📁 Creating minimal test projects...")
                cursor.execute("""
                    INSERT INTO core_projects (id, project_name, user_id, objective, status) VALUES 
                    (1, 'AI Research', 1, 'AI Research', 'active'),
                    (2, 'Medical Studies', 1, 'Medical Research', 'active'),
                    (3, 'Climate Change', 1, 'Climate Research', 'active')
                """)
            
            cursor.execute("SELECT COUNT(*) FROM sources WHERE id IN (1001, 1002, 2001, 2002, 3001, 3002)")
            source_count = cursor.fetchone()[0]
            
            if source_count == 0:
                print("📄 Creating minimal test sources...")
                cursor.execute("""
                    INSERT INTO sources (id, user_id, project_id, filename, status, metadata_json) VALUES
                    (1001, 1, 1, 'AI_Fundamentals.pdf', 'completed', '{"title": "AI Fundamentals"}'),
                    (1002, 1, 1, 'ML_Basics.pdf', 'completed', '{"title": "ML Basics"}'),
                    (2001, 1, 2, 'Medical_AI.pdf', 'completed', '{"title": "Medical AI"}'),
                    (2002, 1, 2, 'Healthcare.pdf', 'completed', '{"title": "Healthcare"}'),
                    (3001, 1, 3, 'Climate_Modeling.pdf', 'completed', '{"title": "Climate Modeling"}'),
                    (3002, 1, 3, 'Global_Warming.pdf', 'completed', '{"title": "Global Warming"}')
                """)
            
            cursor.execute("SELECT COUNT(*) FROM chat_threads")
            thread_count = cursor.fetchone()[0]
            
            if thread_count == 0:
                print("💬 Creating minimal test threads...")
                cursor.execute("""
                    INSERT INTO chat_threads (id, title, created_at) VALUES 
                    (1, 'AI in Medicine', datetime('now', '-1 day')),
                    (2, 'Climate Prediction', datetime('now', '-2 hours'))
                """)
            
            cursor.execute("SELECT COUNT(*) FROM chat_thread_sources")
            mapping_count = cursor.fetchone()[0]
            
            if mapping_count == 0:
                print("🔗 Creating thread-source mappings...")
                cursor.execute("""
                    INSERT INTO chat_thread_sources (thread_id, source_id, created_at) VALUES
                    (1, 1001, datetime('now', '-1 day')),
                    (1, 2001, datetime('now', '-1 day')),
                    (2, 1002, datetime('now', '-2 hours')),
                    (2, 3001, datetime('now', '-2 hours'))
                """)
            
            conn.commit()
            
            # Verify
            cursor.execute("SELECT COUNT(*) FROM core_projects WHERE id IN (1, 2, 3)")
            projects = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM sources WHERE id IN (1001, 1002, 2001, 2002, 3001, 3002)")
            sources = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chat_threads")
            threads = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chat_thread_sources")
            thread_sources = cursor.fetchone()[0]
            
            print('✅ Minimal migration completed!')
            print(f"   📁 Projects: {projects}")
            print(f"   📄 Sources: {sources}")
            print(f"   💬 Threads: {threads}")
            print(f"   🔗 Thread Sources: {thread_sources}")
            
            return True
            
    except Exception as e:
        print(f"❌ Migration error: {e}")
        return False

if __name__ == "__main__":
    minimal_migration()
