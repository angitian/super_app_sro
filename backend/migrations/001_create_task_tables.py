"""
Database Migration 001: Create Task Queue Tables
Run this migration to create the task management tables
"""

import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger("Migration001")

def run_migration(db_path: str = "data/super_app.db"):
    """
    Create task queue and status log tables
    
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
        
        # Read and execute schema
        schema_path = Path(__file__).parent.parent / "core" / "database" / "task_schema.sql"
        
        if schema_path.exists():
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            # Execute each statement separately
            statements = [s.strip() for s in schema_sql.split(';') if s.strip()]
            
            for statement in statements:
                if statement.upper().startswith('CREATE TABLE') or statement.upper().startswith('CREATE INDEX'):
                    cursor.execute(statement)
                    logger.info(f"Executed: {statement[:50]}...")
            
            conn.commit()
            logger.info("✅ Task tables created successfully")
            
        else:
            logger.error(f"Schema file not found: {schema_path}")
            return False
            
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'task_%'")
        tables = cursor.fetchall()
        
        logger.info(f"Created tables: {[t[0] for t in tables]}")
        
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False

def rollback_migration(db_path: str = "data/super_app.db"):
    """
    Rollback the migration by dropping task tables
    
    Args:
        db_path: Path to the SQLite database
    """
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Drop tables in reverse order of creation
        cursor.execute("DROP TABLE IF EXISTS task_status_log")
        cursor.execute("DROP TABLE IF EXISTS task_queue")
        
        conn.commit()
        logger.info("✅ Task tables dropped successfully")
        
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
