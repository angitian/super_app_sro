import os
import importlib
import inspect
from typing import List, Optional, Any, Generator

import logging
logger = logging.getLogger("PluginManager")

from backend.plugins.base_plugin import BasePlugin

class PluginManager:
    """
    [V3 - Refactored for Stability]
    Dynamically discovers, loads, and manages plugins.
    Initialization is separated from loading to prevent circular dependencies.
    """
    def __init__(self, db_manager: Any, ai_service: Any):
        """
        Initializes the manager but does NOT load plugins automatically.
        """
        self.db_manager = db_manager
        self.ai_service = ai_service
        self._plugins: List[BasePlugin] = []

    def load_plugins(self):
        """
        Scans the 'backend/plugins' directory, imports valid plugin modules,
        and instantiates the plugin class. This should be called once.
        """
        if self._plugins:
            logger.info("Plugins already loaded. Skipping.")
            return

        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        plugins_dir = os.path.join(project_root, 'backend', 'plugins')
        
        logger.info("--- Plugin Discovery ---")
        logger.info(f"Scanning for plugins in: {plugins_dir}")

        for folder_name in os.listdir(plugins_dir):
            plugin_path = os.path.join(plugins_dir, folder_name)
            if os.path.isdir(plugin_path) and not folder_name.startswith('__'):
                try:
                    # Always use the folder_name to construct the module path. This is the fix.
                    module_name = f"backend.plugins.{folder_name}.plugin"
                    module = importlib.import_module(module_name)

                    for name, obj in inspect.getmembers(module):
                        if inspect.isclass(obj) and issubclass(obj, BasePlugin) and obj is not BasePlugin:
                            plugin_instance = obj(self.db_manager, self.ai_service)
                            self._plugins.append(plugin_instance)
                            logger.info(f"  ✅ Loaded plugin '{plugin_instance.plugin_name}' from folder '{folder_name}'")
                            break
                except ImportError:
                    # This is normal if a folder doesn't have a 'plugin.py' file
                    pass
                except Exception as e:
                    logger.error(f"  ❌ Error loading plugin from folder '{folder_name}': {e}")
        
        logger.info(f"Total plugins loaded: {len(self._plugins)}")
        logger.info("------------------------")

    def get_all_plugin_queries(self) -> Generator[str, None, None]:
        """
        Scans all plugin folders for 'schema.py' and yields their creation queries.
        """
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        plugins_dir = os.path.join(project_root, 'backend', 'plugins')

        for folder_name in os.listdir(plugins_dir):
            if os.path.isdir(os.path.join(plugins_dir, folder_name)) and not folder_name.startswith('__'):
                try:
                    schema_module_name = f"backend.plugins.{folder_name}.schema"
                    schema_module = importlib.import_module(schema_module_name)
                    for name, obj in inspect.getmembers(schema_module):
                        if inspect.isclass(obj) and hasattr(obj, 'get_plugin_queries'):
                            yield from obj.get_plugin_queries()
                            break
                except ImportError:
                    continue

    def get_handler_for_source(self, source: dict) -> Optional[BasePlugin]:
        """
        [DEBUG VERSION]
        Finds the first plugin that can handle the source, with heavy-duty logging.
        """
        source_category = source.get('category', 'N/A')
        
        print("\n\n" + "="*60)
        print("--- DEBUG: Searching for handler ---")
        print(f"Searching for handler for category: '{source_category}'")
        print(f"This PluginManager instance has {len(self._plugins)} plugins loaded.")
        
        if self._plugins:
            print("Available plugins are:")
            for p in self._plugins:
                print(f"  - '{p.plugin_name}' (from class {p.__class__.__name__})")
        else:
            print("  - !!! NO PLUGINS ARE LOADED IN THIS INSTANCE !!!")

        print("-" * 20)

        for plugin in self._plugins:
            plugin_name = plugin.plugin_name
            
            # Using strip() to be safe from hidden whitespace
            is_match = source_category.strip() == plugin_name.strip()
            
            print(f"  -> Comparing '{source_category.strip()}' with '{plugin_name.strip()}' ... Match: {is_match}")
            
            if is_match:
                print(f"  ✅ SUCCESS: Match found! Handler is '{plugin_name}'.")
                print("="*60 + "\n\n")
                return plugin
        
        print(f"  ❌ FAILED: No matching plugin was found in this instance.")
        print("="*60 + "\n\n")
        
        logger.warning(f"No plugin found to handle category '{source_category}' for source ID {source.get('id')}")
        return None