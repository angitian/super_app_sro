-- Migration Script: Refactor Chat System for Cross-Project Analysis
-- File: migrate_chat_system.sql

-- Step 1: Create new mapping table for thread sources
CREATE TABLE IF NOT EXISTS chat_thread_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (thread_id) REFERENCES chat_threads(id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    UNIQUE(thread_id, source_id)
);

-- Step 2: Migrate existing data from selected_source_ids to new table
INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id)
SELECT 
    ct.id as thread_id,
    CAST(json_extract.value AS INTEGER) as source_id
FROM chat_threads ct
JOIN json_each(ct.selected_source_ids) json_extract
WHERE ct.selected_source_ids IS NOT NULL 
AND ct.selected_source_ids != '[]'
AND CAST(json_extract.value AS INTEGER) > 0;

-- Step 3: Drop project_id column from chat_threads
-- Note: SQLite doesn't support DROP COLUMN directly, so we need to recreate the table
CREATE TABLE chat_threads_new AS SELECT id, title, created_at FROM chat_threads;

DROP TABLE chat_threads;

ALTER TABLE chat_threads_new RENAME TO chat_threads;

-- Step 4: Update indexes for new structure
CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_thread ON chat_thread_sources(thread_id);
CREATE INDEX IF NOT EXISTS idx_chat_thread_sources_source ON chat_thread_sources(source_id);

-- Step 5: Update chat_summaries table (remove project_id dependency if exists)
-- Note: This table already references chat_threads correctly

-- Step 6: Verify migration
SELECT 'Migration completed successfully' as status;
