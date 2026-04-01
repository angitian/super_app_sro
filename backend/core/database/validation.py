"""
Database Validation Utilities
Validates source_id and project_id usage across all services
"""

import logging
from typing import Dict, Any, List, Optional, Tuple

from backend.core.database.connection import db_manager

logger = logging.getLogger("DatabaseValidation")

class DatabaseValidator:
    """Validates database integrity and access patterns"""
    
    @staticmethod
    def validate_user_project_access(user_id: int, project_id: int) -> Tuple[bool, str]:
        """
        Validate that user has access to the specified project
        
        Args:
            user_id: User ID
            project_id: Project ID
            
        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        try:
            with db_manager.get_connection(user_id=user_id) as conn:
                # Check if project exists and belongs to user
                cursor = conn.execute(
                    "SELECT id, project_name FROM core_projects WHERE id = ? AND user_id = ?",
                    (project_id, user_id)
                ).fetchone()
                
                if not cursor:
                    return False, f"Project {project_id} not found or access denied for user {user_id}"
                
                return True, f"Access validated for project {cursor['project_name']}"
                
        except Exception as e:
            logger.error(f"Error validating project access: {e}")
            return False, f"Database error: {str(e)}"
    
    @staticmethod
    def validate_source_project_ownership(user_id: int, project_id: int, source_id: int) -> Tuple[bool, str]:
        """
        Validate that source belongs to the specified project and user has access
        
        Args:
            user_id: User ID
            project_id: Project ID
            source_id: Source ID
            
        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        try:
            # First validate project access
            project_valid, project_msg = DatabaseValidator.validate_user_project_access(user_id, project_id)
            if not project_valid:
                return False, project_msg
            
            with db_manager.get_connection(user_id=user_id) as conn:
                # Check if source exists and belongs to the project
                cursor = conn.execute(
                    "SELECT id, filename FROM sources WHERE id = ? AND project_id = ?",
                    (source_id, project_id)
                ).fetchone()
                
                if not cursor:
                    return False, f"Source {source_id} not found in project {project_id}"
                
                return True, f"Source {cursor['filename']} validated for project {project_id}"
                
        except Exception as e:
            logger.error(f"Error validating source ownership: {e}")
            return False, f"Database error: {str(e)}"
    
    @staticmethod
    def get_project_sources(user_id: int, project_id: int, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all sources for a project with optional status filter
        
        Args:
            user_id: User ID
            project_id: Project ID
            status_filter: Optional status filter (pending, completed, etc.)
            
        Returns:
            List[Dict]: List of sources
        """
        try:
            # Validate access first
            project_valid, _ = DatabaseValidator.validate_user_project_access(user_id, project_id)
            if not project_valid:
                return []
            
            with db_manager.get_connection(user_id=user_id) as conn:
                query = "SELECT * FROM sources WHERE project_id = ?"
                params = [project_id]
                
                if status_filter:
                    query += " AND status = ?"
                    params.append(status_filter)
                
                query += " ORDER BY created_at DESC"
                
                cursor = conn.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Error getting project sources: {e}")
            return []
    
    @staticmethod
    def validate_task_parameters(user_id: int, project_id: int, source_ids: Optional[List[int]] = None) -> Tuple[bool, str]:
        """
        Comprehensive validation for task parameters
        
        Args:
            user_id: User ID
            project_id: Project ID
            source_ids: Optional list of source IDs to validate
            
        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        try:
            # Validate project access
            project_valid, project_msg = DatabaseValidator.validate_user_project_access(user_id, project_id)
            if not project_valid:
                return False, project_msg
            
            # Validate sources if provided
            if source_ids:
                invalid_sources = []
                for source_id in source_ids:
                    source_valid, _ = DatabaseValidator.validate_source_project_ownership(user_id, project_id, source_id)
                    if not source_valid:
                        invalid_sources.append(source_id)
                
                if invalid_sources:
                    return False, f"Invalid sources: {invalid_sources}"
            
            # Check if project has any sources for processing
            sources = DatabaseValidator.get_project_sources(user_id, project_id)
            if not sources:
                return False, f"No sources found in project {project_id}. Please upload files first."
            
            return True, f"Task parameters validated. Found {len(sources)} sources in project."
            
        except Exception as e:
            logger.error(f"Error validating task parameters: {e}")
            return False, f"Validation error: {str(e)}"
    
    @staticmethod
    def get_project_statistics(user_id: int, project_id: int) -> Dict[str, Any]:
        """
        Get comprehensive statistics for a project
        
        Args:
            user_id: User ID
            project_id: Project ID
            
        Returns:
            Dict: Project statistics
        """
        try:
            # Validate access first
            project_valid, _ = DatabaseValidator.validate_user_project_access(user_id, project_id)
            if not project_valid:
                return {}
            
            stats = {
                'sources': {'total': 0, 'by_status': {}, 'by_type': {}},
                'research_papers': 0,
                'experimental_contexts': 0,
                'kru_examinations': 0,
                'kru_questions': 0,
                'debate_arguments': 0,
                'debate_claims': 0,
                'tasks': {'total': 0, 'by_status': {}, 'by_type': {}}
            }
            
            with db_manager.get_connection(user_id=user_id) as conn:
                # Source statistics
                cursor = conn.execute(
                    "SELECT status, COUNT(*) as count FROM sources WHERE project_id = ? GROUP BY status",
                    (project_id,)
                )
                for row in cursor.fetchall():
                    stats['sources']['by_status'][row['status']] = row['count']
                    stats['sources']['total'] += row['count']
                
                # Research papers count
                cursor = conn.execute(
                    "SELECT COUNT(*) as count FROM res_papers WHERE project_id = ?",
                    (project_id,)
                )
                stats['research_papers'] = cursor.fetchone()['count']
                
                # Experimental contexts count
                cursor = conn.execute(
                    "SELECT COUNT(*) as count FROM res_experimental_context WHERE project_id = ?",
                    (project_id,)
                )
                stats['experimental_contexts'] = cursor.fetchone()['count']
                
                # KRU examinations count
                cursor = conn.execute(
                    "SELECT COUNT(*) as count FROM kru_examinations WHERE project_id = ?",
                    (project_id,)
                )
                stats['kru_examinations'] = cursor.fetchone()['count']
                
                # KRU questions count
                cursor = conn.execute(
                    "SELECT COUNT(*) as count FROM kru_questions WHERE project_id = ?",
                    (project_id,)
                )
                stats['kru_questions'] = cursor.fetchone()['count']
                
                # Debate arguments count
                cursor = conn.execute(
                    "SELECT COUNT(*) as count FROM debate_arguments WHERE project_id = ?",
                    (project_id,)
                )
                stats['debate_arguments'] = cursor.fetchone()['count']
                
                # Debate claims count
                cursor = conn.execute(
                    "SELECT COUNT(*) as count FROM debate_claims WHERE project_id = ?",
                    (project_id,)
                )
                stats['debate_claims'] = cursor.fetchone()['count']
                
                # Task statistics (if task_queue table exists)
                try:
                    cursor = conn.execute(
                        "SELECT status, COUNT(*) as count FROM task_queue WHERE project_id = ? GROUP BY status",
                        (project_id,)
                    )
                    for row in cursor.fetchall():
                        stats['tasks']['by_status'][row['status']] = row['count']
                        stats['tasks']['total'] += row['count']
                except Exception:
                    # Task queue table doesn't exist
                    pass
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting project statistics: {e}")
            return {}
    
    @staticmethod
    def audit_data_integrity(user_id: int, project_id: int) -> Dict[str, Any]:
        """
        Audit data integrity for a project
        
        Args:
            user_id: User ID
            project_id: Project ID
            
        Returns:
            Dict: Audit results
        """
        try:
            # Validate access first
            project_valid, _ = DatabaseValidator.validate_user_project_access(user_id, project_id)
            if not project_valid:
                return {'error': 'Access denied'}
            
            audit = {
                'orphaned_records': [],
                'missing_references': [],
                'data_consistency': True,
                'issues': []
            }
            
            with db_manager.get_connection(user_id=user_id) as conn:
                # Check for orphaned research papers (sources that don't exist)
                cursor = conn.execute("""
                    SELECT rp.id, rp.source_id FROM res_papers rp
                    LEFT JOIN sources s ON rp.source_id = s.id
                    WHERE rp.project_id = ? AND s.id IS NULL
                """, (project_id,))
                
                for row in cursor.fetchall():
                    audit['orphaned_records'].append(f"Research paper {row['id']} references non-existent source {row['source_id']}")
                
                # Check for orphaned experimental contexts
                cursor = conn.execute("""
                    SELECT rec.id, rec.source_id FROM res_experimental_context rec
                    LEFT JOIN sources s ON rec.source_id = s.id
                    WHERE rec.project_id = ? AND s.id IS NULL
                """, (project_id,))
                
                for row in cursor.fetchall():
                    audit['orphaned_records'].append(f"Experimental context {row['id']} references non-existent source {row['source_id']}")
                
                # Check for orphaned KRU questions
                cursor = conn.execute("""
                    SELECT kq.id, kq.examination_id FROM kru_questions kq
                    LEFT JOIN kru_examinations ke ON kq.examination_id = ke.id
                    WHERE kq.project_id = ? AND ke.id IS NULL
                """, (project_id,))
                
                for row in cursor.fetchall():
                    audit['orphaned_records'].append(f"KRU question {row['id']} references non-existent examination {row['examination_id']}")
                
                # Check for orphaned debate fallacies
                cursor = conn.execute("""
                    SELECT dlf.id, dlf.argument_id FROM debate_logical_fallacies dlf
                    LEFT JOIN debate_arguments da ON dlf.argument_id = da.id
                    WHERE dlf.project_id = ? AND da.id IS NULL
                """, (project_id,))
                
                for row in cursor.fetchall():
                    audit['orphaned_records'].append(f"Debate fallacy {row['id']} references non-existent argument {row['argument_id']}")
                
                audit['data_consistency'] = len(audit['orphaned_records']) == 0
                
                if not audit['data_consistency']:
                    audit['issues'].append(f"Found {len(audit['orphaned_records'])} orphaned records")
            
            return audit
            
        except Exception as e:
            logger.error(f"Error auditing data integrity: {e}")
            return {'error': str(e), 'data_consistency': False}

# Global validator instance
database_validator = DatabaseValidator()
