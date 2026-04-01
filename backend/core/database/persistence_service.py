"""
Persistence Service for Task Orchestrator
Handles data storage and retrieval for all task types with proper source_id and project_id validation
"""

import json
import logging
from typing import Dict, Any, List, Optional

from backend.core.database.connection import db_manager

logger = logging.getLogger("PersistenceService")

class PersistenceService:
    """Service for persisting task results with proper validation"""
    
    def __init__(self, db_manager):
        self.db_manager = db_manager
    
    def validate_source_project_access(self, user_id: int, project_id: int, source_id: Optional[int] = None) -> bool:
        """
        Validate that user has access to the project and source belongs to the project
        
        Args:
            user_id: User ID
            project_id: Project ID 
            source_id: Optional source ID to validate
            
        Returns:
            bool: True if access is valid
        """
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                # Check if user has access to project
                cursor = conn.execute(
                    "SELECT id FROM core_projects WHERE user_id = ? AND id = ?",
                    (user_id, project_id)
                ).fetchone()
                
                if not cursor:
                    logger.error(f"User {user_id} does not have access to project {project_id}")
                    return False
                
                # If source_id provided, validate it belongs to the project
                if source_id:
                    source = conn.execute(
                        "SELECT id FROM sources WHERE id = ? AND project_id = ?",
                        (source_id, project_id)
                    ).fetchone()
                    
                    if not source:
                        logger.error(f"Source {source_id} does not belong to project {project_id}")
                        return False
                
                return True
                
        except Exception as e:
            logger.error(f"Error validating source/project access: {e}")
            return False
    
    async def store_research_paper(self, task_id: str, user_id: int, project_id: int, 
                                 source_id: int, paper_data: Dict[str, Any]) -> int:
        """
        Store research paper data in res_papers table
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            source_id: Source ID
            paper_data: Paper information
            
        Returns:
            int: ID of inserted record
        """
        if not self.validate_source_project_access(user_id, project_id, source_id):
            raise ValueError("Invalid source/project access")
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.execute("""
                    INSERT INTO res_papers (
                        task_id, source_id, project_id, user_id,
                        title, authors, abstract, keywords, methodology,
                        findings, conclusions, publication_year, journal,
                        doi, paper_type, quality_score, extraction_metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    task_id, source_id, project_id, user_id,
                    paper_data.get('title'),
                    json.dumps(paper_data.get('authors', [])),
                    paper_data.get('abstract'),
                    json.dumps(paper_data.get('keywords', [])),
                    paper_data.get('methodology'),
                    paper_data.get('findings'),
                    paper_data.get('conclusions'),
                    paper_data.get('publication_year'),
                    paper_data.get('journal'),
                    paper_data.get('doi'),
                    paper_data.get('paper_type'),
                    paper_data.get('quality_score'),
                    json.dumps(paper_data.get('extraction_metadata', {}))
                ))
                
                record_id = cursor.lastrowid
                logger.info(f"Stored research paper {record_id} for task {task_id}")
                return record_id
                
        except Exception as e:
            logger.error(f"Error storing research paper: {e}")
            raise
    
    async def store_experimental_context(self, task_id: str, user_id: int, project_id: int,
                                       source_id: int, context_data: Dict[str, Any]) -> int:
        """
        Store experimental context data in res_experimental_context table
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            source_id: Source ID
            context_data: Experimental context information
            
        Returns:
            int: ID of inserted record
        """
        if not self.validate_source_project_access(user_id, project_id, source_id):
            raise ValueError("Invalid source/project access")
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.execute("""
                    INSERT INTO res_experimental_context (
                        task_id, source_id, project_id, user_id,
                        experiment_type, sample_size, population, methodology,
                        instruments, variables, hypotheses, results_summary,
                        statistical_methods, limitations, ethical_considerations,
                        context_metadata, confidence_level
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    task_id, source_id, project_id, user_id,
                    context_data.get('experiment_type'),
                    context_data.get('sample_size'),
                    context_data.get('population'),
                    context_data.get('methodology'),
                    json.dumps(context_data.get('instruments', [])),
                    json.dumps(context_data.get('variables', {})),
                    json.dumps(context_data.get('hypotheses', [])),
                    context_data.get('results_summary'),
                    json.dumps(context_data.get('statistical_methods', [])),
                    context_data.get('limitations'),
                    context_data.get('ethical_considerations'),
                    json.dumps(context_data.get('context_metadata', {})),
                    context_data.get('confidence_level')
                ))
                
                record_id = cursor.lastrowid
                logger.info(f"Stored experimental context {record_id} for task {task_id}")
                return record_id
                
        except Exception as e:
            logger.error(f"Error storing experimental context: {e}")
            raise
    
    async def store_kru_examination(self, task_id: str, user_id: int, project_id: int,
                                  source_id: int, exam_data: Dict[str, Any]) -> int:
        """
        Store KRU examination data
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            source_id: Source ID
            exam_data: Examination information
            
        Returns:
            int: ID of inserted examination record
        """
        if not self.validate_source_project_access(user_id, project_id, source_id):
            raise ValueError("Invalid source/project access")
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.execute("""
                    INSERT INTO kru_examinations (
                        task_id, source_id, project_id, user_id,
                        exam_title, exam_year, subject, grade_level, exam_type,
                        total_questions, total_points, duration_minutes,
                        difficulty_distribution, exam_metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    task_id, source_id, project_id, user_id,
                    exam_data.get('exam_title'),
                    exam_data.get('exam_year'),
                    exam_data.get('subject'),
                    exam_data.get('grade_level'),
                    exam_data.get('exam_type'),
                    exam_data.get('total_questions'),
                    exam_data.get('total_points'),
                    exam_data.get('duration_minutes'),
                    json.dumps(exam_data.get('difficulty_distribution', {})),
                    json.dumps(exam_data.get('exam_metadata', {}))
                ))
                
                exam_id = cursor.lastrowid
                logger.info(f"Stored KRU examination {exam_id} for task {task_id}")
                return exam_id
                
        except Exception as e:
            logger.error(f"Error storing KRU examination: {e}")
            raise
    
    async def store_kru_questions(self, examination_id: int, task_id: str, user_id: int,
                                project_id: int, source_id: int, questions: List[Dict[str, Any]]) -> List[int]:
        """
        Store multiple KRU questions
        
        Args:
            examination_id: Parent examination ID
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            source_id: Source ID
            questions: List of question data
            
        Returns:
            List[int]: List of inserted question IDs
        """
        if not self.validate_source_project_access(user_id, project_id, source_id):
            raise ValueError("Invalid source/project access")
        
        question_ids = []
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                for question in questions:
                    cursor = conn.execute("""
                        INSERT INTO kru_questions (
                            examination_id, task_id, source_id, project_id,
                            question_number, question_text, question_type,
                            difficulty_level, topic, subtopic, points,
                            correct_answer, explanation, learning_objective,
                            cognitive_level, question_metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        examination_id, task_id, source_id, project_id,
                        question.get('question_number'),
                        question.get('question_text'),
                        question.get('question_type'),
                        question.get('difficulty_level'),
                        question.get('topic'),
                        question.get('subtopic'),
                        question.get('points'),
                        question.get('correct_answer'),
                        question.get('explanation'),
                        question.get('learning_objective'),
                        question.get('cognitive_level'),
                        json.dumps(question.get('question_metadata', {}))
                    ))
                    
                    question_ids.append(cursor.lastrowid)
                
                logger.info(f"Stored {len(question_ids)} KRU questions for examination {examination_id}")
                return question_ids
                
        except Exception as e:
            logger.error(f"Error storing KRU questions: {e}")
            raise
    
    async def store_kru_analysis_results(self, task_id: str, user_id: int, project_id: int,
                                       examination_id: int, analysis_data: Dict[str, Any]) -> Dict[str, int]:
        """
        Store KRU analysis results (answer patterns and scoring insights)
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            examination_id: Examination ID
            analysis_data: Analysis results
            
        Returns:
            Dict[str, int]: IDs of stored records
        """
        if not self.validate_source_project_access(user_id, project_id):
            raise ValueError("Invalid project access")
        
        result_ids = {}
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                # Store answer patterns
                for pattern in analysis_data.get('answer_patterns', []):
                    cursor = conn.execute("""
                        INSERT INTO kru_answer_patterns (
                            task_id, examination_id, project_id, user_id,
                            pattern_type, pattern_description, frequency,
                            confidence_score, example_answers, improvement_suggestions,
                            pattern_metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        task_id, examination_id, project_id, user_id,
                        pattern.get('pattern_type'),
                        pattern.get('pattern_description'),
                        pattern.get('frequency'),
                        pattern.get('confidence_score'),
                        json.dumps(pattern.get('example_answers', [])),
                        pattern.get('improvement_suggestions'),
                        json.dumps(pattern.get('pattern_metadata', {}))
                    ))
                    result_ids['answer_pattern'] = cursor.lastrowid
                
                # Store scoring insights
                for insight in analysis_data.get('scoring_insights', []):
                    cursor = conn.execute("""
                        INSERT INTO kru_scoring_insights (
                            task_id, examination_id, project_id, user_id,
                            insight_type, insight_data, recommendation, confidence_score
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        task_id, examination_id, project_id, user_id,
                        insight.get('insight_type'),
                        json.dumps(insight.get('insight_data', {})),
                        insight.get('recommendation'),
                        insight.get('confidence_score')
                    ))
                    result_ids['scoring_insight'] = cursor.lastrowid
                
                logger.info(f"Stored KRU analysis results for task {task_id}")
                return result_ids
                
        except Exception as e:
            logger.error(f"Error storing KRU analysis results: {e}")
            raise
    
    async def store_debate_arguments(self, task_id: str, user_id: int, project_id: int,
                                   source_id: int, arguments: List[Dict[str, Any]]) -> List[int]:
        """
        Store debate arguments
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            source_id: Source ID
            arguments: List of argument data
            
        Returns:
            List[int]: List of stored argument IDs
        """
        if not self.validate_source_project_access(user_id, project_id, source_id):
            raise ValueError("Invalid source/project access")
        
        argument_ids = []
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                for argument in arguments:
                    cursor = conn.execute("""
                        INSERT INTO debate_arguments (
                            task_id, source_id, project_id, user_id,
                            argument_text, claim, evidence, reasoning_type,
                            strength, position, confidence_score, argument_metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        task_id, source_id, project_id, user_id,
                        argument.get('argument_text'),
                        argument.get('claim'),
                        argument.get('evidence'),
                        argument.get('reasoning_type'),
                        argument.get('strength'),
                        argument.get('position'),
                        argument.get('confidence_score'),
                        json.dumps(argument.get('argument_metadata', {}))
                    ))
                    
                    argument_id = cursor.lastrowid
                    argument_ids.append(argument_id)
                    
                    # Store associated fallacies if any
                    fallacies = argument.get('fallacies', [])
                    if fallacies:
                        await self.store_debate_fallacies(task_id, user_id, project_id, argument_id, fallacies)
                
                logger.info(f"Stored {len(argument_ids)} debate arguments for task {task_id}")
                return argument_ids
                
        except Exception as e:
            logger.error(f"Error storing debate arguments: {e}")
            raise
    
    async def store_debate_claims(self, task_id: str, user_id: int, project_id: int,
                                source_id: int, claims: List[Dict[str, Any]]) -> List[int]:
        """
        Store debate claims
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            source_id: Source ID
            claims: List of claim data
            
        Returns:
            List[int]: List of stored claim IDs
        """
        if not self.validate_source_project_access(user_id, project_id, source_id):
            raise ValueError("Invalid source/project access")
        
        claim_ids = []
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                for claim in claims:
                    cursor = conn.execute("""
                        INSERT INTO debate_claims (
                            task_id, source_id, project_id, user_id,
                            claim_text, claim_type, supporting_evidence,
                            counter_arguments, validity_score, claim_metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        task_id, source_id, project_id, user_id,
                        claim.get('claim_text'),
                        claim.get('claim_type'),
                        json.dumps(claim.get('supporting_evidence', [])),
                        json.dumps(claim.get('counter_arguments', [])),
                        claim.get('validity_score'),
                        json.dumps(claim.get('claim_metadata', {}))
                    ))
                    
                    claim_ids.append(cursor.lastrowid)
                
                logger.info(f"Stored {len(claim_ids)} debate claims for task {task_id}")
                return claim_ids
                
        except Exception as e:
            logger.error(f"Error storing debate claims: {e}")
            raise
    
    async def store_debate_fallacies(self, task_id: str, user_id: int, project_id: int,
                                   argument_id: int, fallacies: List[Dict[str, Any]]) -> List[int]:
        """
        Store debate logical fallacies
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            argument_id: Parent argument ID
            fallacies: List of fallacy data
            
        Returns:
            List[int]: List of stored fallacy IDs
        """
        fallacy_ids = []
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                for fallacy in fallacies:
                    cursor = conn.execute("""
                        INSERT INTO debate_logical_fallacies (
                            task_id, argument_id, project_id, user_id,
                            fallacy_type, fallacy_description, confidence_score,
                            context, correction_suggestion, fallacy_metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        task_id, argument_id, project_id, user_id,
                        fallacy.get('fallacy_type'),
                        fallacy.get('fallacy_description'),
                        fallacy.get('confidence_score'),
                        fallacy.get('context'),
                        fallacy.get('correction_suggestion'),
                        json.dumps(fallacy.get('fallacy_metadata', {}))
                    ))
                    
                    fallacy_ids.append(cursor.lastrowid)
                
                logger.info(f"Stored {len(fallacy_ids)} debate fallacies for argument {argument_id}")
                return fallacy_ids
                
        except Exception as e:
            logger.error(f"Error storing debate fallacies: {e}")
            raise
    
    async def store_debate_reasoning_patterns(self, task_id: str, user_id: int, project_id: int,
                                            patterns: List[Dict[str, Any]]) -> List[int]:
        """
        Store debate reasoning patterns
        
        Args:
            task_id: Task identifier
            user_id: User ID
            project_id: Project ID
            patterns: List of reasoning pattern data
            
        Returns:
            List[int]: List of stored pattern IDs
        """
        if not self.validate_source_project_access(user_id, project_id):
            raise ValueError("Invalid project access")
        
        pattern_ids = []
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                for pattern in patterns:
                    cursor = conn.execute("""
                        INSERT INTO debate_reasoning_patterns (
                            task_id, project_id, user_id, reasoning_type,
                            pattern_frequency, average_strength, common_topics,
                            improvement_suggestions, pattern_metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        task_id, project_id, user_id,
                        pattern.get('reasoning_type'),
                        pattern.get('pattern_frequency'),
                        pattern.get('average_strength'),
                        json.dumps(pattern.get('common_topics', [])),
                        pattern.get('improvement_suggestions'),
                        json.dumps(pattern.get('pattern_metadata', {}))
                    ))
                    
                    pattern_ids.append(cursor.lastrowid)
                
                logger.info(f"Stored {len(pattern_ids)} debate reasoning patterns for task {task_id}")
                return pattern_ids
                
        except Exception as e:
            logger.error(f"Error storing debate reasoning patterns: {e}")
            raise
    
    def get_research_data(self, user_id: int, project_id: int, table: str, 
                         filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Retrieve research data with proper access validation
        
        Args:
            user_id: User ID
            project_id: Project ID
            table: Table name to query
            filters: Optional filters
            
        Returns:
            List[Dict]: Query results
        """
        if not self.validate_source_project_access(user_id, project_id):
            raise ValueError("Invalid project access")
        
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                query = f"SELECT * FROM {table} WHERE project_id = ?"
                params = [project_id]
                
                if filters:
                    for key, value in filters.items():
                        query += f" AND {key} = ?"
                        params.append(value)
                
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()
                
                # Convert to list of dicts and parse JSON fields
                results = []
                for row in rows:
                    row_dict = dict(row)
                    # Parse JSON fields
                    for key, value in row_dict.items():
                        if isinstance(value, str) and (key.endswith('_json') or 
                                                      key in ['authors', 'keywords', 'instruments', 
                                                             'variables', 'hypotheses', 'supporting_evidence',
                                                             'counter_arguments', 'common_topics']):
                            try:
                                row_dict[key] = json.loads(value)
                            except (json.JSONDecodeError, TypeError):
                                pass
                    results.append(row_dict)
                
                return results
                
        except Exception as e:
            logger.error(f"Error retrieving research data from {table}: {e}")
            raise

# Global persistence service instance
persistence_service = PersistenceService(db_manager)
