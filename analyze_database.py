#!/usr/bin/env python3

import sqlite3
import json

def analyze_database():
    # Connect to the database
    conn = sqlite3.connect('e:/super_app_sro/backend/data/master_vault.db')
    cursor = conn.cursor()

    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    print('=== DATABASE TABLES ===')
    
    table_info = {}
    
    for table in tables:
        table_name = table[0]
        print(f'\nTable: {table_name}')
        
        # Get table schema
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        
        print('Columns:')
        table_info[table_name] = []
        
        for col in columns:
            col_info = {
                'name': col[1],
                'type': col[2],
                'not_null': bool(col[3]),
                'default': col[4],
                'primary_key': bool(col[5])
            }
            table_info[table_name].append(col_info)
            
            pk_text = 'PRIMARY KEY' if col[5] else ''
            null_text = 'NOT NULL' if col[3] else ''
            print(f'  - {col[1]} ({col[2]}) {null_text} {pk_text}')
    
    # Get foreign keys
    print('\n=== FOREIGN KEYS ===')
    for table in tables:
        table_name = table[0]
        cursor.execute(f"PRAGMA foreign_key_list({table_name});")
        fks = cursor.fetchall()
        
        if fks:
            print(f'\n{table_name}:')
            for fk in fks:
                print(f'  - {fk[3]} -> {fk[2]}.{fk[4]}')
    
    conn.close()
    
    # Save to JSON for analysis
    with open('database_schema.json', 'w', encoding='utf-8') as f:
        json.dump(table_info, f, indent=2, ensure_ascii=False)
    
    print('\n=== Schema saved to database_schema.json ===')

if __name__ == '__main__':
    analyze_database()
