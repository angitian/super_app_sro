# backend/core/ai/interfaces.py

import json
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

class BaseChatRequest(BaseModel):
    """Base request model for all chat types"""
    message: str
    project_id: int
    user_id: int = 1
    thread_id: Optional[int] = None
    chat_type: str = "general"
    # Optional fields for specific chat types
    source_ids: List[int] = []
    depth: str = "balanced"
    language: str = "th"

class PluginChatService(ABC):
    """
    Abstract base class for plugin-specific chat services.
    Each plugin (research, medical, legal, etc.) should implement this interface.
    """
    
    @abstractmethod
    async def build_context(self, request: BaseChatRequest) -> Dict[str, Any]:
        """
        Build context string from plugin-specific data sources.
        
        Args:
            request: Chat request with plugin-specific parameters
            
        Returns:
            Dictionary with context data (may include 'context', 'context_chunks', etc.)
        """
        pass
    
    @abstractmethod
    async def format_response(self, ai_response: str, context_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format AI response according to plugin requirements.
        
        Args:
            ai_response: Raw response from AI
            context_data: Additional context data for formatting
            
        Returns:
            Formatted response ready for frontend
        """
        pass
    
    @abstractmethod
    def get_system_prompt(self, **kwargs) -> str:
        """
        Get system prompt for this plugin type.
        
        Args:
            **kwargs: Plugin-specific parameters (e.g., depth, mode)
            
        Returns:
            System prompt string
        """
        pass
    
    @property
    @abstractmethod
    def chat_type(self) -> str:
        """Return the chat type this service handles"""
        pass
    
    async def validate_request(self, request: BaseChatRequest) -> bool:
        """
        Validate if request can be handled by this plugin.
        Override for custom validation logic.
        
        Args:
            request: Chat request to validate
            
        Returns:
            True if request is valid for this plugin
        """
        return True
    
    async def get_additional_metadata(self, request: BaseChatRequest) -> Dict[str, Any]:
        """
        Get additional metadata for the response.
        Override for plugin-specific metadata.
        
        Args:
            request: Chat request
            
        Returns:
            Additional metadata dictionary
        """
        return {}

class CoreChatManager:
    """
    Core chat manager handling universal chat operations.
    Manages chat history, AI connections, and basic message routing.
    """
    
    def __init__(self, chat_repo, ai_gateway):
        self.chat_repo = chat_repo
        self.ai_gateway = ai_gateway
        self.MAX_HISTORY_MESSAGES = 10
    
    async def generate_response(
        self,
        context: str,
        system_prompt: str,
        history: List[Dict[str, str]],
        current_message: str = "",
        user_id: int = 1,
        thread_id: Optional[int] = None,
        max_tokens: int = 8192
    ) -> Dict[str, Any]:
        """
        Generate AI response with given context, system prompt, history, and current message.
        """
        try:
            # Build user content (context + history + current message)
            user_content = self._build_full_prompt(context, "", history, current_message)
            
            # [DEBUG] Print full payload for AI Payload Inspection
            print("\n" + "="*50)
            print("🚀 [AI PAYLOAD] SYSTEM INSTRUCTION:")
            print("-" * 50)
            print(system_prompt)
            print("-" * 50)
            print("🚀 [AI PAYLOAD] USER CONTENT (CONTEXT + HISTORY + CURRENT):")
            print("-" * 50)
            print(user_content)
            print("="*50 + "\n")
            
            logger.info(f"🚀 [AI PAYLOAD] System prompt length: {len(system_prompt)}")
            logger.info(f"🚀 [AI PAYLOAD] User content length: {len(user_content)}")
            
            # Call AI service with proper system instruction separation
            response = await self.ai_gateway.call_gemini_async_full(
                system_prompt=system_prompt,
                user_content=user_content,
                is_json=False,  # Let plugins handle JSON formatting
                max_output_tokens=max_tokens
            )
            
            if not response or not response.text:
                raise Exception("Empty response from AI")
            
            return {
                "text": response.text,
                "usage": {
                    "prompt_tokens": getattr(response, 'prompt_tokens', 0),
                    "completion_tokens": getattr(response, 'completion_tokens', 0),
                    "total_tokens": getattr(response, 'total_tokens', 0)
                }
            }
            
        except Exception as e:
            return {
                "text": f"I apologize, but I encountered an error: {str(e)}",
                "usage": {}
            }
    
    async def save_message(self, thread_id: int, role: str, content: str, references: str = None):
        """Save chat message to repository"""
        return self.chat_repo.add_chat_message(
            thread_id=thread_id,
            role=role,
            content=content,
            references_json=references or ""
        )
    
    async def get_history(self, thread_id: int, limit: int = None) -> List[Dict[str, Any]]:
        """Get chat history for a thread including references"""
        limit = limit or self.MAX_HISTORY_MESSAGES
        raw_history = self.chat_repo.get_chat_messages(thread_id)
        
        # Convert to expected format and limit
        history = [
            {
                'role': role, 
                'content': content,
                'references': references
            } 
            for role, content, references in raw_history
        ][-limit:]
        
        return history

    async def get_chat_context(self, thread_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Explicitly named helper to retrieve recent chat turns for prompt assembly.
        As requested by user for multi-session support.
        """
        return await self.get_history(thread_id, limit=limit)
    
    async def create_thread(self, project_id: int, title: str, selected_source_ids: List[int] = None) -> int:
        """Create new chat thread"""
        sources_json = json.dumps(selected_source_ids) if selected_source_ids else None
        return self.chat_repo.create_chat_thread(
            project_id=project_id, 
            title=title,
            selected_source_ids=sources_json
        )

    async def update_thread_sources(self, thread_id: int, selected_source_ids: List[int]):
        """Update selected sources for a thread"""
        sources_json = json.dumps(selected_source_ids)
        return self.chat_repo.update_selected_sources(thread_id, sources_json)

    async def get_thread(self, thread_id: int) -> Optional[Dict[str, Any]]:
        """Get thread details"""
        raw_thread = self.chat_repo.get_chat_thread(thread_id)
        if not raw_thread:
            return None
        
        return {
            "id": raw_thread[0],
            "project_id": raw_thread[1],
            "title": raw_thread[2],
            "selected_source_ids": json.loads(raw_thread[3]) if raw_thread[3] else [],
            "created_at": raw_thread[4]
        }
    
    def _build_full_prompt(self, context: str, system_prompt: str, history: List[Dict[str, str]], current_message: str = "") -> str:
        """Build complete prompt from context, system prompt, history, and current message"""
        prompt_parts = []
        
        # 1. System Prompt (if provided as part of user content, though usually sent as instruction)
        if system_prompt:
            prompt_parts.append(system_prompt)
            
        # 2. Evidence Context
        if context:
            prompt_parts.append(context)
        
        # 3. Chat History
        if history:
            prompt_parts.append("--- CHAT HISTORY ---")
            for msg in history:
                prompt_parts.append(f"{msg['role']}: {msg['content']}")
        
        # 4. Current User Message
        if current_message:
            prompt_parts.append(f"user: {current_message}")
        
        prompt_parts.append("assistant: (Provide your response based on the above information)")
        
        return "\n\n".join(prompt_parts)
