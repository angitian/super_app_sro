#!/usr/bin/env python3
"""
Update Database Schema with New Fields
Author: SRO System
Date: 2026-03-25
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from backend.core.database.connection import DBConnection

def update_schema():
    """Add new columns to res_papers table"""
    print('🔄 Updating database schema with new fields...')
    
    db = DBConnection(base_data_dir='data')
    
    # Add new columns to res_papers table
    alter_queries = [
        'ALTER TABLE res_papers ADD COLUMN abstract TEXT',
        'ALTER TABLE res_papers ADD COLUMN keywords TEXT',
        'ALTER TABLE res_papers ADD COLUMN methodology TEXT', 
        'ALTER TABLE res_papers ADD COLUMN findings TEXT',
        'ALTER TABLE res_papers ADD COLUMN conclusions TEXT'
    ]
    
    try:
        with db.get_connection(user_id=1) as conn:
            cursor = conn.cursor()
            
            for query in alter_queries:
                try:
                    cursor.execute(query)
                    print(f'✅ Executed: {query}')
                except Exception as e:
                    if 'duplicate column name' in str(e).lower():
                        print(f'⚠️ Column already exists: {query}')
                    else:
                        print(f'❌ Error: {query} - {e}')
            
            conn.commit()
            print('💾 Schema update completed')
            
            # Verify the new columns
            cursor.execute('PRAGMA table_info(res_papers)')
            columns = cursor.fetchall()
            print('\n📋 Current res_papers columns:')
            for col in columns:
                print(f'  - {col[1]} ({col[2]})')
            
    except Exception as e:
        print(f'❌ Schema update failed: {e}')
        return False
    
    return True

if __name__ == "__main__":
    success = update_schema()
    if success:
        print('\n🎉 Schema update completed successfully!')
    else:
        print('\n💥 Schema update failed!')
        exit(1)
