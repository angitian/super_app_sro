# quick_bootstrap.py
import asyncio
from backend.core.database.connection import get_connection
from backend.core.database.repository import Repository

async def bootstrap():
    repo = CoreRepository()
    with get_connection() as conn:
        # 1. สร้าง User แรก (ID จะเป็น 1)
        conn.execute(
            "INSERT OR IGNORE INTO core_users (id, username, email, tier_id) VALUES (?, ?, ?, ?)",
            (1, "research_admin", "admin@system.ai", 3)
        )
        # 2. สร้าง Project แรก (ID จะเป็น 1)
        conn.execute(
            "INSERT OR IGNORE INTO core_projects (id, user_id, project_name) VALUES (?, ?, ?)",
            (1, 1, "Lettuce Monsoon Analysis")
        )
        conn.commit()
    print("🚀 Bootstrap Complete: User ID 1 and Project ID 1 are ready!")

if __name__ == "__main__":
    asyncio.run(bootstrap())