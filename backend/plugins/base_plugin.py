from abc import ABC, abstractmethod
from typing import Dict, Any

class BasePlugin(ABC):
    """
    Abstract Base Class (ABC) for all SRO data processing plugins.

    This class defines the "contract" that every plugin must adhere to.
    The main pipeline (e.g., in main.py) will interact with all plugins
    through this common interface, allowing for a modular and extensible
    architecture.
    """

    def __init__(self, db_manager: Any, ai_service: Any):
        """
        Initializes the plugin with shared core services.

        Args:
            db_manager: The central database manager for getting connections.
            ai_service: The central AI service for making calls to models.
        """
        self.db_manager = db_manager
        self.ai_service = ai_service

    @property
    @abstractmethod
    def plugin_name(self) -> str:
        """
        A unique identifier for the plugin (e.g., 'full_research', 'generic').
        This should be a static property.
        """
        pass

    @abstractmethod
    def can_handle(self, source: Dict[str, Any]) -> bool:
        """
        Determines if this plugin is capable of processing the given source document.

        Args:
            source: A dictionary representing a row from the 'sources' table,
                    which must include at least the 'category' field.

        Returns:
            True if the plugin can handle this source category, False otherwise.
        """
        pass

    @abstractmethod
    async def process(self, source: Dict[str, Any]):
        """
        The main processing logic for the plugin.

        This method will contain the entire end-to-end pipeline for a specific
        document type, including:
        1. Retrieving necessary data (chunks).
        2. Selecting the appropriate prompts.
        3. Calling the AI service for extraction.
        4. Instantiating its own repositories.
        5. Saving results to both Core and Plugin-specific database tables.

        Args:
            source: A dictionary representing the source document to be processed.
        """
        pass