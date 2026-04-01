import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.database.connection import DBConnection

def check_and_migrate():
    """Check database and run migration if needed"""
    print("🔍 Checking database structure...")
    
    db = DBConnection()
    
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check existing tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            print(f"Found tables: {tables}")
            
            # Check if chat_thread_sources exists
            if 'chat_thread_sources' in tables:
                print("✅ chat_thread_sources already exists")
            else:
                print("❌ chat_thread_sources NOT found - running migration...")
                
                # Create chat_thread_sources table
                cursor.execute("""
                    CREATE TABLE chat_thread_sources (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        thread_id INTEGER NOT NULL,
                        source_id INTEGER NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (thread_id) REFERENCES chat_threads(id) ON DELETE CASCADE,
                        FOREIGN KEY (source_id) REFERENCES sources(id),
                        UNIQUE(thread_id, source_id)
                    )
                """)
                
                # Create indexes
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_thread ON chat_thread_sources(thread_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_source ON chat_thread_sources(source_id)")
                
                print("✅ chat_thread_sources created successfully")
            
            # Check chat_threads structure
            cursor.execute("PRAGMA table_info(chat_threads)")
            chat_threads_cols = [row[1] for row in cursor.fetchall()]
            print(f"chat_threads columns: {chat_threads_cols}")
            
            # Remove project_id and selected_source_ids if they exist
            if 'project_id' in chat_threads_cols:
                print("⚠️ chat_threads still has project_id - need to recreate table")
                # Drop and recreate without project_id
                cursor.execute("ALTER TABLE chat_threads RENAME TO chat_threads_old")
                cursor.execute("""
                    CREATE TABLE chat_threads (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("INSERT INTO chat_threads (id, title, created_at) SELECT id, title, created_at FROM chat_threads_old")
                cursor.execute("DROP TABLE chat_threads_old")
                print("✅ chat_threads structure updated")
            
            conn.commit()
            print("🎉 Database migration completed successfully!")
            
    except Exception as e:
        print(f"❌ Migration error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    check_and_migrate()
