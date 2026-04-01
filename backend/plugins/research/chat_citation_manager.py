# backend/plugins/research/chat_citation_manager.py

import re
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class ChatCitationManager:
    """
    Manages citation extraction, formatting, and bibliography generation
    for research chat responses.
    """
    
    def __init__(self):
        self.citation_pattern = r'\[(\d+)\]'
    
    def consolidate_and_reindex_citations(
        self, 
        answer_text: str, 
        context_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Consolidate citations so that multiple chunks from the same paper
        share the same reference number [1], [2], etc.
        Re-indexes them sequentially based on appearance in the text.
        """
        logger.info(" [CITATION MANAGER] Consolidating and re-indexing citations...")
        print(f"🔥 [DEBUG] Citation Manager: answer_text length={len(answer_text)}")
        print(f"🔥 [DEBUG] Citation Manager: context_chunks count={len(context_chunks)}")
        
        # Debug: Show citation matches in answer text
        original_matches = list(re.finditer(self.citation_pattern, answer_text))
        print(f"🔥 [DEBUG] Citation Manager: found {len(original_matches)} citation matches in answer_text")
        
        # 1. Map chunk_id to source_id (paper)
        chunk_to_source = {}
        for i, chunk in enumerate(context_chunks, 1):
            chunk_to_source[i] = chunk.get('source_id')
            print(f"🔥 [DEBUG] Citation Manager: chunk {i} -> source_id {chunk.get('source_id')}")
            
        # 2. Find all citation numbers in the text
        original_matches = list(re.finditer(self.citation_pattern, answer_text))
        
        # 3. Determine the order of papers as they appear
        paper_order = []
        seen_papers = set()
        
        for match in original_matches:
            chunk_num = int(match.group(1))
            source_id = chunk_to_source.get(chunk_num)
            
            if source_id and source_id not in seen_papers:
                seen_papers.add(source_id)
                paper_order.append(source_id)
        
        # 4. Create mapping from source_id to new sequential paper_num
        source_to_paper_num = {source_id: i+1 for i, source_id in enumerate(paper_order)}
        
        # 5. Create mapping from original chunk_num to new paper_num
        chunk_to_paper_num = {}
        for chunk_num, source_id in chunk_to_source.items():
            if source_id in source_to_paper_num:
                chunk_to_paper_num[chunk_num] = source_to_paper_num[source_id]
        
        # 6. Replace citations in text
        # Sort matches in reverse to avoid index shifting
        sorted_matches = sorted(original_matches, key=lambda x: x.start(), reverse=True)
        new_answer_text = answer_text
        
        for match in sorted_matches:
            chunk_num = int(match.group(1))
            new_num = chunk_to_paper_num.get(chunk_num)
            
            if new_num:
                new_answer_text = (
                    new_answer_text[:match.start()] + 
                    f"[{new_num}]" + 
                    new_answer_text[match.end():]
                )
            else:
                # If no mapping, it's likely an invalid citation, remove it
                new_answer_text = (
                    new_answer_text[:match.start()] + 
                    "" + 
                    new_answer_text[match.end():]
                )
        
        # 7. Clean up whitespace from removals
        new_answer_text = re.sub(r'\s+', ' ', new_answer_text).strip()
        # Handle cases like "text [1] [2]" becoming "text [1][2]" or similar cleanup if needed
        # Actually the user wants standard formatting.
        
        # 8. Filter and enrich the final set of citations (one per paper)
        final_enriched_citations = []
        for i, source_id in enumerate(paper_order, 1):
            # Find the first chunk from this paper to use as a representative
            representative_chunk = next(
                (c for c in context_chunks if c.get('source_id') == source_id), 
                None
            )
            
            if representative_chunk:
                final_enriched_citations.append({
                    'ref_id': i,
                    'source_id': source_id,
                    'chunk_id': representative_chunk.get('id'),
                    'preview_text': representative_chunk.get('chunk_text', '')[:150],
                    'page_number': representative_chunk.get('page_number'),
                    'chunk_text': representative_chunk.get('chunk_text', ''),  # 🔥 ADD THIS
                    'title': representative_chunk.get('title', 'Untitled'),
                    'authors': representative_chunk.get('authors', 'Unknown Authors'),
                    'year': representative_chunk.get('year', 'Unknown Year'),
                    'type': 'consolidated_source'
                })
                
                # Debug: Log citation data
                print(f"🔥 [DEBUG] Final Citation {i}: source_id={source_id}, chunk_text_length={len(representative_chunk.get('chunk_text', ''))}, page_number={representative_chunk.get('page_number')}")
        
        return {
            'answer': new_answer_text,
            'enriched_citations': final_enriched_citations
        }

    def extract_citations_from_text(self, text: str) -> List[int]:
        """
        Extract citation numbers from AI response text with logging
        """
        logger.info(" [CITATION MANAGER] Extracting citations from text...")
        logger.info(f" [CITATION MANAGER] Text length: {len(text)}")
        
        citations = []
        seen = set()
        
        for match in re.finditer(self.citation_pattern, text):
            try:
                citation_num = int(match.group(1))
                if citation_num not in seen:
                    citations.append(citation_num)
                    seen.add(citation_num)
            except ValueError:
                logger.warning(f" [CITATION MANAGER] Invalid citation number: {match.group(1)}")
        
        logger.info(f" [CITATION MANAGER] Found citations: {citations}")
        return citations
    
    def filter_hallucinated_citations(
        self, 
        response: str, 
        context_chunks: List[Dict[str, Any]]
    ) -> str:
        """
        Strict filtering to remove hallucinated citations from AI response.
        Removes any citation numbers that don't have corresponding context chunks.
        
        Args:
            response: AI response text with citations
            context_chunks: Available context chunks
            
        Returns:
            Response with only valid citations
        """
        logger.info(" [CITATION MANAGER] Filtering hallucinated citations...")
        
        available_chunks = len(context_chunks)
        filtered_response = response
        
        # Find all citation numbers in the response
        citation_matches = list(re.finditer(self.citation_pattern, response))
        
        # Collect invalid citation numbers
        invalid_citations = []
        for match in citation_matches:
            citation_num = int(match.group(1))
            if citation_num < 1 or citation_num > available_chunks:
                invalid_citations.append(citation_num)
                logger.warning(f" [CITATION MANAGER] Found invalid citation: [{citation_num}] (available: 1-{available_chunks})")
        
        # Remove invalid citations from response
        for invalid_citation in invalid_citations:
            # Remove the citation number and brackets
            filtered_response = re.sub(f'\\[{invalid_citation}\\]', '', filtered_response)
            logger.info(f" [CITATION MANAGER] Removed invalid citation [{invalid_citation}] from response")
        
        # Clean up extra spaces
        filtered_response = re.sub(r'\s+', ' ', filtered_response).strip()
        
        logger.info(f" [CITATION MANAGER] Filtered {len(invalid_citations)} invalid citations")
        return filtered_response

    def validate_and_filter_citations(
        self, 
        response: str, 
        context_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Comprehensive citation validation and filtering.
        
        Args:
            response: AI response text
            context_chunks: Available context chunks
            
        Returns:
            Dictionary with filtered response and validation report
        """
        logger.info(" [CITATION MANAGER] Starting comprehensive citation validation...")
        
        # Extract citations from original response
        original_citations = self.extract_citations_from_text(response)
        
        # Filter hallucinated citations
        filtered_response = self.filter_hallucinated_citations(response, context_chunks)
        
        # Extract citations from filtered response
        filtered_citations = self.extract_citations_from_text(filtered_response)
        
        # Validate consistency
        validation_report = self.validate_citation_consistency(filtered_response, context_chunks)
        
        # Enrich valid citations with context
        enriched_citations = self.enrich_citations_with_context(filtered_citations, context_chunks)
        
        result = {
            'filtered_response': filtered_response,
            'enriched_citations': enriched_citations,
            'original_citations': original_citations,
            'filtered_citations': filtered_citations,
            'removed_citations': len(original_citations) - len(filtered_citations),
            'validation_report': validation_report
        }
        
        logger.info(f" [CITATION MANAGER] Validation complete: {len(filtered_citations)} valid citations remain")
        return result

    def enrich_citations_with_context(
        self, 
        citations: List[int], 
        context_chunks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Enrich citation numbers with actual source and chunk information.
        Enhanced to include page numbers.
        
        Args:
            citations: List of citation numbers [1, 2, 3]
            context_chunks: List of context chunks with metadata
            
        Returns:
            List of enriched citation information
        """
        enriched_citations = []
        
        for citation_num in citations:
            # Convert to 0-based index
            chunk_index = citation_num - 1
            
            if 0 <= chunk_index < len(context_chunks):
                chunk = context_chunks[chunk_index]
                
                # Get preview text (first 150 characters)
                preview_text = chunk.get('chunk_text', '')[:150]
                if len(preview_text) == 150:
                    preview_text += "..."
                
                citation_info = {
                    'ref_id': citation_num,
                    'source_id': chunk.get('source_id'),
                    'chunk_id': chunk.get('id'),
                    'preview_text': preview_text,
                    'page_number': chunk.get('page_number'),  # ✅ เพิ่ม: ข้อมูลหน้า
                    'chunk_index': chunk.get('chunk_index'),  # ✅ เพิ่ม: ลำดับชิ้นส่วน
                    'title': chunk.get('title', 'Untitled'),
                    'authors': chunk.get('authors', 'Unknown Authors'),
                    'year': chunk.get('year', 'Unknown Year'),
                    'type': chunk.get('type', 'content_chunk')
                }
                
                enriched_citations.append(citation_info)
            else:
                # Create placeholder for invalid citation (should not happen after filtering)
                enriched_citations.append({
                    'ref_id': citation_num,
                    'source_id': None,
                    'chunk_id': None,
                    'preview_text': f"Citation {citation_num} reference not found",
                    'page_number': None,
                    'chunk_index': None,
                    'title': 'Unknown',
                    'authors': 'Unknown',
                    'year': 'Unknown',
                    'type': 'unknown'
                })
        
        return enriched_citations
    
    def generate_bibliography(
        self, 
        citations: List[Dict[str, Any]], 
        paper_metadata: Dict[int, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Generate bibliography entries from citations.
        
        Args:
            citations: List of enriched citation information
            paper_metadata: Mapping of source_id to paper metadata
            
        Returns:
            List of bibliography entries grouped by source
        """
        # Group citations by source_id
        source_groups = {}
        for citation in citations:
            source_id = citation['source_id']
            if source_id not in source_groups:
                source_groups[source_id] = []
            source_groups[source_id].append(citation)
        
        bibliography = []
        ref_number = 1
        
        for source_id, source_citations in source_groups.items():
            if source_id is None:
                continue  # Skip invalid citations
                
            # Get paper metadata
            paper_info = paper_metadata.get(source_id, {})
            
            # Collect citation numbers for this source
            citation_numbers = sorted([c['ref_id'] for c in source_citations])
            
            bibliography_entry = {
                'ref_numbers': citation_numbers,
                'source_id': source_id,
                'title': paper_info.get('title', source_citations[0].get('title', 'Untitled')),
                'authors': paper_info.get('authors', source_citations[0].get('authors', 'Unknown Authors')),
                'year': paper_info.get('year', source_citations[0].get('year', 'Unknown Year')),
                'journal': paper_info.get('journal_name', ''),
                'doi': paper_info.get('doi', ''),
                'citation_count': len(citation_numbers)
            }
            
            bibliography.append(bibliography_entry)
            ref_number += 1
        
        # Sort by first citation number
        bibliography.sort(key=lambda x: min(x['ref_numbers']))
        
        return bibliography
    
    def format_citations_in_response(
        self, 
        response: str, 
        citations: List[Dict[str, Any]]
    ) -> str:
        """
        Add citation links/hover information to response text.
        
        Args:
            response: Original AI response text
            citations: List of enriched citation information
            
        Returns:
            Response with formatted citations
        """
        formatted_response = response
        
        # Create mapping of citation numbers to preview text
        citation_map = {c['ref_id']: c['preview_text'] for c in citations}
        
        # Replace citation numbers with formatted versions
        def replace_citation(match):
            citation_num = int(match.group(1))
            preview = citation_map.get(citation_num, '')
            
            if preview:
                # Add hover tooltip data
                return f"[{citation_num}](#citation-{citation_num} \"{preview}\")"
            else:
                return f"[{citation_num}]"
        
        formatted_response = re.sub(self.citation_pattern, replace_citation, formatted_response)
        
        return formatted_response
    
    def validate_citation_consistency(
        self, 
        response: str, 
        context_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Validate that citations in response are consistent with provided context.
        
        Args:
            response: AI response text
            context_chunks: Available context chunks
            
        Returns:
            Validation report
        """
        extracted_citations = self.extract_citations_from_text(response)
        available_chunks = len(context_chunks)
        
        issues = []
        warnings = []
        
        # Check for out-of-range citations
        for citation_num in extracted_citations:
            if citation_num < 1 or citation_num > available_chunks:
                issues.append(f"Citation [{citation_num}] references non-existent chunk (1-{available_chunks} available)")
        
        # Check for missing citations (claims without evidence)
        # This is a simplified check - in practice, you'd want more sophisticated NLP
        sentences = re.split(r'[.!?]+', response)
        uncited_claims = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 20 and not re.search(self.citation_pattern, sentence):
                # This is a heuristic - look for factual statements
                if any(word in sentence.lower() for word in ['found', 'showed', 'demonstrated', 'indicated', 'reported']):
                    uncited_claims += 1
        
        if uncited_claims > 0:
            warnings.append(f"Found {uncited_claims} potentially uncited factual claims")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'total_citations': len(extracted_citations),
            'available_chunks': available_chunks,
            'citation_coverage': len(extracted_citations) / max(available_chunks, 1)
        }
    
    def get_citation_statistics(self, citations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate statistics about citations in a response.
        
        Args:
            citations: List of enriched citation information
            
        Returns:
            Citation statistics
        """
        if not citations:
            return {
                'total_citations': 0,
                'unique_sources': 0,
                'most_cited_source': None,
                'average_citations_per_source': 0
            }
        
        # Count citations per source
        source_counts = {}
        for citation in citations:
            source_id = citation['source_id']
            if source_id:
                source_counts[source_id] = source_counts.get(source_id, 0) + 1
        
        most_cited_source = max(source_counts.items(), key=lambda x: x[1]) if source_counts else None
        
        return {
            'total_citations': len(citations),
            'unique_sources': len(source_counts),
            'most_cited_source': {
                'source_id': most_cited_source[0] if most_cited_source else None,
                'citation_count': most_cited_source[1] if most_cited_source else 0
            },
            'average_citations_per_source': len(citations) / max(len(source_counts), 1)
        }
