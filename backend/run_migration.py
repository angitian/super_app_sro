import sqlite3
import os

def run_migration():
    # Path to actual database used by backend
    db_path = r'E:\super_app_sro\data\master_vault.db'
    
    # Check if database exists
    if not os.path.exists(db_path):
        print(f'❌ Database not found at {db_path}')
        return False
    
    print(f'Found database at {db_path}')
    
    # Migration SQL
    migration_sql = """
-- Create new mapping table for thread sources
CREATE TABLE IF NOT EXISTS chat_thread_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (thread_id) REFERENCES chat_threads(id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    UNIQUE(thread_id, source_id)
);

-- Create new chat_threads table without project_id (if not already done)
CREATE TABLE IF NOT EXISTS chat_threads_temp AS SELECT id, title, created_at FROM chat_threads;
DROP TABLE IF EXISTS chat_threads;
ALTER TABLE chat_threads_temp RENAME TO chat_threads;

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_thread ON chat_thread_sources(thread_id);
CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_source ON chat_thread_sources(source_id);
"""
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Execute migration
        print('Executing migration...')
        cursor.executescript(migration_sql)
        conn.commit()
        print('✅ Migration completed successfully!')
        
        # Verify new table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_thread_sources'")
        if cursor.fetchone():
            print('✅ chat_thread_sources table created successfully!')
            
            # Check table structure
            cursor.execute("PRAGMA table_info(chat_thread_sources)")
            columns = cursor.fetchall()
            print('Table structure:')
            for col in columns:
                print(f'  - {col[1]} ({col[2]})')
        else:
            print('❌ chat_thread_sources table not found')
            return False
            
        return True
        
    except Exception as e:
        print(f'❌ Migration error: {e}')
        conn.rollback()
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    success = run_migration()
    if success:
        print('\n🎉 Migration completed! Please restart the backend server.')
    else:
        print('\n❌ Migration failed! Please check the error above.')
