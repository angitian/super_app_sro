# backend/core/ai/chat_manager.py
import os
import json
import re
from typing import List, Dict, Any
from loguru import logger

from backend.adapters.ai.provider import AIGateway
from backend.core.database.repository.chat_repo import ChatRepository
from backend.core.ai.interfaces import CoreChatManager as BaseCoreChatManager

class ChatManager(BaseCoreChatManager):
    """
    Legacy ChatManager for backward compatibility.
    Extends CoreChatManager with research-specific functionality.
    """
    
    def __init__(self, chat_repo: ChatRepository, api_key: str = None):
        """
        Initialize ChatManager with repository and AI gateway.
        """
        api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        ai_gateway = AIGateway(api_key=api_key, model_name="gemini-2.0-flash")
        
        super().__init__(chat_repo=chat_repo, ai_gateway=ai_gateway)
        
        # Legacy properties for backward compatibility
        self.api_key = api_key
        self.ai_gateway = ai_gateway
        self.MAX_HISTORY_MESSAGES = 10

    # Legacy method for backward compatibility
    async def generate_response_with_rag(
        self, 
        thread_id: int, 
        user_query: str, 
        context_chunks: List[Dict[str, Any]], 
        system_prompt: str,
        experimental_context: str = ""
    ) -> Dict[str, Any]:
        """
        Legacy method for backward compatibility.
        Use the new CoreChatManager.generate_response method instead.
        """
        logger.warning("Using deprecated generate_response_with_rag method. Consider migrating to new architecture.")
        
        try:
            # Build context from chunks (legacy format)
            context = experimental_context + "\n\n--- EVIDENCE ---\n"
            for i, chunk in enumerate(context_chunks, 1):
                context += f"[{i}] {chunk.get('title', 'Untitled')}:\n{chunk.get('chunk_text', '')}\n\n"
            
            # Get history
            history = await self.get_history(thread_id)
            
            # Add user query to history for context
            history.append({'role': 'user', 'content': user_query})
            
            # Generate response using core method
            response = await self.generate_response(
                context=context,
                system_prompt=system_prompt,
                history=history,
                thread_id=thread_id
            )
            
            # Extract actual response from AI (handle JSON in code blocks)
            answer_text = response["text"]
            parsed_answer = self._parse_ai_response(answer_text)
            
            # Extract citations from response (legacy logic)
            citations = self._extract_citations(parsed_answer, context_chunks)
            
            # Save user message
            await self.save_message(thread_id, 'user', user_query)
            
            # Save assistant message
            await self.save_message(
                thread_id, 
                'assistant', 
                response["text"],
                json.dumps([{
                    'ref_id': c['ref_id'],
                    'source_id': c['source_id'], 
                    'chunk_id': c['chunk_id']
                } for c in citations])
            )
            
            return {
                "answer": parsed_answer,
                "citations": citations,
                "usage": response["usage"]
            }
            
        except Exception as e:
            logger.error(f"Error in legacy generate_response_with_rag: {e}")
            return {
                "answer": f"I apologize, but I encountered an error: {str(e)}",
                "citations": [],
                "usage": {}
            }

    def _build_rag_prompt(self, system_prompt: str, context_chunks: List[Dict[str, Any]], history: List[Dict], user_query: str) -> str:
        """
        สร้าง Prompt ที่สมบูรณ์แบบสำหรับ RAG (Retrieval-Augmented Generation)
        """
        # 1. ส่วนของหลักฐาน (Evidence)
        evidence_section = "--- EVIDENCE ---\n"
        for i, chunk in enumerate(context_chunks, 1):
            evidence_section += f"[{i}] {chunk['chunk_text']}\n\n"
        
        # 2. ส่วนของประวัติการแชท (Chat History)
        history_section = "--- CHAT HISTORY ---\n"
        for msg in history:
            history_section += f"{msg['role']}: {msg['content']}\n"
            
        # 3. ประกอบร่าง Prompt ทั้งหมด
        full_prompt = (
            f"{system_prompt}\n\n"
            f"{evidence_section}"
            "Based *only* on the provided evidence and chat history, answer the user's question. "
            "Cite the evidence number `[number]` in your response.\n\n"
            f"{history_section}"
            f"user: {user_query}\n"
            "assistant:"
        )
        return full_prompt

    def _extract_citations(self, answer_text: str, context_chunks: List[Dict[str, Any]], citations_data: List[Dict] = None) -> List[Dict[str, Any]]:
        """
        Extract citation information from answer text and context chunks
        
        Args:
            answer_text: The AI's answer with citation numbers [1], [2], etc.
            context_chunks: The original context chunks
            citations_data: Citations from AI response (if available)
            
        Returns:
            List of citation info with ref_id, source_id, chunk_id, preview_text
        """
        citation_info = []
        
        # Find all citation numbers in the answer text
        citation_pattern = r'\[(\d+)\]'
        citation_numbers = re.findall(citation_pattern, answer_text)
        
        for ref_num in citation_numbers:
            try:
                ref_id = int(ref_num)
                # Convert to 0-based index
                chunk_index = ref_id - 1
                
                if 0 <= chunk_index < len(context_chunks):
                    chunk = context_chunks[chunk_index]
                    
                    # Get preview text (first 100 characters)
                    preview_text = chunk.get('chunk_text', '')[:100]
                    if len(preview_text) == 100:
                        preview_text += "..."
                    
                    citation_info.append({
                        'ref_id': ref_id,
                        'source_id': chunk.get('source_id'),
                        'chunk_id': chunk.get('id'),
                        'preview_text': preview_text,
                        'page_number': chunk.get('page_number'),
                        'chunk_index': chunk.get('chunk_index'),
                        'chunk_text': chunk.get('chunk_text', '')
                    })
                    
                    # Debug: Log citation data
                    logger.info(f"🔗 [CITATION] Citation {ref_id}: source_id={chunk.get('source_id')}, chunk_text_length={len(chunk.get('chunk_text', ''))}, page_number={chunk.get('page_number')}")
                    print(f"🔥 [DEBUG] Citation {ref_id}: source_id={chunk.get('source_id')}, has_chunk_text={bool(chunk.get('chunk_text'))}, page_number={chunk.get('page_number')}")
            except (ValueError, IndexError) as e:
                logger.warning(f"Invalid citation reference [{ref_num}]: {e}")
                continue
        
        # If AI provided citation data, try to merge it
        if citations_data:
            for ai_citation in citations_data:
                ref_id = ai_citation.get('ref_id')
                if ref_id and not any(c['ref_id'] == ref_id for c in citation_info):
                    citation_info.append({
                        'ref_id': ref_id,
                        'source_id': ai_citation.get('source_id'),
                        'chunk_id': ai_citation.get('chunk_id'),
                        'preview_text': ai_citation.get('preview_text', '')[:100]
                    })
        
        return citation_info

    def _parse_ai_response(self, response_text: str) -> str:
        """
        Parse AI response that might be wrapped in JSON code blocks
        
        Args:
            response_text: Raw response from AI
            
        Returns:
            Parsed answer text
        """
        try:
            # Check if response is wrapped in JSON code block
            if "```json" in response_text and "```" in response_text:
                # Extract JSON from code block
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                
                if json_start > 6 and json_end > json_start:
                    json_str = response_text[json_start:json_end].strip()
                    parsed = json.loads(json_str)
                    
                    # Return the answer field if it exists
                    if isinstance(parsed, dict) and 'answer' in parsed:
                        return parsed['answer']
                    elif isinstance(parsed, str):
                        return parsed
                    else:
                        return str(parsed)
            
            # Check if response is plain JSON
            try:
                parsed = json.loads(response_text.strip())
                if isinstance(parsed, dict) and 'answer' in parsed:
                    return parsed['answer']
                elif isinstance(parsed, str):
                    return parsed
                else:
                    return str(parsed)
            except json.JSONDecodeError:
                pass
            
            # Return as-is if no JSON parsing needed
            return response_text
            
        except Exception as e:
            logger.warning(f"Error parsing AI response: {e}")
            return response_text
