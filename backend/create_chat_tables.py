import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.database.connection import DBConnection

def create_chat_tables_and_data():
    """Create missing chat tables and insert test data"""
    print("🔧 Creating chat tables and data...")
    
    db = DBConnection()
    
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check existing tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            print(f"Existing tables: {tables}")
            
            # Create chat_threads table if missing
            if 'chat_threads' not in tables:
                print("📋 Creating chat_threads table...")
                cursor.execute("""
                    CREATE TABLE chat_threads (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                print("✅ chat_threads table created")
            
            # Create chat_thread_sources table if missing
            if 'chat_thread_sources' not in tables:
                print("📋 Creating chat_thread_sources table...")
                cursor.execute("""
                    CREATE TABLE chat_thread_sources (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        thread_id INTEGER NOT NULL,
                        source_id INTEGER NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(thread_id, source_id)
                    )
                """)
                
                # Create indexes
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_thread ON chat_thread_sources(thread_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_source ON chat_thread_sources(source_id)")
                print("✅ chat_thread_sources table created")
            
            # Check if chat_threads exists and has data
            if 'chat_threads' in tables:
                cursor.execute("SELECT COUNT(*) FROM chat_threads")
                thread_count = cursor.fetchone()[0]
                
                if thread_count == 0:
                    print("💬 Creating sample chat threads...")
                    cursor.execute("""
                        INSERT INTO chat_threads (id, title, created_at) VALUES 
                        (1, 'AI ในการวินิจฉัยทางการแพทย์', datetime('now', '-2 days')),
                        (2, 'Machine Learning สำหรับพยากรณ์สภาพอากาศ', datetime('now', '-1 day')),
                        (3, 'การวิเคราะห์ข้ามโดเมนวิจัย', datetime('now', '-3 hours')),
                        (4, 'ปัญญาประดิษฐ์กับการดูแลสุขภาพ', datetime('now', '-5 hours')),
                        (5, 'เทคนิค Deep Learning ขั้นสูง', datetime('now', '-1 hour'))
                    """)
                    print("✅ Sample chat threads created")
            
            # Check if sources exist and get available source IDs
            if 'sources' in tables:
                cursor.execute("SELECT id FROM sources LIMIT 10")
                available_sources = [row[0] for row in cursor.fetchall()]
                
                if available_sources:
                    print(f"📄 Found {len(available_sources)} sources, creating thread-source mappings...")
                    
                    # Create thread-source mappings
                    mappings = [
                        (1, available_sources[0]), (1, available_sources[1]),  # Thread 1
                        (2, available_sources[2]), (2, available_sources[1]),  # Thread 2
                        (3, available_sources[0]), (3, available_sources[2]),  # Thread 3
                        (4, available_sources[0]), (4, available_sources[1]),  # Thread 4
                        (5, available_sources[2]), (5, available_sources[1]),  # Thread 5
                    ]
                    
                    cursor.executemany("""
                        INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id, created_at) VALUES 
                        (?, ?, datetime('now'))
                    """, mappings)
                    
                    print('✅ Created thread-source mappings')
                else:
                    print("⚠️ No sources found, creating mock mappings...")
                    # Create mock mappings with dummy source IDs
                    mock_mappings = [
                        (1, 1001), (1, 1002),  # Thread 1
                        (2, 1003), (2, 1002),  # Thread 2
                        (3, 1001), (3, 1003),  # Thread 3
                        (4, 1001), (4, 1002),  # Thread 4
                        (5, 1003), (5, 1002),  # Thread 5
                    ]
                    
                    cursor.executemany("""
                        INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id, created_at) VALUES 
                        (?, ?, datetime('now'))
                    """, mock_mappings)
                    
                    print(f"✅ Created {len(mock_mappings)} mock thread-source mappings")
            else:
                print("⚠️ Sources table not found, creating mock mappings...")
                # Create mock mappings anyway
                mock_mappings = [
                    (1, 1001), (1, 1002),  # Thread 1
                    (2, 1003), (2, 1002),  # Thread 2
                    (3, 1001), (3, 1003),  # Thread 3
                    (4, 1001), (4, 1002),  # Thread 4
                    (5, 1003), (5, 1002),  # Thread 5
                ]
                
                cursor.executemany("""
                    INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id, created_at) VALUES 
                    (?, ?, datetime('now'))
                """, mock_mappings)
                
                print(f"✅ Created {len(mock_mappings)} mock thread-source mappings")
            
            conn.commit()
            
            # Verify data
            cursor.execute("SELECT COUNT(*) FROM chat_threads")
            threads = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chat_thread_sources")
            thread_sources = cursor.fetchone()[0]
            
            print(f"\n🎉 Chat system setup completed!")
            print(f"   💬 Chat Threads: {threads}")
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
                print(f"   - [{thread[0]}] {thread[1]} ({thread[3]} sources)")
            
            return True
            
    except Exception as e:
        print(f"❌ Error creating chat tables: {e}")
        return False

if __name__ == "__main__":
    create_chat_tables_and_data()
