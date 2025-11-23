# Import all endpoints
from .schedule import router as schedule_router
from .feedback import router as feedback_router
from .simulate import router as simulate_router  # ADD THIS LINE

# Export all routers
__all__ = ["schedule_router", "feedback_router", "simulate_router"]  # UPDATE THIS LINE