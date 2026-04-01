# Plan: Fix 'no such column: c.page_number' Error
This plan addresses the database schema mismatch by adding the missing `page_number` column to the `res_chunks` table and ensuring all other research-related tables are up to date.

## Proposed Changes

### 1. Database Migration
- Modify `migrate_db.py` to use the centralized `db_manager` for secure database access.
- Add logic to check for and add the `page_number` column to the `res_chunks` table.
- Add logic to ensure all required columns exist in `res_experimental_context` (aligning with `schema.py`).

### 2. Data Synchronization
- Run the migration script to update the database schema.
- Run `sync_metadata.py` to re-sync test data if necessary, ensuring new columns are populated for test sources (1001-1003).

### 3. Verification
- Verify that the `page_number` error is resolved in the logs.
- Test the research chat again to ensure context is correctly retrieved and displayed.

## Verification Plan
- **Schema Check**: Use `PRAGMA table_info` to verify columns exist.
- **Log Inspection**: Check backend logs for any remaining `sqlite3.OperationalError`.
- **UI Test**: Confirm research chat returns valid answers instead of "No context found".
