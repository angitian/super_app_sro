# backend/core/ai/chat_dispatcher.py

import json
from typing import Dict, List, Optional, Any
from loguru import logger

from backend.core.ai.interfaces import BaseChatRequest, CoreChatManager, PluginChatService
from backend.core.database.repository.chat_repo import ChatRepository
from backend.adapters.ai.provider import AIGateway

class ChatDispatcher:
    """
    Dispatcher for routing chat requests to appropriate plugin handlers.
    Manages plugin registration and request routing.
    """
    
    def __init__(self, core_chat_manager: CoreChatManager):
        self.core_chat_manager = core_chat_manager
        self.handlers: Dict[str, PluginChatService] = {}
        self.default_handler = None
    
    def register_handler(self, handler: PluginChatService):
        """Register a plugin chat service for a specific chat type"""
        self.handlers[handler.chat_type] = handler
    
    def set_default_handler(self, handler: PluginChatService):
        """Set default handler for unknown chat types"""
        self.default_handler = handler
    
    async def route_request(self, request: BaseChatRequest) -> Dict[str, Any]:
        """
        Route chat request to appropriate plugin handler.
        
        Args:
            request: Chat request with chat_type
            
        Returns:
            Formatted response from plugin handler
        """
        # Get appropriate handler
        handler = self.handlers.get(request.chat_type, self.default_handler)
        
        if not handler:
            raise ValueError(f"No handler found for chat type: {request.chat_type}")
        
        # Validate request
        if not await handler.validate_request(request):
            raise ValueError(f"Invalid request for {handler.chat_type} chat type")
        
        # Create thread if needed
        if not request.thread_id:
            # If source_ids are not in request, they might be in the project (handled by plugin)
            # but for thread creation, we use what's in the request if available
            request.thread_id = await self.core_chat_manager.create_thread(
                project_id=request.project_id,
                title=f"Chat: {request.message[:50]}...",
                selected_source_ids=request.source_ids
            )
        else:
            # If thread exists, update its sources if request has new ones
            if request.source_ids:
                await self.core_chat_manager.update_thread_sources(
                    request.thread_id, 
                    request.source_ids
                )
            else:
                # Load sources from thread if not in request
                thread = await self.core_chat_manager.get_thread(request.thread_id)
                if thread and thread.get("selected_source_ids"):
                    request.source_ids = thread["selected_source_ids"]
        
        # Get chat history
        history = await self.core_chat_manager.get_history(request.thread_id)
        
        # Save user message
        await self.core_chat_manager.save_message(
            thread_id=request.thread_id,
            role='user',
            content=request.message
        )
        
        try:
            # Build context using plugin
            context_data = await handler.build_context(request)
            
            # Handle both string and dict context formats
            if isinstance(context_data, dict):
                context = context_data.get('context', '')
                context_chunks = context_data.get('context_chunks', [])
            else:
                context = context_data
                context_chunks = []
                # Wrap it for consistent access in format_response
                context_data = {'context': context, 'context_chunks': []}
            
            # Get system prompt from plugin
            system_prompt = handler.get_system_prompt(**request.dict())
            
            # Generate response using core chat manager
            ai_response = await self.core_chat_manager.generate_response(
                context=context,
                system_prompt=system_prompt,
                history=history,
                current_message=request.message,
                user_id=request.user_id,
                thread_id=request.thread_id
            )
            
            # Format response using plugin
            # Merge context_data with other required fields for comprehensive formatting
            format_input_data = context_data.copy() if isinstance(context_data, dict) else {'context': context_data}
            format_input_data.update({
                "thread_id": request.thread_id,
                "usage": ai_response["usage"],
                "chat_type": handler.chat_type,
                "context_chunks": context_chunks  # Ensure this is present
            })
            
            formatted_response = await handler.format_response(
                ai_response=ai_response["text"],
                context_data=format_input_data
            )
            
            # Add additional metadata
            metadata = await handler.get_additional_metadata(request)
            formatted_response.update(metadata)
            
            # Save assistant message
            await self.core_chat_manager.save_message(
                thread_id=request.thread_id,
                role='assistant',
                content=formatted_response.get("answer", ai_response["text"]),
                references=json.dumps(formatted_response.get("citations", []))
            )
            
            return formatted_response
            
        except Exception as e:
            # Save error message
            error_response = {
                "answer": f"I apologize, but I encountered an error: {str(e)}",
                "citations": [],
                "thread_id": request.thread_id,
                "chat_type": handler.chat_type
            }
            
            await self.core_chat_manager.save_message(
                thread_id=request.thread_id,
                role='assistant',
                content=error_response["answer"]
            )
            
            return error_response
    
    def get_registered_handlers(self) -> List[str]:
        """Get list of registered chat types"""
        return list(self.handlers.keys())

class ChatServiceManager:
    """
    Singleton manager for chat services.
    Handles initialization and registration of all chat services.
    """
    
    _instance = None
    _dispatcher: Optional[ChatDispatcher] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self._core_chat_manager: Optional[CoreChatManager] = None
            self._dispatcher: Optional[ChatDispatcher] = None
            self._registered_services: Dict[str, any] = {}
    
    async def initialize(self, api_key: str = None):
        """
        Initialize the chat system with core services and register plugins.
        Uses the centralized db_manager instead of custom db_path.
        """
        try:
            # Import db_manager
            from backend.core.database.connection import db_manager
            
            # Initialize core chat manager
            chat_repo = ChatRepository(db_manager)
            ai_gateway = AIGateway(api_key=api_key)
            self._core_chat_manager = CoreChatManager(
                chat_repo=chat_repo,
                ai_gateway=ai_gateway
            )
            
            # Initialize dispatcher
            self._dispatcher = ChatDispatcher(core_chat_manager=self._core_chat_manager)
            
            # Register plugin services
            await self._register_plugin_services()
            
            logger.info("Chat service manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize chat service manager: {e}")
            raise
    
    async def _register_plugin_services(self):
        """
        Register all available plugin chat services.
        """
        try:
            # Register Research Chat Service
            from backend.plugins.research.chat_service import ResearchChatService
            from backend.core.database.repository.knowledge import KnowledgeRepository
            from backend.core.database.connection import db_manager
            
            # Use the db_manager directly instead of trying to access through chat_repo
            knowledge_repo = KnowledgeRepository(db_manager, user_id=1)
            research_service = ResearchChatService(
                knowledge_repo=knowledge_repo,
                db_manager=db_manager
            )
            
            self._dispatcher.register_handler(research_service)
            self._registered_services['research'] = research_service
            
            logger.info("Registered research chat service")
            
            # TODO: Add other plugin services here (medical, legal, etc.)
            
        except Exception as e:
            logger.error(f"Failed to register plugin services: {e}")
            # Continue without plugins - core chat will still work
    
    async def route_request(self, request: BaseChatRequest) -> Dict[str, Any]:
        """
        Route chat request to appropriate handler.
        """
        if not self._dispatcher:
            raise RuntimeError("Chat service manager not initialized. Call initialize() first.")
        
        return await self._dispatcher.route_request(request)
    
    def get_registered_handlers(self) -> List[str]:
        """Get list of registered chat types."""
        if not self._dispatcher:
            return []
        return self._dispatcher.get_registered_handlers()
    
    def get_core_chat_manager(self) -> Optional[CoreChatManager]:
        """Get the core chat manager instance."""
        return self._core_chat_manager
    
    def get_dispatcher(self) -> Optional[ChatDispatcher]:
        """Get the chat dispatcher instance."""
        return self._dispatcher

# Global instance
chat_service_manager = ChatServiceManager()

# Convenience functions for backward compatibility
async def initialize_chat_services(api_key: str = None):
    """Initialize chat services globally using centralized db_manager."""
    await chat_service_manager.initialize(api_key)

async def route_chat_request(request: BaseChatRequest) -> Dict[str, Any]:
    """Route chat request using global manager."""
    return await chat_service_manager.route_request(request)

def get_available_chat_types() -> List[str]:
    """Get list of available chat types."""
    return chat_service_manager.get_registered_handlers()
