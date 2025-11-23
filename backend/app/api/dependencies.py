"""
Dependency injection module for RailSync API.
Provides shared dependencies and utilities for API endpoints.
"""

import os
import logging
from typing import Dict, List, Optional, Any, Generator
from functools import lru_cache
from datetime import datetime, timedelta

import requests
from fastapi import Depends, HTTPException, status, Query, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
import redis
from redis import Redis
import orjson

# Ensure these imports match your actual class names
from config import current_config
from core.optimization.ga_scheduler import GeneticAlgorithmScheduler
from core.preprocessing.data_ingestor import DataIngestor
from ml.llm_orchestrator.local_llm_client import LocalLLMClient
from core.optimization.pso_optimizer import PSOOptimizer


# Configure logging
logger = logging.getLogger(__name__)

# Security scheme for API authentication
security_scheme = HTTPBearer(auto_error=False)

class RateLimiter:
    """Simple rate limiting implementation using Redis"""
    
    def __init__(self, redis_client: Redis, requests_per_minute: int = 60):
        self.redis = redis_client
        self.requests_per_minute = requests_per_minute
    
    def is_rate_limited(self, key: str) -> bool:
        """Check if a client has exceeded rate limits"""
        # Skip rate limiting if Redis is not available
        if self.redis is None:
            return False
            
        try:
            current = self.redis.get(key)
            if current and int(current) >= self.requests_per_minute:
                return True
            
            # Use pipeline for atomic operations
            pipe = self.redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, 60)  # Expire after 1 minute
            pipe.execute()
            return False
        except redis.RedisError as e:
            logger.error(f"Rate limiting error: {e}")
            return False  # Fail open on Redis errors

class CacheManager:
    """Cache management for API responses and optimization results"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.prefix = "railsync:cache:"
    
    def get_cached_response(self, key: str) -> Optional[Dict[str, Any]]:
        """Get cached API response"""
        try:
            cached = self.redis.get(f"{self.prefix}{key}")
            if cached:
                return orjson.loads(cached)
        except (redis.RedisError, orjson.JSONDecodeError) as e:
            logger.warning(f"Cache read error: {e}")
        return None
    
    def set_cached_response(self, key: str, data: Dict[str, Any], ttl: int = 300) -> bool:
        """Cache API response with TTL"""
        try:
            serialized = orjson.dumps(data)
            self.redis.setex(f"{self.prefix}{key}", ttl, serialized)
            return True
        except (redis.RedisError, TypeError) as e:
            logger.warning(f"Cache write error: {e}")
            return False
    
    def generate_cache_key(self, endpoint: str, params: Dict[str, Any]) -> str:
        """Generate consistent cache key from endpoint and parameters"""
        sorted_params = sorted(params.items())
        param_str = ":".join(f"{k}={v}" for k, v in sorted_params if v is not None)
        return f"{endpoint}:{param_str}"

class APIKeyValidator:
    """API key validation for external integrations"""
    
    def __init__(self):
        self.valid_keys = set()
        self.load_api_keys()
    
    def load_api_keys(self):
        """Load API keys from environment variables"""
        api_keys = os.getenv("API_KEYS", "").split(",")
        self.valid_keys = {key.strip() for key in api_keys if key.strip()}
    
    def validate_api_key(self, api_key: Optional[str] = None) -> bool:
        """Validate provided API key"""
        if not self.valid_keys:
            return True  # No keys configured, allow all
        
        if not api_key:
            return False
        
        return api_key in self.valid_keys

# Dependency classes
class CommonQueryParams:
    """Common query parameters for pagination and filtering"""
    
    def __init__(
        self,
        skip: int = Query(0, ge=0, description="Number of items to skip"),
        limit: int = Query(100, ge=1, le=1000, description="Maximum number of items to return"),
        sort_by: str = Query("id", description="Field to sort by"),
        sort_order: str = Query("asc", description="Sort order (asc/desc)")
    ):
        self.skip = skip
        self.limit = limit
        self.sort_by = sort_by
        self.sort_order = sort_order

class OptimizationParams:
    """Parameters for optimization requests"""
    
    def __init__(
        self,
        use_llm_strategy: bool = Query(True, description="Use LLM for strategy generation"),
        use_llm_explanation: bool = Query(True, description="Use LLM for explanation"),
        optimization_steps: int = Query(50, ge=10, le=200, description="Number of optimization steps"),
        timeout: int = Query(60, ge=10, le=300, description="Optimization timeout in seconds")
    ):
        self.use_llm_strategy = use_llm_strategy
        self.use_llm_explanation = use_llm_explanation
        self.optimization_steps = optimization_steps
        self.timeout = timeout

# Dependency functions
@lru_cache(maxsize=1)
def get_config():
    """Get application configuration"""
    return current_config

def get_data_loader() -> DataIngestor:
    """Get data loader instance with proper initialization"""
    try:
        # Default to Excel dataset if no path provided
        data_file_path = os.getenv(
            "DATA_FILE_PATH",
            r"D:\A - SIH2025\Data_Ingesion\railsync_week_dataset_OG.xlsx"
        )
        return DataIngestor(data_file_path)
    except Exception as e:
        logger.error(f"Failed to initialize data loader: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Data loader initialization failed"
        )


def get_llm_client() -> Optional[LocalLLMClient]:
    """Get LLM client instance with proper initialization"""
    try:
        # Initialize LLM client with supported arguments only
        return LocalLLMClient()
    except Exception as e:
        logger.error(f"Failed to initialize LLM client: {e}")
        # Don't raise error here as LLM might be optional
        return None


def get_pso_negotiator() -> Generator[PSOOptimizer, None, None]:
    """Get PSO optimizer instance with proper initialization"""
    try:
        # FIXED: PSOOptimizer requires parameters - provide defaults
        negotiator = PSOOptimizer(
            agents=[],  # Will be populated by calling code
            weights={}  # Will be populated by calling code
        )
        yield negotiator
    except Exception as e:
        logger.error(f"Failed to initialize PSO negotiator: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="PSO negotiator initialization failed"
        )

def get_ga_scheduler() -> Generator[GeneticAlgorithmScheduler, None, None]:
    """Get GA scheduler instance with proper initialization"""
    try:
        # FIXED: GA scheduler requires parameters - provide defaults
        # In actual usage, these should be passed from the request
        scheduler = GeneticAlgorithmScheduler(
            eligible_trains=[],  # Will be populated by calling code
            available_stabling_bays=10,
            available_cleaning_bays=2, 
            available_cleaning_staff=3,
            trains_needed=12
        )
        yield scheduler
    except Exception as e:
        logger.error(f"Failed to initialize GA scheduler: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GA scheduler initialization failed"
        )

def get_redis_client() -> Generator[Redis, None, None]:
    """Get Redis client for caching and rate limiting"""
    try:
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        redis_client = redis.from_url(redis_url, decode_responses=False)
        # Test connection
        redis_client.ping()
        yield redis_client
    except redis.RedisError as e:
        logger.warning(f"Redis not available, skipping rate limiting (demo mode): {e}")
        # Return None to indicate Redis is unavailable
        yield None

def get_rate_limiter(
    redis_client: Redis = Depends(get_redis_client)
) -> Generator[RateLimiter, None, None]:
    """Get rate limiter instance"""
    config = get_config()
    yield RateLimiter(redis_client, config.API_CONFIG["rate_limit_requests"])

def get_cache_manager(
    redis_client: Redis = Depends(get_redis_client)
) -> Generator[CacheManager, None, None]:
    """Get cache manager instance"""
    yield CacheManager(redis_client)

def get_api_key_validator() -> Generator[APIKeyValidator, None, None]:
    """Get API key validator instance"""
    yield APIKeyValidator()

# Security dependencies
async def get_api_key(
    api_key: Optional[str] = Header(None, alias="X-API-Key"),
    validator: APIKeyValidator = Depends(get_api_key_validator)
) -> str:
    """Validate API key for external access"""
    if not validator.validate_api_key(api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key"
        )
    return api_key

async def optional_api_key(
    api_key: Optional[str] = Header(None, alias="X-API-Key"),
    validator: APIKeyValidator = Depends(get_api_key_validator)
) -> Optional[str]:
    """Optional API key validation"""
    if api_key and not validator.validate_api_key(api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    return api_key

async def rate_limit_check(
    client_ip: Optional[str] = Header(None, alias="X-Forwarded-For"),
    rate_limiter: RateLimiter = Depends(get_rate_limiter)
) -> None:
    """Check if client has exceeded rate limits"""
    # Skip rate limiting if Redis is not available (demo mode)
    if rate_limiter.redis is None:
        logger.info("Redis not available, skipping rate limit (demo mode)")
        return
    
    client_ip = client_ip or "127.0.0.1"
    if rate_limiter.is_rate_limited(f"rate_limit:{client_ip}"):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        )

# Health check dependencies
def get_health_dependencies() -> Dict[str, Any]:
    """Get health status of all dependencies with proper error handling"""
    status = {}
    
    # Check Redis
    try:
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        redis_client = redis.from_url(redis_url)
        redis_client.ping()
        status["redis"] = "healthy"
    except redis.RedisError:
        status["redis"] = "unhealthy"
    
    # Check LLM service (with proper initialization)
    try:
        llm_client = LocalLLMClient(
            model_path=os.getenv("LLM_MODEL_PATH", "models/llm"),
            timeout=5  # Short timeout for health check
        )
        # Simple ping test
        if hasattr(llm_client, 'is_available') and llm_client.is_available():
            status["llm"] = "healthy"
        else:
            status["llm"] = "unavailable"
    except Exception:
        status["llm"] = "unhealthy"
    
    # Check data source (with proper initialization)
    try:
        data_file_path = os.getenv("DATA_FILE_PATH", "data/train_data.csv")
        data_loader = DataIngestor(data_file_path)
        if hasattr(data_loader, 'test_connection') and data_loader.test_connection():
            status["data_source"] = "healthy"
        else:
            status["data_source"] = "unavailable"
    except Exception:
        status["data_source"] = "unhealthy"
    
    return status

# Response models for dependency injection
class HealthStatus(BaseModel):
    """Health status response model"""
    status: str = Field(..., description="Overall health status")
    components: Dict[str, str] = Field(..., description="Individual component status")
    timestamp: datetime = Field(..., description="Timestamp of health check")

class RateLimitHeaders(BaseModel):
    """Rate limit headers model"""
    x_rate_limit_limit: int = Field(..., alias="X-RateLimit-Limit")
    x_rate_limit_remaining: int = Field(..., alias="X-RateLimit-Remaining")
    x_rate_limit_reset: int = Field(..., alias="X-RateLimit-Reset")

def validate_date_format(date_str: str) -> datetime:
    """Validate and parse date string, using DD-MM-YYYY format for internal use"""
    # Handle None case - fetch available dates and use first one
    if date_str is None:
        try:
            # Import here to avoid circular imports
            from core.preprocessing.data_ingestor import DataIngestor
            data_file_path = os.getenv(
                "DATA_FILE_PATH",
                r"D:\A - SIH2025\Data_Ingesion\railsync_week_dataset_OG.xlsx"
            )
            ingestor = DataIngestor(data_file_path)
            available_dates = ingestor.get_available_dates()
            if available_dates:
                date_str = available_dates[0]  # Use first available date
                logger.info(f"No date provided, using first available date: {date_str}")
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No date provided and no available dates found in dataset"
                )
        except Exception as e:
            logger.error(f"Failed to fetch available dates: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No date provided and could not determine available dates"
            )
    
    try:
        # Parse as DD-MM-YYYY (internal format)
        return datetime.strptime(date_str, "%d-%m-%Y")
    except ValueError:
        # If DD-MM-YYYY fails, try to parse as YYYY-MM-DD (API format) and convert
        try:
            parsed_date = datetime.strptime(date_str, "%Y-%m-%d")
            # Convert to DD-MM-YYYY format for internal use
            converted_date_str = parsed_date.strftime("%d-%m-%Y")
            return datetime.strptime(converted_date_str, "%d-%m-%Y")
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid date format. Use DD-MM-YYYY or YYYY-MM-DD."
            )

def validate_train_count(count: int, max_count: int = 50) -> int:
    """Validate train count parameter"""
    if count < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Train count cannot be negative"
        )
    if count > max_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Train count cannot exceed {max_count}"
        )
    return count

# Export commonly used dependencies
__all__ = [
    "get_config",
    "get_data_loader",
    "get_llm_client",
    "get_pso_negotiator",
    "get_ga_scheduler",
    "get_redis_client",
    "get_rate_limiter",
    "get_cache_manager",
    "get_api_key",
    "optional_api_key",
    "rate_limit_check",
    "CommonQueryParams",
    "OptimizationParams",
    "get_health_dependencies",
    "validate_date_format",
    "validate_train_count",
]