# backend/core/database/repository/chat_repo.py

import sqlite3
from typing import List, Tuple, Optional

class ChatRepository:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self._ensure_tables_exist()

    def _ensure_tables_exist(self):
        """Ensure required chat tables exist"""
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                
                # Create chat_threads table if not exists
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_threads (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT,
                        project_id INTEGER,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Add project_id column if table exists but doesn't have it
                cursor.execute("PRAGMA table_info(chat_threads)")
                columns = [row[1] for row in cursor.fetchall()]
                if 'project_id' not in columns:
                    cursor.execute("ALTER TABLE chat_threads ADD COLUMN project_id INTEGER DEFAULT 1")
                    print("✅ Added project_id column to existing chat_threads table")
                
                # Create chat_thread_sources table if not exists
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_thread_sources (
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
                
                conn.commit()
                print("✅ Chat tables ensured to exist")
                
        except Exception as e:
            print(f"⚠️ Could not ensure chat tables exist: {e}")

    def _connect(self):
        return self.db_manager.get_connection()

    def create_chat_thread(self, title: str, project_id: int = 1) -> int:
        """Creates a new chat thread and returns its ID."""
        sql = "INSERT INTO chat_threads (title, project_id) VALUES (?, ?)"
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                cursor.execute(sql, (title, project_id))
                conn.commit()
                return cursor.lastrowid
        except sqlite3.Error as e:
            print(f"Database error in create_chat_thread: {e}")
            return -1

    def get_chat_thread(self, thread_id: int) -> Optional[Tuple]:
        """Get a single chat thread by ID."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, title, created_at FROM chat_threads WHERE id = ?",
                (thread_id,),
            )
            thread = cursor.fetchone()
            if not thread:
                return None
            
            # Get source IDs for this thread
            source_ids = self.get_thread_sources(thread_id)
            
            # Return tuple with expected structure: (id, project_id, title, selected_source_ids_json, created_at)
            import json
            return (thread[0], 1, thread[1], json.dumps(source_ids), thread[2])

    def get_all_threads(self) -> List[Tuple]:
        """Get all chat threads (global history)."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, title, created_at FROM chat_threads ORDER BY created_at DESC"
            )
            return cursor.fetchall()

    def get_project_threads(self, project_id: int) -> List[Tuple]:
        """Get all threads for a specific project (legacy support)."""
        # This method now returns threads that have sources from the specified project
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT ct.id, ct.title, ct.created_at 
                FROM chat_threads ct
                JOIN chat_thread_sources cts ON ct.id = cts.thread_id
                JOIN sources s ON cts.source_id = s.id
                WHERE s.project_id = ?
                ORDER BY ct.created_at DESC
            """, (project_id,))
            return cursor.fetchall()

    def add_thread_sources(self, thread_id: int, source_ids: List[int]) -> bool:
        """Add sources to a thread."""
        if not source_ids:
            return True
            
        sql = "INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id) VALUES (?, ?)"
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                for source_id in source_ids:
                    cursor.execute(sql, (thread_id, source_id))
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"Database error in add_thread_sources: {e}")
            return False

    def get_thread_sources(self, thread_id: int) -> List[int]:
        """Get all source IDs for a thread."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT source_id FROM chat_thread_sources WHERE thread_id = ?",
                (thread_id,)
            )
            return [row[0] for row in cursor.fetchall()]

    def remove_thread_sources(self, thread_id: int, source_ids: List[int] = None) -> bool:
        """Remove sources from a thread. If source_ids is None, remove all sources."""
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                if source_ids is None:
                    # Remove all sources
                    cursor.execute("DELETE FROM chat_thread_sources WHERE thread_id = ?", (thread_id,))
                else:
                    # Remove specific sources
                    placeholders = ','.join(['?'] * len(source_ids))
                    cursor.execute(f"DELETE FROM chat_thread_sources WHERE thread_id = ? AND source_id IN ({placeholders})", 
                                 [thread_id] + source_ids)
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"Database error in remove_thread_sources: {e}")
            return False

    def update_selected_sources(self, thread_id: int, sources_json: str) -> bool:
        """Update selected sources for a thread from JSON string"""
        try:
            import json
            source_ids = json.loads(sources_json)
            
            # Remove existing sources
            self.remove_thread_sources(thread_id)
            
            # Add new sources
            if source_ids:
                return self.add_thread_sources(thread_id, source_ids)
            
            return True
        except Exception as e:
            print(f"Error in update_selected_sources: {e}")
            return False

    def get_chat_messages(self, thread_id: int) -> List[Tuple[str, str, str]]:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT role, content, references_json FROM chat_messages WHERE thread_id = ?",
                (thread_id,),
            )
            messages = cursor.fetchall()
        return messages

    def add_chat_message(self, thread_id: int, role: str, content: str, references_json: str) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO chat_messages (thread_id, role, content, references_json) VALUES (?, ?, ?, ?)",
                (thread_id, role, content, references_json),
            )
            conn.commit()

    def update_chat_summary(self, thread_id: int, summary: str) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE chat_threads SET summary = ? WHERE id = ?",
                (summary, thread_id),
            )
            conn.commit()

    def rename_chat_thread(self, thread_id: int, new_title: str) -> bool:
        """Renames a chat thread."""
        sql = "UPDATE chat_threads SET title = ? WHERE id = ?"
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                cursor.execute(sql, (new_title, thread_id))
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"Database error in rename_chat_thread: {e}")
            return False

    def delete_chat_thread(self, thread_id: int) -> bool:
        """Deletes a chat thread and all its messages."""
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                # 1. Delete thread sources (will cascade due to ON DELETE CASCADE)
                cursor.execute("DELETE FROM chat_thread_sources WHERE thread_id = ?", (thread_id,))
                # 2. Delete messages (will cascade due to ON DELETE CASCADE)
                cursor.execute("DELETE FROM chat_messages WHERE thread_id = ?", (thread_id,))
                # 3. Delete thread
                cursor.execute("DELETE FROM chat_threads WHERE id = ?", (thread_id,))
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"Database error in delete_chat_thread: {e}")
            return False

    def get_evidence_chunks(self, references: List[str]) -> List[str]:
        """Retrieve chunk content from res_chunks table based on chunk IDs"""
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                
                if not references:
                    return []
                
                # Create placeholders for IN clause
                placeholders = ','.join(['?'] * len(references))
                
                # Query res_chunks for chunk texts
                cursor.execute(f"""
                    SELECT chunk_text 
                    FROM res_chunks 
                    WHERE id IN ({placeholders})
                    ORDER BY id
                """, references)
                
                chunks = []
                for row in cursor.fetchall():
                    chunk_text = row[0]
                    # Handle BLOB data if needed
                    if isinstance(chunk_text, bytes):
                        chunk_text = chunk_text.decode('utf-8', errors='ignore')
                    chunks.append(chunk_text)
                
                return chunks
                
        except Exception as e:
            print(f"Error in get_evidence_chunks: {e}")
            return []
