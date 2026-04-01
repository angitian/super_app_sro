import sqlite3
import os

db_path = "backend/user_database.db"
if not os.path.exists(db_path):
    print(f"Error: {db_path} not found")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get existing columns for res_chunks
cursor.execute("PRAGMA table_info(res_chunks)")
existing_cols = [col[1] for col in cursor.fetchall()]

if 'page_number' not in existing_cols:
    cursor.execute("ALTER TABLE res_chunks ADD COLUMN page_number INTEGER")
    print("Added page_number column to res_chunks")
    
    # Update some sample data for testing
    # Sources 1001, 1002, 1003
    cursor.execute("UPDATE res_chunks SET page_number = 1 WHERE source_id = 1001 AND chunk_index = 0")
    cursor.execute("UPDATE res_chunks SET page_number = 2 WHERE source_id = 1001 AND chunk_index = 1")
    cursor.execute("UPDATE res_chunks SET page_number = 5 WHERE source_id = 1002 AND chunk_index = 0")
    cursor.execute("UPDATE res_chunks SET page_number = 12 WHERE source_id = 1003 AND chunk_index = 0")
    
    conn.commit()
    print("Updated sample page numbers for res_chunks")
else:
    print("page_number column already exists in res_chunks")

conn.close()
