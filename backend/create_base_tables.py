import sqlite3

def create_base_tables():
    db_path = 'user_database.db'
    
    base_sql = """
-- Create core_projects table if not exists
CREATE TABLE IF NOT EXISTS core_projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_name TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    objective TEXT,
    status TEXT DEFAULT 'active',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Create sources table if not exists
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    plugin_id INTEGER DEFAULT 1,
    file_hash TEXT,
    filename TEXT,
    file_path TEXT,
    category TEXT,
    metadata_json TEXT,
    total_chunks INTEGER DEFAULT 0,
    processed_chunks INTEGER DEFAULT 0,
    status TEXT DEFAULT 'pending',
    error_msg TEXT,
    last_processed_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);

-- Create chat_threads table if not exists
CREATE TABLE IF NOT EXISTS chat_threads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Create chat_messages table if not exists
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    references_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (thread_id) REFERENCES chat_threads(id)
);
"""
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.executescript(base_sql)
        conn.commit()
        print('✅ Base tables created successfully!')
        return True
        
    except Exception as e:
        print(f'❌ Base tables error: {e}')
        conn.rollback()
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    success = create_base_tables()
    if success:
        print('🎉 Base tables ready! Now run seed_data.py')
