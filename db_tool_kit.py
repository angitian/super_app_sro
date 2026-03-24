import os
import logging
import argparse
from typing import Optional
from dotenv import load_dotenv

# --- 1. Logging Setup ---
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("DBToolKit")

# --- 2. SQLCipher / SQLite Import ---
try:
    import sqlcipher3.dbapi2 as sqlcipher
    HAS_CIPHER = True
    logger.info("✅ sqlcipher3 detected")
except ImportError:
    try:
        from pysqlcipher3 import dbapi2 as sqlcipher
        HAS_CIPHER = True
        logger.info("✅ pysqlcipher3 detected")
    except ImportError:
        import sqlite3 as sqlcipher
        HAS_CIPHER = False
        logger.warning("⚠️ SQLCipher NOT found! Using standard sqlite3 (cannot decrypt encrypted DBs)")

class DBToolKit:
    def __init__(self, db_path: str = "data/master_vault.db", key: Optional[str] = None):
        load_dotenv()
        self.db_path = db_path
        self.master_key = key or os.getenv("SRO_MASTER_KEY")
        self.unlocked_path = db_path.replace(".db", "_unlocked.db")

    def _get_connection(self):
        """Helper to get a connection and apply the key if needed."""
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"Database file not found: {self.db_path}")

        conn = sqlcipher.connect(self.db_path)
        if HAS_CIPHER and self.master_key:
            # Try both raw key and hex key format if needed
            # Common patterns: PRAGMA key = 'key'; or PRAGMA key = "x'hex_key'";
            conn.execute(f"PRAGMA key = '{self.master_key}';")
            
            # Verify if the key is correct
            try:
                conn.execute("SELECT count(*) FROM sqlite_master;")
            except Exception:
                # Try hex format as fallback
                conn.execute(f"PRAGMA key = \"x'{self.master_key}'\";")
                try:
                    conn.execute("SELECT count(*) FROM sqlite_master;")
                except Exception as e:
                    conn.close()
                    raise RuntimeError(f"Failed to decrypt database with provided key. Error: {e}")
        return conn

    def check_details(self):
        """Report table structure and row counts."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()

            print(f"\n📊 [DB REPORT] File: {os.path.basename(self.db_path)}")
            print("-" * 60)
            if not tables:
                print("No tables found (or database is empty).")
            else:
                for table_name in [t[0] for t in tables]:
                    cursor.execute(f"SELECT COUNT(*) FROM \"{table_name}\"")
                    count = cursor.fetchone()[0]
                    print(f"🔹 {table_name:<30} | {count:>6} rows")
            print("-" * 60)
            conn.close()
        except Exception as e:
            logger.error(f"❌ Check failed: {e}")

    def peek_data(self, limit: int = 3):
        """Peek at the first few rows of each table."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlcipher.Row
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [t[0] for t in cursor.fetchall()]

            for table in tables:
                print(f"\n👀 [PEEK] Table: {table} (showing up to {limit} rows)")
                cursor.execute(f"SELECT * FROM \"{table}\" LIMIT {limit}")
                rows = cursor.fetchall()
                if not rows:
                    print("   (Empty table)")
                    continue
                
                # Header
                columns = rows[0].keys()
                print(" | ".join(columns))
                print("-" * 50)
                for row in rows:
                    print(" | ".join([str(val) for val in row]))
            
            conn.close()
        except Exception as e:
            logger.error(f"❌ Peek failed: {e}")

    def clone_to_plaintext(self, output_path: Optional[str] = None):
        """Clone encrypted DB to a plaintext SQLite file."""
        out_path = output_path or self.unlocked_path
        
        if os.path.exists(out_path):
            try:
                os.remove(out_path)
            except Exception as e:
                logger.error(f"Cannot remove existing file {out_path}: {e}")
                return

        try:
            conn = self._get_connection()
            
            # Export to plaintext
            # SQLCipher export method: ATTACH 'new_db' AS 'new' KEY ''; SELECT sqlcipher_export('new'); DETACH 'new';
            conn.execute(f"ATTACH DATABASE '{out_path}' AS plaintext KEY '';")
            conn.execute("SELECT sqlcipher_export('plaintext');")
            conn.execute("DETACH DATABASE plaintext;")
            conn.close()
            
            print(f"✅ Success! Cloned to plaintext: {out_path}")
            self.verify_clone(out_path)
        except Exception as e:
            logger.error(f"❌ Cloning failed: {e}")

    def verify_clone(self, path: str):
        """Verify that the cloned file is a valid plaintext SQLite DB."""
        if not os.path.exists(path):
            logger.error(f"❌ Verification failed: {path} does not exist")
            return

        try:
            # Connect using standard sqlite3 (no key)
            import sqlite3
            conn = sqlite3.connect(path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            conn.close()
            print(f"🧪 [VERIFY] {os.path.basename(path)} is valid. Found {len(tables)} tables.")
        except Exception as e:
            logger.error(f"❌ Verification failed for {path}: {e}")

def main():
    parser = argparse.ArgumentParser(description="DB Tool Kit for SQLCipher Decryption & Inspection")
    parser.add_argument("--db", default="data/master_vault.db", help="Path to the encrypted database")
    parser.add_argument("--out", help="Path for the decrypted output database")
    parser.add_argument("--key", help="Master key (overrides .env SRO_MASTER_KEY)")
    parser.add_argument("--action", choices=["check", "clone", "peek", "all"], default="all", 
                        help="Action to perform: check structure, clone to plaintext, peek at data, or all")
    parser.add_argument("--limit", type=int, default=3, help="Limit for peek action")

    args = parser.parse_args()

    tool = DBToolKit(db_path=args.db, key=args.key)

    if args.action in ["check", "all"]:
        tool.check_details()
    
    if args.action in ["peek", "all"]:
        tool.peek_data(limit=args.limit)

    if args.action in ["clone", "all"]:
        tool.clone_to_plaintext(output_path=args.out)

if __name__ == "__main__":
    main()