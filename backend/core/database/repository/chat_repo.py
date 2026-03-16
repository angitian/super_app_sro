# backend/core/database/repository/chat_repo.py

import sqlite3
from typing import List, Tuple

from backend.core.database import schema

class ChatRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def create_chat_thread(self, project_id: int, title: str) -> int:
        """Creates a new chat thread and returns its ID."""
        sql = "INSERT INTO chat_threads (project_id, title) VALUES (?, ?)"
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                cursor.execute(sql, (project_id, title))
                conn.commit()
                return cursor.lastrowid
        except sqlite3.Error as e:
            print(f"Database error in create_chat_thread: {e}")
            return -1 # หรือ raise exception

    def get_chat_messages(self, thread_id: int) -> List[Tuple[str, str, str]]:
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT role, content, references_json FROM chat_messages WHERE thread_id = ?",
            (thread_id,),
        )
        messages = cursor.fetchall()
        conn.close()
        return messages

    def add_chat_message(self, thread_id: int, role: str, content: str, references_json: str) -> None:
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_messages (thread_id, role, content, references_json) VALUES (?, ?, ?, ?)",
            (thread_id, role, content, references_json),
        )
        conn.commit()
        conn.close()

    def update_chat_summary(self, thread_id: int, summary: str) -> None:
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE chat_summaries SET summary = ? WHERE thread_id = ?",
            (summary, thread_id),
        )
        conn.commit()
        conn.close()

    def get_evidence_chunks(self, references: List[str]) -> List[str]:
        # TODO: Implement this method to retrieve chunk content from the database
        # based on the provided references (chunk IDs)
        pass

