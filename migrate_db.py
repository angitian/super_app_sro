import sys
import os
from typing import List, Tuple

# Add the project root to sys.path to allow importing backend modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.core.database.connection import db_manager

def migrate_research_tables():
    """Add missing columns to research tables using db_manager"""
    print("🔄 Starting database migration for research tables...")
    
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # 1. Migrate res_chunks (Add page_number)
            print("📝 Checking res_chunks table...")
            cursor.execute("PRAGMA table_info(res_chunks)")
            res_chunks_cols = [col[1] for col in cursor.fetchall()]
            
            if 'page_number' not in res_chunks_cols:
                print("➕ Adding column 'page_number' to res_chunks...")
                cursor.execute("ALTER TABLE res_chunks ADD COLUMN page_number INTEGER")
            else:
                print("✅ Column 'page_number' already exists in res_chunks.")
            
            # 2. Migrate res_experimental_context (Add missing columns)
            print("📝 Checking res_experimental_context table...")
            cursor.execute("PRAGMA table_info(res_experimental_context)")
            res_exp_cols = [col[1] for col in cursor.fetchall()]
            
            exp_columns_to_add: List[Tuple[str, str]] = [
                ('kg_id', 'INTEGER'),
                ('treatment_entity_id', 'INTEGER'),
                ('p_value', 'REAL'),
                ('statistical_method', 'TEXT'),
                ('reproducibility_score', 'REAL'),
                ('control_condition', 'TEXT'),
                ('treatment_intensity', 'TEXT'),
                ('experimental_design', 'TEXT')
            ]
            
            added_exp_count = 0
            for col_name, col_type in exp_columns_to_add:
                if col_name not in res_exp_cols:
                    print(f"➕ Adding column '{col_name}' to res_experimental_context...")
                    cursor.execute(f"ALTER TABLE res_experimental_context ADD COLUMN {col_name} {col_type}")
                    added_exp_count += 1
            
            if added_exp_count == 0:
                print("✅ All columns already exist in res_experimental_context.")
            
            # 3. Migrate res_papers (Add journal, paper_type, quality_score, extraction_metadata)
            print("📝 Checking res_papers table...")
            cursor.execute("PRAGMA table_info(res_papers)")
            res_papers_cols = [col[1] for col in cursor.fetchall()]
            
            paper_columns_to_add: List[Tuple[str, str]] = [
                ('journal', 'TEXT'),
                ('paper_type', 'TEXT'),
                ('quality_score', 'REAL'),
                ('extraction_metadata', 'TEXT'),
                ('file_hash', 'TEXT')
            ]
            
            added_paper_count = 0
            for col_name, col_type in paper_columns_to_add:
                if col_name not in res_papers_cols:
                    print(f"➕ Adding column '{col_name}' to res_papers...")
                    cursor.execute(f"ALTER TABLE res_papers ADD COLUMN {col_name} {col_type}")
                    added_paper_count += 1
            
            if added_paper_count == 0:
                print("✅ All columns already exist in res_papers.")
            
            conn.commit()
            print("🎉 Migration completed successfully!")
            
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    migrate_research_tables()
