-- Task Queue Schema for Task Orchestrator
-- Add this to your existing database

CREATE TABLE IF NOT EXISTS task_queue (
    task_id TEXT PRIMARY KEY,
    task_type TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    parameters TEXT,  -- JSON string
    priority TEXT DEFAULT 'medium',
    status TEXT DEFAULT 'pending',
    message TEXT,
    created_at TEXT NOT NULL,
    started_at TEXT,
    completed_at TEXT,
    progress INTEGER DEFAULT 0,  -- 0-100
    result TEXT,  -- JSON string
    error TEXT,
    
    -- Indexes for performance
    INDEX idx_user_id (user_id),
    INDEX idx_project_id (project_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
);

-- Task status updates table for real-time progress tracking
CREATE TABLE IF NOT EXISTS task_status_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id TEXT NOT NULL,
    status TEXT NOT NULL,
    message TEXT,
    progress INTEGER DEFAULT 0,
    timestamp TEXT NOT NULL,
    
    FOREIGN KEY (task_id) REFERENCES task_queue (task_id),
    INDEX idx_task_id (task_id),
    INDEX idx_timestamp (timestamp)
);
