-- Data Seeding Script for Cross-Project Analysis Testing
-- File: seed_test_data.sql

-- Step 1: Clear existing test data (optional - comment out if you want to keep existing data)
-- DELETE FROM chat_thread_sources WHERE thread_id > 0;
-- DELETE FROM chat_messages WHERE thread_id > 0;
-- DELETE FROM chat_threads WHERE id > 0;
-- DELETE FROM sources WHERE id IN (1001, 1002, 1003, 2001, 2002, 2003, 3001, 3002, 3003);
-- DELETE FROM core_projects WHERE id IN (1, 2, 3);

-- Step 2: Insert test projects
INSERT OR IGNORE INTO core_projects (id, project_name, user_id, objective, status, created_at) VALUES 
(1, 'AI Research', 1, 'Research on Artificial Intelligence and Machine Learning', 'active', datetime('now')),
(2, 'Medical Studies', 1, 'Medical and Healthcare Research Studies', 'active', datetime('now')),
(3, 'Climate Change', 1, 'Climate Change and Environmental Research', 'active', datetime('now'));

-- Step 3: Insert test sources (files) for each project
-- AI Research Project Sources
INSERT OR IGNORE INTO sources (id, user_id, project_id, plugin_id, filename, file_path, status, total_chunks, processed_chunks, created_at) VALUES
(1001, 1, 1, 1, 'AI_Fundamentals.pdf', '/uploads/ai/AI_Fundamentals.pdf', 'completed', 25, 25, datetime('now')),
(1002, 1, 1, 1, 'Machine_Learning_Basics.pdf', '/uploads/ai/ML_Basics.pdf', 'completed', 30, 30, datetime('now')),
(1003, 1, 1, 1, 'Deep_Learning_Advanced.pdf', '/uploads/ai/DL_Advanced.pdf', 'completed', 40, 40, datetime('now'));

-- Medical Studies Project Sources
INSERT OR IGNORE INTO sources (id, user_id, project_id, plugin_id, filename, file_path, status, total_chunks, processed_chunks, created_at) VALUES
(2001, 1, 2, 1, 'Medical_AI_Review.pdf', '/uploads/medical/Medical_AI_Review.pdf', 'completed', 35, 35, datetime('now')),
(2002, 1, 2, 1, 'Healthcare_Analytics.pdf', '/uploads/medical/Healthcare_Analytics.pdf', 'completed', 28, 28, datetime('now')),
(2003, 1, 2, 1, 'Clinical_Research.pdf', '/uploads/medical/Clinical_Research.pdf', 'completed', 32, 32, datetime('now'));

-- Climate Change Project Sources
INSERT OR IGNORE INTO sources (id, user_id, project_id, plugin_id, filename, file_path, status, total_chunks, processed_chunks, created_at) VALUES
(3001, 1, 3, 1, 'Climate_Modeling.pdf', '/uploads/climate/Climate_Modeling.pdf', 'completed', 45, 45, datetime('now')),
(3002, 1, 3, 1, 'Global_Warming.pdf', '/uploads/climate/Global_Warming.pdf', 'completed', 38, 38, datetime('now')),
(3003, 1, 3, 1, 'Environmental_AI.pdf', '/uploads/climate/Environmental_AI.pdf', 'completed', 33, 33, datetime('now'));

-- Step 4: Insert sample chat threads with cross-project sources
-- Thread 1: AI + Medical Research
INSERT OR IGNORE INTO chat_threads (id, title, created_at) VALUES 
(1, 'AI applications in medical diagnosis', datetime('now', '-2 days'));

INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id, created_at) VALUES
(1, 1001, datetime('now', '-2 days')),
(1, 1002, datetime('now', '-2 days')),
(1, 2001, datetime('now', '-2 days')),
(1, 2002, datetime('now', '-2 days'));

-- Thread 2: Climate + AI Research
INSERT OR IGNORE INTO chat_threads (id, title, created_at) VALUES 
(2, 'Machine learning for climate prediction', datetime('now', '-1 day'));

INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id, created_at) VALUES
(2, 1003, datetime('now', '-1 day')),
(2, 3001, datetime('now', '-1 day')),
(2, 3002, datetime('now', '-1 day'));

-- Thread 3: All Projects Combined
INSERT OR IGNORE INTO chat_threads (id, title, created_at) VALUES 
(3, 'Cross-domain research synthesis', datetime('now', '-3 hours'));

INSERT OR IGNORE INTO chat_thread_sources (thread_id, source_id, created_at) VALUES
(3, 1001, datetime('now', '-3 hours')),
(3, 2002, datetime('now', '-3 hours')),
(3, 3003, datetime('now', '-3 hours'));

-- Step 5: Insert sample chat messages
-- Thread 1 Messages
INSERT OR IGNORE INTO chat_messages (thread_id, role, content, references_json, created_at) VALUES
(1, 'user', 'How can AI be used to improve medical diagnosis?', '[]', datetime('now', '-2 days')),
(1, 'assistant', 'AI can significantly enhance medical diagnosis through various techniques...', '[1001, 2001]', datetime('now', '-2 days')),
(1, 'user', 'What are the main challenges in implementing AI in healthcare?', '[]', datetime('now', '-2 days')),
(1, 'assistant', 'The main challenges include data privacy, model interpretability, regulatory compliance...', '[1002, 2002]', datetime('now', '-2 days'));

-- Thread 2 Messages
INSERT OR IGNORE INTO chat_messages (thread_id, role, content, references_json, created_at) VALUES
(2, 'user', 'Can machine learning predict climate change patterns?', '[]', datetime('now', '-1 day')),
(2, 'assistant', 'Machine learning models are increasingly effective at predicting climate patterns...', '[1003, 3001]', datetime('now', '-1 day'));

-- Thread 3 Messages
INSERT OR IGNORE INTO chat_messages (thread_id, role, content, references_json, created_at) VALUES
(3, 'user', 'Synthesize insights from AI, medical, and climate research', '[]', datetime('now', '-3 hours')),
(3, 'assistant', 'Cross-domain synthesis reveals interesting patterns...', '[1001, 2002, 3003]', datetime('now', '-3 hours'));

-- Step 6: Verification queries
SELECT 'Test data seeding completed successfully' as status;

-- Show project summary
SELECT 
    p.id as project_id,
    p.project_name,
    COUNT(s.id) as file_count
FROM core_projects p
LEFT JOIN sources s ON p.id = s.project_id
WHERE p.id IN (1, 2, 3)
GROUP BY p.id, p.project_name
ORDER BY p.id;

-- Show thread summary with source count
SELECT 
    t.id as thread_id,
    t.title,
    COUNT(cts.source_id) as source_count,
    t.created_at
FROM chat_threads t
LEFT JOIN chat_thread_sources cts ON t.id = cts.thread_id
WHERE t.id IN (1, 2, 3)
GROUP BY t.id, t.title, t.created_at
ORDER BY t.created_at DESC;
