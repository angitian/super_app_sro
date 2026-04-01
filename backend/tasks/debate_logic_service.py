"""
Debate Logic Analysis Task Service - Handles DEBATE_LOGIC task type
Analyzes argument structure, logical fallacies, and debate patterns
"""

import os
import logging
import json
import re
from typing import Dict, Any, List, Tuple
from datetime import datetime

from backend.core.task_orchestrator import BaseTaskHandler
from backend.shared_models.models import TaskRequest
from backend.core.ai.base_service import AIService
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.logic.utils.text_splitter import TextSplitter
from backend.core.database.persistence_service import persistence_service

logger = logging.getLogger("DebateLogicTaskService")

class DebateLogicTaskHandler(BaseTaskHandler):
    """Handler for DEBATE_LOGIC task type - analyzes debate arguments and logic"""
    
    def __init__(self, db_manager, task_id: str):
        super().__init__(db_manager, task_id)
        self.ai_service = AIService(purpose="debate_logic")
        self.pdf_svc = PDFService()
        self.text_splitter = TextSplitter(chunk_size=1500, chunk_overlap=300)
    
    def get_task_name(self) -> str:
        return "Debate Logic Analysis"
    
    def get_task_type(self) -> str:
        return "debate_logic"
    
    async def execute(self, request: TaskRequest) -> Dict[str, Any]:
        """Execute debate logic analysis pipeline"""
        user_id = request.user_id
        project_id = request.project_id
        
        logger.info(f"🚀 Starting Debate Logic Analysis for User {user_id}, Project {project_id}")
        
        results = {
            "processed_documents": 0,
            "arguments_extracted": 0,
            "logical_fallacies": 0,
            "argument_strength_score": 0,
            "reasoning_patterns": {},
            "fallacy_analysis": {},
            "debate_structure": {},
            "report_path": None
        }
        
        try:
            # --- Phase 1: Document Discovery ---
            await self.update_progress(10, "Scanning for debate documents...")
            documents = await self._scan_debate_documents(project_id, user_id)
            results["processed_documents"] = len(documents)
            
            if not documents:
                raise Exception("No debate documents found")
            
            # --- Phase 2: Argument Extraction ---
            await self.update_progress(20, "Extracting arguments and claims...")
            all_arguments = []
            all_claims = []
            
            for i, doc in enumerate(documents):
                if self.should_stop():
                    raise InterruptedError("Task was stopped")
                    
                progress = 20 + (i / len(documents)) * 20
                await self.update_progress(int(progress), f"Processing: {doc['filename']}")
                
                arguments, claims = await self._extract_arguments_and_claims(doc)
                all_arguments.extend(arguments)
                all_claims.extend(claims)
            
            results["arguments_extracted"] = len(all_arguments)
            logger.info(f"Extracted {len(all_arguments)} arguments from {len(documents)} documents")
            
            # --- Phase 3: Logical Fallacy Detection ---
            await self.update_progress(40, "Detecting logical fallacies...")
            fallacy_analysis = await self._detect_logical_fallacies(all_arguments)
            results["logical_fallacies"] = len(fallacy_analysis.get("fallacies", []))
            results["fallacy_analysis"] = fallacy_analysis
            
            # --- Phase 4: Argument Strength Analysis ---
            await self.update_progress(60, "Analyzing argument strength...")
            strength_analysis = await self._analyze_argument_strength(all_arguments)
            results["argument_strength_score"] = strength_analysis.get("overall_score", 0)
            results["reasoning_patterns"] = strength_analysis.get("patterns", {})
            
            # --- Phase 5: Debate Structure Analysis ---
            await self.update_progress(80, "Analyzing debate structure...")
            structure_analysis = await self._analyze_debate_structure(all_arguments, all_claims)
            results["debate_structure"] = structure_analysis
            
            # --- Phase 6: Generate Report ---
            await self.update_progress(95, "Generating debate logic report...")
            report_content = await self._generate_debate_report(results, request)
            
            report_path = f"reports/project_{project_id}_debate_logic_report.md"
            os.makedirs("reports", exist_ok=True)
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_content)
            
            results["report_path"] = report_path
            await self.update_progress(100, "Debate logic analysis completed successfully")
            
            # Store results in database
            await self._store_debate_results(user_id, project_id, all_arguments, all_claims, results)
            
            logger.info(f"✅ Debate Logic Analysis Completed. Report saved to {report_path}")
            return results
            
        except InterruptedError:
            logger.info(f"Debate logic task {self.task_id} was stopped")
            raise
        except Exception as e:
            logger.error(f"❌ Debate Logic Analysis Failed: {e}", exc_info=True)
            raise
    
    async def _scan_debate_documents(self, project_id: int, user_id: int) -> List[Dict]:
        """Scan for debate-related documents"""
        try:
            with self.db_manager.get_connection(user_id=user_id) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT * FROM sources 
                       WHERE project_id = ? AND (
                           filename LIKE '%debate%' OR 
                           filename LIKE '%argument%' OR 
                           filename LIKE '%logic%' OR
                           filename LIKE '%โต้วาที%' OR
                           filename LIKE '%เหตุผล%'
                       )""",
                    (project_id,)
                )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to scan debate documents: {e}")
            return []
    
    async def _extract_arguments_and_claims(self, document: Dict) -> Tuple[List[Dict], List[Dict]]:
        """Extract arguments and claims from document"""
        try:
            # Read document text
            full_text = self.pdf_svc.read_full_text(document['file_path'])
            
            # Use AI to extract arguments and claims
            prompt = f"""
            Extract all arguments, claims, and reasoning patterns from the following text.
            Return as JSON with format:
            {{
                "arguments": [
                    {{
                        "argument_text": "...",
                        "claim": "...",
                        "evidence": "...",
                        "reasoning_type": "inductive|deductive|abductive",
                        "strength": "weak|moderate|strong",
                        "position": "pro|con|neutral"
                    }}
                ],
                "claims": [
                    {{
                        "claim_text": "...",
                        "type": "factual|value|policy",
                        "supporting_evidence": ["..."],
                        "counter_arguments": ["..."]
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
                return extracted.get("arguments", []), extracted.get("claims", [])
            except json.JSONDecodeError:
                # Fallback to regex extraction
                return self._fallback_argument_extraction(full_text)
                
        except Exception as e:
            logger.error(f"Failed to extract arguments from {document['filename']}: {e}")
            return [], []
    
    def _fallback_argument_extraction(self, text: str) -> Tuple[List[Dict], List[Dict]]:
        """Fallback extraction using regex patterns"""
        arguments = []
        claims = []
        
        # Simple regex patterns for argument indicators
        argument_indicators = [
            r'(therefore|thus|consequently|so|because|since|as)[,\s]+(.*?)(?=\.|\n|$)',
            r'(ดังนั้น|ดังที่กล่าว|เนื่องจาก|ฉะนั้น)[,\s]+(.*?)(?=\.|\n|$)',
        ]
        
        for pattern in argument_indicators:
            matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                if len(match) >= 2:
                    arguments.append({
                        "argument_text": match[1].strip(),
                        "claim": match[1].strip()[:100],
                        "evidence": "",
                        "reasoning_type": "deductive",
                        "strength": "moderate",
                        "position": "neutral"
                    })
        
        return arguments, claims
    
    async def _detect_logical_fallacies(self, arguments: List[Dict]) -> Dict:
        """Detect logical fallacies in arguments"""
        if not arguments:
            return {"fallacies": [], "fallacy_types": {}}
        
        fallacies = []
        fallacy_types = {}
        
        # Common logical fallacies patterns
        fallacy_patterns = {
            "ad_hominem": r"(you're|you are|idiot|stupid|foolish)",
            "straw_man": r"(so you're saying|that means|misrepresenting)",
            "false_dilemma": r"(either|or|if not|then)",
            "slippery_slope": r"(will lead to|inevitably|ultimately)",
            "appeal_to_authority": r"(expert says|studies show|research proves)",
            "circular_reasoning": r"(because it is|it is because)",
            "hasty_generalization": r"(all|every|always|never)",
        }
        
        for arg in arguments:
            arg_text = arg.get("argument_text", "").lower()
            
            for fallacy_type, pattern in fallacy_patterns.items():
                if re.search(pattern, arg_text):
                    fallacies.append({
                        "argument_text": arg.get("argument_text", "")[:200],
                        "fallacy_type": fallacy_type,
                        "confidence": 0.7,
                        "explanation": f"Detected {fallacy_type.replace('_', ' ')} pattern"
                    })
                    
                    fallacy_types[fallacy_type] = fallacy_types.get(fallacy_type, 0) + 1
        
        # Use AI for more sophisticated fallacy detection
        sample_arguments = json.dumps(arguments[:10], ensure_ascii=False)
        
        prompt = f"""
        Analyze these arguments for logical fallacies:
        {sample_arguments}
        
        Return JSON with:
        {{
            "fallacies": [
                {{
                    "argument_text": "...",
                    "fallacy_type": "ad_hominem|straw_man|false_dilemma|slippery_slope|appeal_to_authority|circular_reasoning|hasty_generalization",
                    "confidence": 0.8,
                    "explanation": "Why this is a fallacy"
                }}
            ],
            "fallacy_types": {{
                "ad_hominem": count,
                "straw_man": count
            }}
        }}
        """
        
        try:
            response = await self.ai_service.generate_response(prompt)
            ai_fallacies = json.loads(response)
            
            # Merge AI results with pattern matching
            fallacies.extend(ai_fallacies.get("fallacies", []))
            
            for fallacy_type, count in ai_fallacies.get("fallacy_types", {}).items():
                fallacy_types[fallacy_type] = fallacy_types.get(fallacy_type, 0) + count
                
        except Exception as e:
            logger.warning(f"AI fallacy detection failed: {e}")
        
        return {"fallacies": fallacies, "fallacy_types": fallacy_types}
    
    async def _analyze_argument_strength(self, arguments: List[Dict]) -> Dict:
        """Analyze the strength of arguments"""
        if not arguments:
            return {"overall_score": 0, "patterns": {}}
        
        # Calculate basic strength metrics
        strength_scores = []
        reasoning_types = {}
        
        for arg in arguments:
            strength = arg.get("strength", "moderate")
            reasoning = arg.get("reasoning_type", "deductive")
            
            # Convert strength to numeric score
            strength_map = {"weak": 0.3, "moderate": 0.6, "strong": 0.9}
            score = strength_map.get(strength, 0.6)
            strength_scores.append(score)
            
            reasoning_types[reasoning] = reasoning_types.get(reasoning, 0) + 1
        
        overall_score = sum(strength_scores) / len(strength_scores) if strength_scores else 0
        
        # Use AI for deeper analysis
        sample_arguments = json.dumps(arguments[:15], ensure_ascii=False)
        
        prompt = f"""
        Analyze the argument strength and reasoning patterns:
        {sample_arguments}
        
        Return JSON with:
        {{
            "overall_score": 0.75,
            "patterns": {{
                "reasoning_distribution": {{
                    "deductive": count,
                    "inductive": count,
                    "abductive": count
                }},
                "strength_factors": [
                    "Strong evidence support",
                    "Logical consistency",
                    "Weak: insufficient evidence"
                ],
                "improvement_suggestions": [
                    "Provide more evidence",
                    "Address counter-arguments"
                ]
            }}
        }}
        """
        
        try:
            response = await self.ai_service.generate_response(prompt)
            ai_analysis = json.loads(response)
            
            return {
                "overall_score": ai_analysis.get("overall_score", overall_score),
                "patterns": ai_analysis.get("patterns", {
                    "reasoning_distribution": reasoning_types,
                    "strength_factors": [],
                    "improvement_suggestions": []
                })
            }
        except Exception as e:
            logger.warning(f"AI strength analysis failed: {e}")
            return {
                "overall_score": overall_score,
                "patterns": {"reasoning_distribution": reasoning_types}
            }
    
    async def _analyze_debate_structure(self, arguments: List[Dict], claims: List[Dict]) -> Dict:
        """Analyze overall debate structure"""
        structure = {
            "total_arguments": len(arguments),
            "total_claims": len(claims),
            "argument_types": {},
            "claim_types": {},
            "debate_balance": {},
            "key_themes": []
        }
        
        # Analyze argument positions
        positions = {}
        for arg in arguments:
            position = arg.get("position", "neutral")
            positions[position] = positions.get(position, 0) + 1
        
        structure["debate_balance"] = positions
        
        # Analyze claim types
        claim_type_count = {}
        for claim in claims:
            claim_type = claim.get("type", "factual")
            claim_type_count[claim_type] = claim_type_count.get(claim_type, 0) + 1
        
        structure["claim_types"] = claim_type_count
        
        # Extract key themes using AI
        if arguments:
            sample_text = " ".join([arg.get("argument_text", "") for arg in arguments[:10]])
            
            prompt = f"""
            Extract key themes and topics from these debate arguments:
            {sample_text[:2000]}
            
            Return JSON with:
            {{
                "key_themes": [
                    "Theme 1: description",
                    "Theme 2: description"
                ],
                "argument_types": {{
                    "pro": count,
                    "con": count,
                    "neutral": count
                }}
            }}
            """
            
            try:
                response = await self.ai_service.generate_response(prompt)
                themes_analysis = json.loads(response)
                
                structure["key_themes"] = themes_analysis.get("key_themes", [])
                structure["argument_types"] = themes_analysis.get("argument_types", {})
                
            except Exception as e:
                logger.warning(f"Theme extraction failed: {e}")
                structure["key_themes"] = ["General debate topics"]
        
        return structure
    
    async def _generate_debate_report(self, results: Dict, request: TaskRequest) -> str:
        """Generate comprehensive debate logic analysis report"""
        report = f"""# Debate Logic Analysis Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Project ID:** {request.project_id}  
**User ID:** {request.user_id}

## Executive Summary

This report provides a comprehensive analysis of debate arguments, logical reasoning patterns, and fallacies identified in the provided documents.

## Key Metrics

- **Documents Processed:** {results['processed_documents']}
- **Arguments Extracted:** {results['arguments_extracted']}
- **Logical Fallacies Detected:** {results['logical_fallacies']}
- **Overall Argument Strength:** {results.get('argument_strength_score', 0):.1%}

## Argument Analysis

### Argument Strength
The overall argument strength score is **{results.get('argument_strength_score', 0):.1%}**, indicating the quality and persuasiveness of the arguments presented.

### Reasoning Patterns
"""
        
        reasoning_patterns = results.get('reasoning_patterns', {}).get('reasoning_distribution', {})
        for reasoning_type, count in reasoning_patterns.items():
            report += f"- **{reasoning_type.title()}:** {count} arguments\n"
        
        report += """
## Logical Fallacy Analysis

### Fallacy Distribution
"""
        
        fallacy_types = results.get('fallacy_analysis', {}).get('fallacy_types', {})
        if fallacy_types:
            for fallacy_type, count in fallacy_types.items():
                report += f"- **{fallacy_type.replace('_', ' ').title()}:** {count} instances\n"
        else:
            report += "- No significant logical fallacies detected\n"
        
        report += """
### Common Fallacies
"""
        
        fallacies = results.get('fallacy_analysis', {}).get('fallacies', [])
        if fallacies:
            for fallacy in fallacies[:5]:  # Top 5 fallacies
                report += f"""
**{fallacy.get('fallacy_type', 'Unknown').replace('_', ' ').title()}**
- *Confidence:* {fallacy.get('confidence', 0):.1%}
- *Explanation:* {fallacy.get('explanation', 'No explanation provided')}
"""
        
        report += """
## Debate Structure

### Argument Balance
"""
        
        debate_balance = results.get('debate_structure', {}).get('debate_balance', {})
        for position, count in debate_balance.items():
            report += f"- **{position.title()}:** {count} arguments\n"
        
        report += """
### Key Themes
"""
        
        key_themes = results.get('debate_structure', {}).get('key_themes', [])
        if key_themes:
            for theme in key_themes:
                report += f"- {theme}\n"
        else:
            report += "- General debate themes identified\n"
        
        report += f"""
## Recommendations

Based on the analysis, here are recommendations for improving argument quality:

1. **Address Logical Fallacies:** {len(fallacies)} fallacies detected - review and revise problematic arguments
2. **Strengthen Evidence:** Focus on providing stronger evidence for claims
3. **Improve Reasoning:** Consider using more deductive reasoning for stronger arguments
4. **Balance Perspectives:** Ensure both pro and con positions are well-represented

## Technical Details

- **Task ID:** {self.task_id}
- **Processing Time:** {datetime.now().isoformat()}
- **Report Version:** 1.0

---
*Report generated by SRO Debate Logic Analysis System*
"""
        
        return report
    
    async def _store_debate_results(self, user_id: int, project_id: int, 
                                  arguments: List[Dict], claims: List[Dict], results: Dict[str, Any]):
        """Store debate logic analysis results in database tables"""
        try:
            # Get processed debate documents for this project
            documents = await self._scan_debate_documents(project_id, user_id)
            
            for doc in documents:
                source_id = doc['id']
                
                # Extract arguments and claims for this document
                doc_arguments, doc_claims = await self._extract_arguments_and_claims(doc)
                
                # Store arguments
                if doc_arguments:
                    await persistence_service.store_debate_arguments(
                        self.task_id, user_id, project_id, source_id, doc_arguments
                    )
                
                # Store claims
                if doc_claims:
                    await persistence_service.store_debate_claims(
                        self.task_id, user_id, project_id, source_id, doc_claims
                    )
            
            # Store reasoning patterns from analysis results
            reasoning_patterns = results.get('reasoning_patterns', {})
            if reasoning_patterns:
                pattern_data = [{
                    'reasoning_type': reasoning_type,
                    'pattern_frequency': count,
                    'average_strength': 0.7,  # Default value
                    'common_topics': [],
                    'improvement_suggestions': f"Improve {reasoning_type} reasoning",
                    'pattern_metadata': {}
                } for reasoning_type, count in reasoning_patterns.items()]
                
                await persistence_service.store_debate_reasoning_patterns(
                    self.task_id, user_id, project_id, pattern_data
                )
            
            logger.info(f"Stored debate logic results for {len(documents)} documents in database")
            
        except Exception as e:
            logger.error(f"Failed to store debate results: {e}")
            # Don't raise - this is non-critical for the main task
