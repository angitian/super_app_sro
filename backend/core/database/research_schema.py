"""
Research-specific database schema for Task Orchestrator
Tables for storing research results and experimental contexts
"""

class ResearchSchema:
    """Research-specific database tables"""
    
    CREATE_RES_PAPERS_TABLE = """
    CREATE TABLE IF NOT EXISTS res_papers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        title TEXT,
        authors TEXT, -- JSON array
        abstract TEXT,
        keywords TEXT, -- JSON array
        methodology TEXT,
        findings TEXT,
        conclusions TEXT,
        publication_year INTEGER,
        journal TEXT,
        doi TEXT,
        paper_type TEXT, -- 'research_paper', 'review', 'conference', 'thesis'
        quality_score REAL,
        extraction_metadata TEXT, -- JSON with extraction confidence, etc.
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_RES_EXPERIMENTAL_CONTEXT_TABLE = """
    CREATE TABLE IF NOT EXISTS res_experimental_context (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        experiment_type TEXT, -- 'laboratory', 'field_study', 'survey', 'simulation'
        sample_size INTEGER,
        population TEXT,
        methodology TEXT,
        instruments TEXT, -- JSON array of tools/equipment
        variables TEXT, -- JSON with independent/dependent variables
        hypotheses TEXT, -- JSON array
        results_summary TEXT,
        statistical_methods TEXT, -- JSON array
        limitations TEXT,
        ethical_considerations TEXT,
        context_metadata TEXT, -- JSON with additional context
        confidence_level REAL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    # KRU Analysis specific tables
    CREATE_KRU_EXAMINATIONS_TABLE = """
    CREATE TABLE IF NOT EXISTS kru_examinations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        exam_title TEXT,
        exam_year INTEGER,
        subject TEXT,
        grade_level TEXT,
        exam_type TEXT, -- 'midterm', 'final', 'quiz', 'assignment'
        total_questions INTEGER,
        total_points INTEGER,
        duration_minutes INTEGER,
        difficulty_distribution TEXT, -- JSON with easy/medium/hard counts
        exam_metadata TEXT, -- JSON with additional exam info
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_KRU_QUESTIONS_TABLE = """
    CREATE TABLE IF NOT EXISTS kru_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        examination_id INTEGER NOT NULL,
        task_id TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        question_number TEXT,
        question_text TEXT,
        question_type TEXT, -- 'multiple_choice', 'essay', 'short_answer', 'true_false'
        difficulty_level TEXT, -- 'easy', 'medium', 'hard'
        topic TEXT,
        subtopic TEXT,
        points INTEGER,
        correct_answer TEXT,
        explanation TEXT,
        learning_objective TEXT,
        cognitive_level TEXT, -- 'remember', 'understand', 'apply', 'analyze', 'evaluate', 'create'
        question_metadata TEXT, -- JSON with additional question data
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (examination_id) REFERENCES kru_examinations(id),
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_KRU_ANSWER_PATTERNS_TABLE = """
    CREATE TABLE IF NOT EXISTS kru_answer_patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        examination_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        pattern_type TEXT, -- 'common_mistakes', 'correct_patterns', 'partial_credit'
        pattern_description TEXT,
        frequency INTEGER,
        confidence_score REAL,
        example_answers TEXT, -- JSON array of example answers
        improvement_suggestions TEXT,
        pattern_metadata TEXT, -- JSON with additional pattern data
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (examination_id) REFERENCES kru_examinations(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_KRU_SCORING_INSIGHTS_TABLE = """
    CREATE TABLE IF NOT EXISTS kru_scoring_insights (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        examination_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        insight_type TEXT, -- 'difficulty_analysis', 'topic_distribution', 'performance_prediction'
        insight_data TEXT, -- JSON with detailed insight data
        recommendation TEXT,
        confidence_score REAL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (examination_id) REFERENCES kru_examinations(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    # Debate Logic specific tables
    CREATE_DEBATE_ARGUMENTS_TABLE = """
    CREATE TABLE IF NOT EXISTS debate_arguments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        argument_text TEXT,
        claim TEXT,
        evidence TEXT,
        reasoning_type TEXT, -- 'inductive', 'deductive', 'abductive'
        strength TEXT, -- 'weak', 'moderate', 'strong'
        position TEXT, -- 'pro', 'con', 'neutral'
        confidence_score REAL,
        argument_metadata TEXT, -- JSON with additional argument data
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_DEBATE_CLAIMS_TABLE = """
    CREATE TABLE IF NOT EXISTS debate_claims (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        claim_text TEXT,
        claim_type TEXT, -- 'factual', 'value', 'policy'
        supporting_evidence TEXT, -- JSON array
        counter_arguments TEXT, -- JSON array
        validity_score REAL,
        claim_metadata TEXT, -- JSON with additional claim data
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES sources(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_DEBATE_LOGICAL_FALLACIES_TABLE = """
    CREATE TABLE IF NOT EXISTS debate_logical_fallacies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        argument_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        fallacy_type TEXT, -- 'ad_hominem', 'straw_man', 'false_dilemma', etc.
        fallacy_description TEXT,
        confidence_score REAL,
        context TEXT, -- Where the fallacy was found
        correction_suggestion TEXT,
        fallacy_metadata TEXT, -- JSON with additional fallacy data
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (argument_id) REFERENCES debate_arguments(id),
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    CREATE_DEBATE_REASONING_PATTERNS_TABLE = """
    CREATE TABLE IF NOT EXISTS debate_reasoning_patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        reasoning_type TEXT, -- 'inductive', 'deductive', 'abductive'
        pattern_frequency INTEGER,
        average_strength REAL,
        common_topics TEXT, -- JSON array
        improvement_suggestions TEXT,
        pattern_metadata TEXT, -- JSON with pattern analysis data
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES core_projects(id)
    );"""
    
    # Performance indexes for research tables
    CREATE_RESEARCH_INDEXES = [
        "CREATE INDEX IF NOT EXISTS idx_res_papers_task ON res_papers(task_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_papers_project ON res_papers(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_papers_source ON res_papers(source_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_experimental_task ON res_experimental_context(task_id);",
        "CREATE INDEX IF NOT EXISTS idx_res_experimental_project ON res_experimental_context(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_kru_examinations_task ON kru_examinations(task_id);",
        "CREATE INDEX IF NOT EXISTS idx_kru_questions_exam ON kru_questions(examination_id);",
        "CREATE INDEX IF NOT EXISTS idx_kru_questions_project ON kru_questions(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_debate_arguments_task ON debate_arguments(task_id);",
        "CREATE INDEX IF NOT EXISTS idx_debate_arguments_project ON debate_arguments(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_debate_fallacies_argument ON debate_logical_fallacies(argument_id);"
    ]
    
    @classmethod
    def get_research_tables(cls):
        """Get all research-specific table creation queries"""
        return [
            cls.CREATE_RES_PAPERS_TABLE,
            cls.CREATE_RES_EXPERIMENTAL_CONTEXT_TABLE,
            cls.CREATE_KRU_EXAMINATIONS_TABLE,
            cls.CREATE_KRU_QUESTIONS_TABLE,
            cls.CREATE_KRU_ANSWER_PATTERNS_TABLE,
            cls.CREATE_KRU_SCORING_INSIGHTS_TABLE,
            cls.CREATE_DEBATE_ARGUMENTS_TABLE,
            cls.CREATE_DEBATE_CLAIMS_TABLE,
            cls.CREATE_DEBATE_LOGICAL_FALLACIES_TABLE,
            cls.CREATE_DEBATE_REASONING_PATTERNS_TABLE
        ]
    
    @classmethod
    def get_research_indexes(cls):
        """Get all research-specific index creation queries"""
        return cls.CREATE_RESEARCH_INDEXES
