"""
KRU Analysis Task Service - Handles KRU_ANALYSIS task type
Analyzes KRU examination questions, answers, and scoring patterns
"""

import os
import logging
import json
import re
from typing import Dict, Any, List, Optional
from datetime import datetime

from backend.core.task_orchestrator import BaseTaskHandler
from backend.shared_models.models import TaskRequest
from backend.core.ai.base_service import AIService
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.logic.utils.text_splitter import TextSplitter
from backend.core.database.persistence_service import persistence_service

logger = logging.getLogger("KRUAnalysisTaskService")

class KRUAnalysisTaskHandler(BaseTaskHandler):
    """Handler for KRU_ANALYSIS task type - analyzes KRU examinations"""
    
    def __init__(self, db_manager, task_id: str):
        super().__init__(db_manager, task_id)
        self.ai_service = AIService(purpose="kru_analysis")
        self.pdf_svc = PDFService()
        self.text_splitter = TextSplitter(chunk_size=2000, chunk_overlap=200)
    
    def get_task_name(self) -> str:
        return "KRU Examination Analysis"
    
    def get_task_type(self) -> str:
        return "kru_analysis"
    
    async def execute(self, request: TaskRequest) -> Dict[str, Any]:
        """Execute KRU analysis pipeline"""
        user_id = request.user_id
        project_id = request.project_id
        
        logger.info(f"🚀 Starting KRU Analysis for User {user_id}, Project {project_id}")
        
        results = {
            "processed_documents": 0,
            "questions_extracted": 0,
            "answer_patterns": 0,
            "difficulty_distribution": {},
            "topic_analysis": {},
            "scoring_insights": {},
            "report_path": None
        }
        
        try:
            # --- Phase 1: Document Discovery ---
            await self.update_progress(10, "Scanning for KRU examination documents...")
            documents = await self._scan_kru_documents(project_id, user_id)
            results["processed_documents"] = len(documents)
            
            if not documents:
                raise Exception("No KRU examination documents found")
            
            # --- Phase 2: Question Extraction ---
            await self.update_progress(20, "Extracting examination questions...")
            all_questions = []
            all_answers = []
            
            for i, doc in enumerate(documents):
                if self.should_stop():
                    raise InterruptedError("Task was stopped")
                    
                progress = 20 + (i / len(documents)) * 20
                await self.update_progress(int(progress), f"Processing: {doc['filename']}")
                
                questions, answers = await self._extract_questions_and_answers(doc)
                all_questions.extend(questions)
                all_answers.extend(answers)
            
            results["questions_extracted"] = len(all_questions)
            logger.info(f"Extracted {len(all_questions)} questions from {len(documents)} documents")
            
            # --- Phase 3: Question Analysis ---
            await self.update_progress(40, "Analyzing question patterns...")
            question_analysis = await self._analyze_question_patterns(all_questions)
            results["difficulty_distribution"] = question_analysis["difficulty"]
            results["topic_analysis"] = question_analysis["topics"]
            
            # --- Phase 4: Answer Pattern Analysis ---
            await self.update_progress(60, "Analyzing answer patterns...")
            answer_analysis = await self._analyze_answer_patterns(all_answers)
            results["answer_patterns"] = answer_analysis["patterns"]
            
            # --- Phase 5: Scoring Analysis ---
            await self.update_progress(80, "Analyzing scoring patterns...")
            scoring_insights = await self._analyze_scoring_patterns(all_questions, all_answers)
            results["scoring_insights"] = scoring_insights
            
            # --- Phase 6: Generate Report ---
            await self.update_progress(95, "Generating KRU analysis report...")
            report_content = await self._generate_kru_report(results, request)
            
            report_path = f"reports/project_{project_id}_kru_analysis_report.md"
            os.makedirs("reports", exist_ok=True)
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_content)
            
            results["report_path"] = report_path
            logger.info(f"✅ KRU Analysis Completed. Report saved to {report_path}")
            
            # Store results in database
            await self._store_kru_results(user_id, project_id, results)
            
            await self.update_progress(100, "KRU analysis completed successfully")
            
            return results
            
        except InterruptedError:
            logger.info(f"KRU analysis task {self.task_id} was stopped")
            raise
        except Exception as e:
            logger.error(f"❌ KRU Analysis Failed: {e}", exc_info=True)
            raise
    
    async def _scan_kru_documents(self, project_id: int, user_id: int) -> List[Dict]:
        """Scan for KRU examination documents"""
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT * FROM sources 
                       WHERE project_id = ? AND (
                           filename LIKE '%kru%' OR 
                           filename LIKE '%exam%' OR 
                           filename LIKE '%test%' OR
                           filename LIKE '%ข้อสอบ%'
                       )""",
                    (project_id,)
                )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to scan KRU documents: {e}")
            return []
    
    async def _extract_questions_and_answers(self, document: Dict) -> tuple:
        """Extract questions and answers from document"""
        try:
            # Read document text
            full_text = self.pdf_svc.read_full_text(document['file_path'])
            
            # Use AI to extract questions and answers
            prompt = f"""
            Extract all examination questions and their corresponding answers from the following text.
            Return as JSON with format:
            {{
                "questions": [
                    {{
                        "question_text": "...",
                        "question_number": "...",
                        "difficulty": "easy|medium|hard",
                        "topic": "...",
                        "points": 10
                    }}
                ],
                "answers": [
                    {{
                        "question_number": "...",
                        "answer_text": "...",
                        "is_correct": true,
                        "explanation": "..."
                    }}
                ]
            }}
            
            Text:
            {full_text[:8000]}
            """
            
            response = await self.ai_service.generate_response(prompt)
            
            # Parse JSON response
            try:
                extracted = json.loads(response)
                return extracted.get("questions", []), extracted.get("answers", [])
            except json.JSONDecodeError:
                # Fallback to regex extraction
                return self._fallback_extraction(full_text)
                
        except Exception as e:
                logger.error(f"Failed to extract Q&A from {document['filename']}: {e}")
                return [], []
    
    def _fallback_extraction(self, text: str) -> tuple:
        """Fallback extraction using regex patterns"""
        questions = []
        answers = []
        
        # Simple regex patterns for Thai/English questions
        question_patterns = [
            r'(\d+)[.)\s]+(.*?)(?=\n\d+[.)\s]|\n[A-Z][.)\s]|\nคำตอบ|$)',
            r'ข้อ\s*(\d+)[.)\s]+(.*?)(?=\nข้อ\s*\d+[.)\s]|\nคำตอบ|$)',
        ]
        
        for pattern in question_patterns:
            matches = re.findall(pattern, text, re.DOTALL | re.MULTILINE)
            for match in matches:
                if len(match) >= 2:
                    questions.append({
                        "question_text": match[1].strip(),
                        "question_number": match[0].strip(),
                        "difficulty": "medium",
                        "topic": "general",
                        "points": 10
                    })
        
        return questions, answers
    
    async def _analyze_question_patterns(self, questions: List[Dict]) -> Dict:
        """Analyze question patterns and difficulty"""
        if not questions:
            return {"difficulty": {}, "topics": {}}
        
        # Count difficulty levels
        difficulty_count = {}
        topic_count = {}
        
        for question in questions:
            difficulty = question.get("difficulty", "medium")
            topic = question.get("topic", "general")
            
            difficulty_count[difficulty] = difficulty_count.get(difficulty, 0) + 1
            topic_count[topic] = topic_count.get(topic, 0) + 1
        
        # Use AI for deeper analysis
        questions_text = json.dumps(questions[:20], ensure_ascii=False)  # Limit for AI processing
        
        prompt = f"""
        Analyze these examination questions and provide insights:
        {questions_text}
        
        Return JSON with:
        {{
            "difficulty": {{
                "easy": count,
                "medium": count, 
                "hard": count
            }},
            "topics": {{
                "mathematics": count,
                "science": count,
                "language": count,
                "general": count
            }},
            "insights": [
                "Key observation about question patterns",
                "Another insight"
            ]
        }}
        """
        
        try:
            response = await self.ai_service.generate_response(prompt)
            analysis = json.loads(response)
            return analysis
        except Exception as e:
            logger.warning(f"AI analysis failed: {e}")
            return {"difficulty": difficulty_count, "topics": topic_count}
    
    async def _analyze_answer_patterns(self, answers: List[Dict]) -> Dict:
        """Analyze answer patterns"""
        if not answers:
            return {"patterns": {}}
        
        # Analyze answer length, correctness patterns, etc.
        patterns = {
            "total_answers": len(answers),
            "correct_answers": sum(1 for a in answers if a.get("is_correct", False)),
            "average_answer_length": 0,
            "common_keywords": {}
        }
        
        # Calculate average answer length
        total_length = sum(len(a.get("answer_text", "")) for a in answers)
        patterns["average_answer_length"] = total_length / len(answers) if answers else 0
        
        return {"patterns": patterns}
    
    async def _analyze_scoring_patterns(self, questions: List[Dict], answers: List[Dict]) -> Dict:
        """Analyze scoring patterns and insights"""
        insights = {
            "total_points": sum(q.get("points", 0) for q in questions),
            "average_points_per_question": 0,
            "difficulty_point_correlation": {},
            "recommendations": []
        }
        
        if questions:
            insights["average_points_per_question"] = insights["total_points"] / len(questions)
        
        # Generate recommendations using AI
        sample_data = {
            "questions_count": len(questions),
            "answers_count": len(answers),
            "total_points": insights["total_points"]
        }
        
        prompt = f"""
        Based on this KRU examination data, provide scoring insights and recommendations:
        {json.dumps(sample_data)}
        
        Return JSON with:
        {{
            "insights": [
                "Insight about scoring distribution",
                "Observation about difficulty vs points"
            ],
            "recommendations": [
                "Recommendation for improvement",
                "Another suggestion"
            ]
        }}
        """
        
        try:
            response = await self.ai_service.generate_response(prompt)
            ai_insights = json.loads(response)
            insights.update(ai_insights)
        except Exception as e:
            logger.warning(f"AI insights analysis failed: {e}")
            insights["recommendations"] = ["Review question difficulty distribution", "Analyze answer correctness patterns"]
        
        return insights
    
    async def _generate_kru_report(self, results: Dict, request: TaskRequest) -> str:
        """Generate comprehensive KRU analysis report"""
        report = f"""# KRU Examination Analysis Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Project ID:** {request.project_id}  
**User ID:** {request.user_id}

## Executive Summary

This report provides a comprehensive analysis of KRU examination materials, including question patterns, difficulty distribution, and scoring insights.

## Key Metrics

- **Documents Processed:** {results['processed_documents']}
- **Questions Extracted:** {results['questions_extracted']}
- **Answer Patterns Identified:** {results['answer_patterns']}

## Question Analysis

### Difficulty Distribution
"""
        
        for difficulty, count in results.get('difficulty_distribution', {}).items():
            report += f"- **{difficulty.title()}:** {count} questions\n"
        
        report += f"""
### Topic Analysis
"""
        
        for topic, count in results.get('topic_analysis', {}).items():
            if isinstance(count, dict):
                report += f"- **{topic.title()}:** {sum(count.values())} questions\n"
            else:
                report += f"- **{topic.title()}:** {count} questions\n"
        
        report += f"""
## Scoring Insights

- **Total Points:** {results.get('scoring_insights', {}).get('total_points', 0)}
- **Average Points per Question:** {results.get('scoring_insights', {}).get('average_points_per_question', 0):.1f}

## Recommendations

"""
        
        recommendations = results.get('scoring_insights', {}).get('recommendations', [])
        if recommendations:
            for i, rec in enumerate(recommendations, 1):
                report += f"{i}. {rec}\n"
        else:
            report += "- Review question difficulty distribution\n"
            report += "- Analyze answer correctness patterns\n"
        
        report += f"""
## Technical Details

- **Task ID:** {self.task_id}
- **Processing Time:** {datetime.now().isoformat()}
- **Report Version:** 1.0

---
*Report generated by SRO KRU Analysis System*
"""
        
        return report
    
    async def _store_kru_results(self, user_id: int, project_id: int, results: Dict[str, Any]):
        """Store KRU analysis results in database tables"""
        try:
            # Get processed KRU documents for this project
            documents = await self._scan_kru_documents(project_id, user_id)
            
            for doc in documents:
                source_id = doc['id']
                
                # Extract examination information
                exam_data = await self._extract_examination_metadata(doc)
                if exam_data:
                    exam_id = await persistence_service.store_kru_examination(
                        self.task_id, user_id, project_id, source_id, exam_data
                    )
                    
                    # Extract and store questions
                    questions, _ = await self._extract_questions_and_answers(doc)
                    if questions and exam_id:
                        await persistence_service.store_kru_questions(
                            exam_id, self.task_id, user_id, project_id, source_id, questions
                        )
                    
                    # Store analysis results
                    analysis_data = {
                        'answer_patterns': results.get('answer_patterns', []),
                        'scoring_insights': [results.get('scoring_insights', {})]
                    }
                    if exam_id:
                        await persistence_service.store_kru_analysis_results(
                            self.task_id, user_id, project_id, exam_id, analysis_data
                        )
            
            logger.info(f"Stored KRU analysis results for {len(documents)} documents in database")
            
        except Exception as e:
            logger.error(f"Failed to store KRU results: {e}")
            # Don't raise - this is non-critical for the main task
    
    async def _extract_examination_metadata(self, document: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract examination metadata from document using AI"""
        try:
            full_text = self.pdf_svc.read_full_text(document['file_path'])
            
            prompt = f"""
            Extract examination metadata from this KRU examination document. Return JSON with:
            {{
                "exam_title": "Exam title",
                "exam_year": 2023,
                "subject": "Subject name",
                "grade_level": "Grade level",
                "exam_type": "midterm|final|quiz|assignment",
                "total_questions": 50,
                "total_points": 100,
                "duration_minutes": 120,
                "difficulty_distribution": {{"easy": 20, "medium": 25, "hard": 5}},
                "exam_metadata": {{"exam_board": "KRU", "region": "Bangkok"}}
            }}
            
            Text (first 3000 characters):
            {full_text[:3000]}
            """
            
            response = await self.ai_service.generate_response(prompt)
            
            try:
                exam_data = json.loads(response)
                
                # Validate required fields
                if exam_data.get('exam_title') and exam_data.get('subject'):
                    return exam_data
                    
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse examination metadata for source {document['id']}")
                
        except Exception as e:
            logger.error(f"Error extracting examination metadata from source {document['id']}: {e}")
        
        return None
