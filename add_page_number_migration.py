#!/usr/bin/env python3
"""
Migration script to add page_number column to res_chunks table
Run this script to update existing database schema
"""

import sqlite3
import sys
import os

def migrate_page_number():
    """Add page_number column to res_chunks table if it doesn't exist"""
    
    db_path = "user_database.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database file not found: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if page_number column already exists
        cursor.execute("PRAGMA table_info(res_chunks)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'page_number' in columns:
            print("✅ page_number column already exists in res_chunks table")
            return True
        
        print("🔄 Adding page_number column to res_chunks table...")
        
        # Add the column
        cursor.execute("ALTER TABLE res_chunks ADD COLUMN page_number INTEGER")
        
        # Create index for better performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_res_chunks_page ON res_chunks(page_number)")
        
        conn.commit()
        conn.close()
        
        print("✅ Successfully added page_number column to res_chunks table")
        print("✅ Created index idx_res_chunks_page for performance")
        return True
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting page_number migration...")
    
    if migrate_page_number():
        print("🎉 Migration completed successfully!")
        sys.exit(0)
    else:
        print("💥 Migration failed!")
        sys.exit(1)
