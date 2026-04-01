import sqlite3

def seed_data():
    # Path to actual database used by backend
    db_path = r'E:\super_app_sro\data\master_vault.db'
    
    seeding_sql = """
-- Insert test projects
INSERT OR IGNORE INTO core_projects (id, project_name, user_id, objective, status, created_at) VALUES 
(1, 'AI Research', 1, 'Research on Artificial Intelligence and Machine Learning', 'active', datetime('now')),
(2, 'Medical Studies', 1, 'Medical and Healthcare Research Studies', 'active', datetime('now')),
(3, 'Climate Change', 1, 'Climate Change and Environmental Research', 'active', datetime('now'));

-- Insert test sources
INSERT OR IGNORE INTO sources (id, user_id, project_id, filename, status, metadata_json) VALUES
(1001, 1, 1, 'AI_Fundamentals.pdf', 'completed', '{"ai_title": "AI Fundamentals", "pages": 50}'),
(1002, 1, 1, 'Machine_Learning_Basics.pdf', 'completed', '{"ai_title": "Machine Learning Basics", "pages": 60}'),
(1003, 1, 1, 'Deep_Learning_Advanced.pdf', 'completed', '{"ai_title": "Deep Learning Advanced", "pages": 80}'),
(2001, 1, 2, 'Medical_AI_Review.pdf', 'completed', '{"ai_title": "Medical AI Review", "pages": 70}'),
(2002, 1, 2, 'Healthcare_Analytics.pdf', 'completed', '{"ai_title": "Healthcare Analytics", "pages": 56}'),
(2003, 1, 2, 'Clinical_Research.pdf', 'completed', '{"ai_title": "Clinical Research", "pages": 64}'),
(3001, 1, 3, 'Climate_Modeling.pdf', 'completed', '{"ai_title": "Climate Modeling", "pages": 90}'),
(3002, 1, 3, 'Global_Warming.pdf', 'completed', '{"ai_title": "Global Warming", "pages": 76}'),
(3003, 1, 3, 'Environmental_AI.pdf', 'completed', '{"ai_title": "Environmental AI", "pages": 66}');

-- Insert sample chat threads
INSERT OR IGNORE INTO chat_threads (id, title, created_at) VALUES 
(1, 'AI applications in medical diagnosis', datetime('now', '-2 days')),
(2, 'Machine learning for climate prediction', datetime('now', '-1 day')),
(3, 'Cross-domain research synthesis', datetime('now', '-3 hours'));

-- Insert thread sources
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
(3, 3003, datetime('now', '-3 hours'));
"""
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.executescript(seeding_sql)
        conn.commit()
        print('✅ Test data seeded successfully!')
        
        # Verify data
        cursor.execute("SELECT COUNT(*) FROM core_projects")
        projects = cursor.fetchone()[0]
        print(f'Projects: {projects}')
        
        cursor.execute("SELECT COUNT(*) FROM sources")
        sources = cursor.fetchone()[0]
        print(f'Sources: {sources}')
        
        cursor.execute("SELECT COUNT(*) FROM chat_threads")
        threads = cursor.fetchone()[0]
        print(f'Threads: {threads}')
        
        cursor.execute("SELECT COUNT(*) FROM chat_thread_sources")
        thread_sources = cursor.fetchone()[0]
        print(f'Thread Sources: {thread_sources}')
        
        # Show project summary
        cursor.execute("""
            SELECT 
                p.id as project_id,
                p.project_name,
                COUNT(s.id) as file_count
            FROM core_projects p
            LEFT JOIN sources s ON p.id = s.project_id
            WHERE p.id IN (1, 2, 3)
            GROUP BY p.id, p.project_name
            ORDER BY p.id
        """)
        
        print('\nProject Summary:')
        for row in cursor.fetchall():
            print(f'  - Project {row[0]}: {row[1]} ({row[2]} files)')
            
        return True
        
    except Exception as e:
        print(f'❌ Seeding error: {e}')
        conn.rollback()
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    success = seed_data()
    if success:
        print('\n🎉 Data seeding completed! Ready for testing.')
    else:
        print('\n❌ Data seeding failed!')
