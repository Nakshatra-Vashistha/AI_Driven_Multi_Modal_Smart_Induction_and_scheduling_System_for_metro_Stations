import os
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv
import logging

# Load environment variables from .env file
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
CACHE_DIR = BASE_DIR / "cache"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
CACHE_DIR.mkdir(exist_ok=True)

class Config:
    """Main configuration class for RailSync application"""
    
    # Application settings
    APP_NAME = "RailSync"
    APP_VERSION = "1.0.0"
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    
    # Server settings - increased timeout for optimization
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", 8000))
    WORKERS = int(os.getenv("WORKERS", 1))
    SERVER_TIMEOUT = int(os.getenv("SERVER_TIMEOUT", 300))  # 5 minutes for long optimizations
    
    # Data source configuration
    DATA_SOURCE = {
        "type": os.getenv("DATA_SOURCE_TYPE", "excel"),  # excel, database, api
        "file_path": os.getenv("DATA_FILE_PATH", str(DATA_DIR / "railsync_week_dataset_OG.xlsx")),
        "database_url": os.getenv("DATABASE_URL", ""),
        "api_endpoint": os.getenv("API_ENDPOINT", ""),
        "update_interval_minutes": int(os.getenv("DATA_UPDATE_INTERVAL", 30)),
        "cache_enabled": os.getenv("DATA_CACHE_ENABLED", "True").lower() == "true",
        "cache_ttl_minutes": int(os.getenv("DATA_CACHE_TTL", 5))
    }
    
    # LLM Configuration (Ollama) - disabled for performance
    LLM_CONFIG = {
        "enabled": os.getenv("LLM_ENABLED", "False").lower() == "true",  # Disabled by default
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        "model": os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
        "timeout_seconds": int(os.getenv("LLM_TIMEOUT", 30)),
        "temperature": float(os.getenv("LLM_TEMPERATURE", 0.1)),
        "max_tokens": int(os.getenv("LLM_MAX_TOKENS", 200)),
        "strategy_enabled": os.getenv("LLM_STRATEGY_ENABLED", "False").lower() == "true",
        "explanation_enabled": os.getenv("LLM_EXPLANATION_ENABLED", "False").lower() == "true"
    }
    
    # PSO Optimization Configuration - tuned for better convergence
    PSO_CONFIG = {
        "inertia": float(os.getenv("PSO_INERTIA", 0.6)),  # Reduced for faster convergence
        "cognitive_coeff": float(os.getenv("PSO_COGNITIVE", 1.2)),  # Reduced from 1.5
        "social_coeff": float(os.getenv("PSO_SOCIAL", 1.2)),  # Reduced from 1.5
        "max_velocity": float(os.getenv("PSO_MAX_VELOCITY", 0.3)),  # Increased for better exploration
        "min_bid": float(os.getenv("PSO_MIN_BID", 0.1)),
        "max_bid": float(os.getenv("PSO_MAX_BID", 2.0)),
        "max_iterations": int(os.getenv("PSO_MAX_ITERATIONS", 50)),  # Reduced for performance
        "convergence_threshold": float(os.getenv("PSO_CONVERGENCE_THRESHOLD", 1e-3)),  # Loosened
        "early_stopping": int(os.getenv("PSO_EARLY_STOPPING", 5)),  # More aggressive early stopping
        "population_size": int(os.getenv("PSO_POPULATION_SIZE", 20))  # Added population size control
    }
    
    # Default Optimization Weights - adjusted for better scoring
    DEFAULT_WEIGHTS = {
        "branding": float(os.getenv("WEIGHT_BRANDING", 1.0)),  # Increased positive weights
        "mileage": float(os.getenv("WEIGHT_MILEAGE", 0.7)),
        "shunting": float(os.getenv("WEIGHT_SHUNTING", -0.5)),  # Reduced negative weights
        "maintenance": float(os.getenv("WEIGHT_MAINTENANCE", -0.6)),
        "cleaning": float(os.getenv("WEIGHT_CLEANING", -0.2)),
        "availability": float(os.getenv("WEIGHT_AVAILABILITY", 0.8))  # Added availability weight
    }
    
    # Resource Constraints - adjusted for realistic scenarios
    RESOURCE_CONSTRAINTS = {
        "default_trains_needed": int(os.getenv("DEFAULT_TRAINS_NEEDED", 8)),
        "max_trains_available": int(os.getenv("MAX_TRAINS_AVAILABLE", 15)),
        "default_cleaning_bays": int(os.getenv("DEFAULT_CLEANING_BAYS", 3)),
        "default_cleaning_staff": int(os.getenv("DEFAULT_CLEANING_STAFF", 5)),
        "max_cleaning_slots": int(os.getenv("MAX_CLEANING_SLOTS", 8)),
        "optimization_timeout_seconds": int(os.getenv("OPTIMIZATION_TIMEOUT", 60)),  # Increased timeout
        "min_trains_for_optimization": int(os.getenv("MIN_TRAINS_FOR_OPTIMIZATION", 5))
    }
    
    # Maintenance Thresholds
    MAINTENANCE_THRESHOLDS = {
        "brake_pad_critical": int(os.getenv("BRAKE_PAD_CRITICAL", 20)),
        "brake_pad_warning": int(os.getenv("BRAKE_PAD_WARNING", 40)),
        "bogie_wear_critical": int(os.getenv("BOGIE_WEAR_CRITICAL", 80)),
        "bogie_wear_warning": int(os.getenv("BOGIE_WEAR_WARNING", 60)),
        "hvac_critical": int(os.getenv("HVAC_CRITICAL", 30)),
        "hvac_warning": int(os.getenv("HVAC_WARNING", 50)),
        "work_orders_critical": int(os.getenv("WORK_ORDERS_CRITICAL", 3)),
        "work_orders_warning": int(os.getenv("WORK_ORDERS_WARNING", 1))
    }
    
    # Cleaning Configuration
    CLEANING_CONFIG = {
        "routine_cleaning_priority": int(os.getenv("ROUTINE_CLEANING_PRIORITY", 1)),
        "deep_clean_priority": int(os.getenv("DEEP_CLEAN_PRIORITY", 3)),
        "high_mileage_threshold": int(os.getenv("HIGH_MILEAGE_THRESHOLD", 300)),
        "high_mileage_priority_bonus": int(os.getenv("HIGH_MILEAGE_BONUS", 2)),
        "maintenance_priority_bonus": int(os.getenv("MAINTENANCE_PRIORITY_BONUS", 1))
    }
    
    # Logging Configuration - more detailed logging
    LOGGING_CONFIG = {
        "level": os.getenv("LOG_LEVEL", "DEBUG" if DEBUG else "INFO"),
        "file": LOG_DIR / "railsync.log",
        "max_size_mb": int(os.getenv("LOG_MAX_SIZE_MB", 10)),
        "backup_count": int(os.getenv("LOG_BACKUP_COUNT", 5)),
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "optimization_log_file": LOG_DIR / "optimization.log"  # Separate optimization logs
    }
    
    # RL Configuration - disabled for stability
    RL_CONFIG = {
        "enabled": os.getenv("RL_ENABLED", "False").lower() == "true",  # Disabled by default
        "learning_rate": float(os.getenv("RL_LEARNING_RATE", 0.1)),
        "discount_factor": float(os.getenv("RL_DISCOUNT_FACTOR", 0.9)),
        "exploration_rate": float(os.getenv("RL_EXPLORATION_RATE", 0.2)),
        "feedback_history_size": int(os.getenv("RL_HISTORY_SIZE", 100))
    }
    
    # API Configuration - increased timeouts
    API_CONFIG = {
        "cors_origins": os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(","),
        "rate_limit_requests": int(os.getenv("RATE_LIMIT_REQUESTS", 50)),  # Reduced for stability
        "rate_limit_minutes": int(os.getenv("RATE_LIMIT_MINUTES", 1)),
        "enable_docs": os.getenv("ENABLE_DOCS", "True").lower() == "true",
        "request_timeout": int(os.getenv("REQUEST_TIMEOUT", 120)),  # Increased timeout
        "max_request_size_mb": int(os.getenv("MAX_REQUEST_SIZE_MB", 10))
    }
    
    # Performance Optimization
    PERFORMANCE_CONFIG = {
        "enable_caching": os.getenv("ENABLE_CACHING", "True").lower() == "true",
        "cache_ttl_seconds": int(os.getenv("CACHE_TTL_SECONDS", 300)),
        "preload_data": os.getenv("PRELOAD_DATA", "True").lower() == "true",
        "batch_size": int(os.getenv("BATCH_SIZE", 10)),
        "parallel_processing": os.getenv("PARALLEL_PROCESSING", "False").lower() == "true",
        "max_concurrent_requests": int(os.getenv("MAX_CONCURRENT_REQUESTS", 5))
    }

    @classmethod
    def get_database_url(cls) -> Optional[str]:
        """Get database URL with fallback"""
        if cls.DATA_SOURCE["database_url"]:
            return cls.DATA_SOURCE["database_url"]
        return None

    @classmethod
    def validate_config(cls):
        """Validate configuration settings"""
        errors = []
        
        # Validate DATA_SOURCE
        if cls.DATA_SOURCE["type"] not in ["excel", "database", "api", "supabase"]:
            errors.append("DATA_SOURCE_TYPE must be 'excel', 'database', 'api', or 'supabase'")

        
        if cls.DATA_SOURCE["type"] == "excel" and not Path(cls.DATA_SOURCE["file_path"]).exists():
            errors.append(f"Data file not found: {cls.DATA_SOURCE['file_path']}")
        
        # Validate weights sum to reasonable range
        weight_sum = sum(abs(w) for w in cls.DEFAULT_WEIGHTS.values())
        if weight_sum > 5.0:
            errors.append("Default weights sum too high, may cause optimization issues")
        
        # Validate resource constraints
        if cls.RESOURCE_CONSTRAINTS["default_trains_needed"] > cls.RESOURCE_CONSTRAINTS["max_trains_available"]:
            errors.append("Default trains needed cannot exceed max trains available")
        
        # Validate PSO parameters
        if cls.PSO_CONFIG["inertia"] < 0 or cls.PSO_CONFIG["inertia"] > 1:
            errors.append("PSO inertia must be between 0 and 1")
        
        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")

# Initialize and validate config
try:
    Config.validate_config()
except ValueError as e:
    logging.error(f"Configuration validation failed: {e}")
    # You might want to exit here or use default values
    raise

# Optional: Environment-specific overrides
class DevelopmentConfig(Config):
    """Development-specific configuration"""
    DEBUG = True
    LOGGING_CONFIG = {
        **Config.LOGGING_CONFIG,
        "level": "DEBUG"
    }
    # More aggressive optimization in development
    PSO_CONFIG = {
        **Config.PSO_CONFIG,
        "max_iterations": 30,
        "population_size": 15
    }

class ProductionConfig(Config):
    """Production-specific configuration"""
    DEBUG = False
    LLM_CONFIG = {
        **Config.LLM_CONFIG,
        "timeout_seconds": 30,
        "max_tokens": 150
    }
    PSO_CONFIG = {
        **Config.PSO_CONFIG,
        "max_iterations": 25,  # Faster convergence for production
        "population_size": 10
    }
    # Performance optimizations for production
    PERFORMANCE_CONFIG = {
        **Config.PERFORMANCE_CONFIG,
        "enable_caching": True,
        "preload_data": True
    }

# Select config based on environment
def get_config() -> Config:
    """Get appropriate config based on environment"""
    env = os.getenv("ENVIRONMENT", "development")
    
    if env == "production":
        return ProductionConfig()
    elif env == "development":
        return DevelopmentConfig()
    else:
        return Config()

# Global config instance
current_config = get_config()

# Example usage:
if __name__ == "__main__":
    print(f"Application: {current_config.APP_NAME} v{current_config.APP_VERSION}")
    print(f"Environment: {current_config.ENVIRONMENT}")
    print(f"Data source: {current_config.DATA_SOURCE['type']}")
    print(f"LLM Enabled: {current_config.LLM_CONFIG['enabled']}")
    print(f"Default weights: {current_config.DEFAULT_WEIGHTS}")
    print(f"PSO Max Iterations: {current_config.PSO_CONFIG['max_iterations']}")
    print(f"Optimization Timeout: {current_config.RESOURCE_CONSTRAINTS['optimization_timeout_seconds']}s")