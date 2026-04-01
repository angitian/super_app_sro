# migrate_chat_v2.py
import sqlite3
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_db(db_path):
    if not os.path.exists(db_path):
        logger.warning(f"Database not found at {db_path}")
        return

    logger.info(f"Migrating database at {db_path}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Check if selected_source_ids already exists in chat_threads
        cursor.execute("PRAGMA table_info(chat_threads)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'selected_source_ids' not in columns:
            logger.info("Adding 'selected_source_ids' column to 'chat_threads' table...")
            cursor.execute("ALTER TABLE chat_threads ADD COLUMN selected_source_ids TEXT")
            conn.commit()
            logger.info("Successfully added 'selected_source_ids' column.")
        else:
            logger.info("'selected_source_ids' column already exists in 'chat_threads'.")

    except Exception as e:
        logger.error(f"Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    # We need to find the database path. Based on context, it's likely user_database.db
    # or something similar. Let's try common locations.
    db_paths = ["user_database.db", "backend/user_database.db", "data/user_database.db"]
    for path in db_paths:
        if os.path.exists(path):
            migrate_db(path)
            break
    else:
        logger.error("Could not find user_database.db to migrate.")
