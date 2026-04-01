"""
Database Migration 002: Create Research-specific Tables
Run this migration to create the research and KRU/debate analysis tables
"""

import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger("Migration002")

def run_migration(db_path: str = "data/super_app.db"):
    """
    Create research-specific tables
    
    Args:
        db_path: Path to the SQLite database
    """
    try:
        # Ensure database directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Import research schema
        from backend.core.database.research_schema import ResearchSchema
        
        # Create all research tables
        tables = ResearchSchema.get_research_tables()
        
        for table_sql in tables:
            try:
                cursor.execute(table_sql)
                # Extract table name from SQL for logging
                table_name = table_sql.split('CREATE TABLE IF NOT EXISTS ')[1].split(' ')[0]
                logger.info(f"Created table: {table_name}")
            except Exception as e:
                logger.error(f"Failed to create table: {e}")
                continue
        
        # Create indexes
        indexes = ResearchSchema.get_research_indexes()
        
        for index_sql in indexes:
            try:
                cursor.execute(index_sql)
                # Extract index name for logging
                index_name = index_sql.split('CREATE INDEX IF NOT EXISTS ')[1].split(' ')[0]
                logger.info(f"Created index: {index_name}")
            except Exception as e:
                logger.error(f"Failed to create index: {e}")
                continue
        
        conn.commit()
        logger.info("✅ Research tables created successfully")
        
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE 'res_%' OR name LIKE 'kru_%' OR name LIKE 'debate_%')")
        tables = cursor.fetchall()
        
        logger.info(f"Created research tables: {[t[0] for t in tables]}")
        
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False

def rollback_migration(db_path: str = "data/super_app.db"):
    """
    Rollback the migration by dropping research tables
    
    Args:
        db_path: Path to the SQLite database
    """
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Drop tables in correct order (respecting foreign keys)
        tables_to_drop = [
            'debate_reasoning_patterns',
            'debate_logical_fallacies',
            'debate_claims',
            'debate_arguments',
            'kru_scoring_insights',
            'kru_answer_patterns',
            'kru_questions',
            'kru_examinations',
            'res_experimental_context',
            'res_papers'
        ]
        
        for table in tables_to_drop:
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
                logger.info(f"Dropped table: {table}")
            except Exception as e:
                logger.warning(f"Failed to drop table {table}: {e}")
        
        conn.commit()
        logger.info("✅ Research tables dropped successfully")
        
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Rollback failed: {e}")
        return False

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "rollback":
        success = rollback_migration()
    else:
        success = run_migration()
    
    sys.exit(0 if success else 1)
