"""
Cloud Configuration for SRO Super App
Designed for easy migration to Cloud SQL (AWS RDS, Google Cloud SQL, Azure SQL)
"""

import os
from dotenv import load_dotenv

load_dotenv()

class CloudConfig:
    """Cloud database configuration with fallback to local SQLite."""
    
    def __init__(self):
        self.environment = os.getenv("ENVIRONMENT", "local")
        self.db_type = os.getenv("DB_TYPE", "sqlite")  # sqlite, postgresql, mysql
        
    @property
    def database_url(self) -> str:
        """Get database URL based on environment and DB type."""
        
        if self.environment == "production":
            return self._get_production_url()
        else:
            return self._get_local_url()
    
    def _get_production_url(self) -> str:
        """Production database URL for cloud deployment."""
        
        if self.db_type == "postgresql":
            # PostgreSQL (AWS RDS, Google Cloud SQL)
            return (
                f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
                f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '5432')}"
                f"/{os.getenv('DB_NAME')}"
            )
        elif self.db_type == "mysql":
            # MySQL (AWS RDS, Azure Database)
            return (
                f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
                f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '3306')}"
                f"/{os.getenv('DB_NAME')}"
            )
        else:
            # Fallback to SQLite in production (not recommended)
            return "sqlite:///data/master_vault.db"
    
    def _get_local_url(self) -> str:
        """Local development database URL."""
        
        if self.db_type == "postgresql":
            return (
                f"postgresql://{os.getenv('LOCAL_DB_USER', 'postgres')}"
                f":{os.getenv('LOCAL_DB_PASSWORD', 'password')}"
                f"@{os.getenv('LOCAL_DB_HOST', 'localhost')}"
                f":{os.getenv('LOCAL_DB_PORT', '5432')}"
                f"/{os.getenv('LOCAL_DB_NAME', 'sro_dev')}"
            )
        elif self.db_type == "mysql":
            return (
                f"mysql+pymysql://{os.getenv('LOCAL_DB_USER', 'root')}"
                f":{os.getenv('LOCAL_DB_PASSWORD', 'password')}"
                f"@{os.getenv('LOCAL_DB_HOST', 'localhost')}"
                f":{os.getenv('LOCAL_DB_PORT', '3306')}"
                f"/{os.getenv('LOCAL_DB_NAME', 'sro_dev')}"
            )
        else:
            # Default SQLite for local development
            return "sqlite:///data/master_vault.db"
    
    @property
    def encryption_key(self) -> str:
        """Get encryption key for database."""
        return os.getenv("SRO_MASTER_KEY", "your_default_strong_key_here")
    
    @property
    def is_cloud_environment(self) -> bool:
        """Check if running in cloud environment."""
        return self.environment == "production"
    
    @property
    def connection_pool_size(self) -> int:
        """Get connection pool size based on environment."""
        if self.is_cloud_environment:
            return int(os.getenv("DB_POOL_SIZE", "20"))
        else:
            return int(os.getenv("LOCAL_DB_POOL_SIZE", "5"))
    
    @property
    def connection_timeout(self) -> int:
        """Get connection timeout in seconds."""
        return int(os.getenv("DB_TIMEOUT", "30"))
    
    def get_migration_script_path(self) -> str:
        """Get path to migration script for cloud deployment."""
        return os.getenv("MIGRATION_SCRIPT_PATH", "backend/migrations/cloud_migration.sql")

class SecurityConfig:
    """Security configuration for cloud deployment."""
    
    @property
    def jwt_secret_key(self) -> str:
        """JWT secret key for authentication."""
        return os.getenv("JWT_SECRET_KEY", "your_jwt_secret_key_change_in_production")
    
    @property
    def jwt_algorithm(self) -> str:
        """JWT algorithm."""
        return os.getenv("JWT_ALGORITHM", "HS256")
    
    @property
    def jwt_expiration_hours(self) -> int:
        """JWT token expiration in hours."""
        return int(os.getenv("JWT_EXPIRATION_HOURS", "24"))
    
    @property
    def cors_origins(self) -> list:
        """CORS allowed origins."""
        origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:8000")
        return [origin.strip() for origin in origins.split(",")]
    
    @property
    def rate_limit_per_minute(self) -> int:
        """Rate limit per minute for API."""
        return int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

# Global configuration instances
cloud_config = CloudConfig()
security_config = SecurityConfig()

# Database migration helper
def get_migration_commands() -> list:
    """Get SQL commands for cloud migration."""
    return [
        # Create indexes for better performance in cloud
        "CREATE INDEX IF NOT EXISTS idx_core_users_username ON core_users(username);",
        "CREATE INDEX IF NOT EXISTS idx_core_users_email ON core_users(email);",
        "CREATE INDEX IF NOT EXISTS idx_core_users_role ON core_users(role);",
        "CREATE INDEX IF NOT EXISTS idx_core_permissions_user_id ON core_permissions(user_id);",
        "CREATE INDEX IF NOT EXISTS idx_core_permissions_plugin_id ON core_permissions(plugin_id);",
        "CREATE INDEX IF NOT EXISTS idx_sources_user_id ON sources(user_id);",
        "CREATE INDEX IF NOT EXISTS idx_sources_project_id ON sources(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_sources_status ON sources(status);",
        "CREATE INDEX IF NOT EXISTS idx_core_projects_user_id ON core_projects(user_id);",
        "CREATE INDEX IF NOT EXISTS idx_chat_threads_project_id ON chat_threads(project_id);",
        "CREATE INDEX IF NOT EXISTS idx_chat_messages_thread_id ON chat_messages(thread_id);",
    ]

# Environment validation
def validate_cloud_config() -> bool:
    """Validate required environment variables for cloud deployment."""
    required_vars = []
    
    if cloud_config.is_cloud_environment:
        required_vars = [
            "DB_TYPE", "DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME",
            "JWT_SECRET_KEY", "SRO_MASTER_KEY"
        ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {missing_vars}")
        return False
    
    return True
