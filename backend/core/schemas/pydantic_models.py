from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime

class ScheduleRequest(BaseModel):
    data_file_path: Optional[str] = None
    trains_needed: int = Field(25, ge=1, le=40)
    available_cleaning_bays: int = Field(3, ge=0)
    available_cleaning_staff: int = Field(5, ge=0)
    available_stabling_bays: int = Field(8, ge=1, le=20)
    optimization_steps: int = Field(50, ge=10, le=200)
    use_llm_strategy: bool = True
    use_llm_explanation: bool = True
    date: Optional[str] = Field(None, description="Specific date to use (format: YYYY-MM-DD or DD-MM-YYYY). If not provided, uses most recent date.")
    default_weights: Dict[str, float] = {
        "branding": 1.0,           # FIXED: Matches objective_function
        "branding_urgency": 2.0,   # FIXED: Matches objective_function
        "breach_penalty": 3.0,     # FIXED: Matches objective_function
        "mileage_balance": 0.5,    # FIXED: Changed from "mileage": -0.5
        "shunting_complexity": -1.0, # FIXED: Changed from "shunting": -1.0
        "maintenance_urgency": -1.0, # FIXED: Changed from "maintenance": -0.9
        "cleaning_efficiency": 0.8,  # ADDED: Missing from original
        "departure_priority": 1.5,   # ADDED: Missing from original
        "stabling_efficiency": 0.7,  # ADDED: Missing from original
        "constraints_penalty": -10.0 # ADDED: Missing from original
    }
    llm_constraints: Optional[Dict[str, Any]] = None

class TrainStatus(BaseModel):
    train_id: str
    reasons: List[str]
    urgency: int = 0
    cleaning_type: Optional[str] = None
    cleaning_priority: Optional[str] = None

class ScheduledTrain(BaseModel):
    rank: int
    train_id: str
    utility_score: float
    bid_value: float
    stabling_bay: int = Field(..., ge=1, description="Assigned stabling bay number (1-based)")  # FIXED: Changed from Optional to required
    stabling_position: str
    shunting_complexity: float
    ready_time: Optional[datetime] = None
    departure_time: Optional[datetime] = None
    reasoning: str

class ScheduleResponse(BaseModel):
    success: bool
    message: str
    trains_needed: int
    trains_available: int
    optimization_score: float
    strategic_weights: Dict[str, float]
    llm_explanation: Optional[str] = None
    stabling_instructions: Optional[str] = None
    final_schedule: List[ScheduledTrain]
    train_categories: Dict[str, List[TrainStatus]]
    stabling_analysis: Optional[Dict[str, Any]] = None

class StablingAnalysis(BaseModel):
    bay_assignments: Dict[str, Any]
    total_shunting_complexity: float
    average_complexity: float
    position_distribution: Dict[str, int]
    head_position_ratio: float
    efficiency_score: float

class RLFeedback(BaseModel):
    schedule_id: str
    execution_date: datetime
    actual_vs_planned: Dict[str, float]
    issues_encountered: List[str]
    performance_score: float
    branding_performance: Optional[Dict[str, float]] = None
    stabling_efficiency: Optional[float] = None
    suggested_weight_adjustments: Optional[Dict[str, float]] = None

class SystemStatus(BaseModel):
    status: str
    last_schedule_time: Optional[str] = None
    eligible_trains: Optional[int] = None
    schedule_generated: Optional[int] = None
    message: Optional[str] = None

class AvailableDatesResponse(BaseModel):
    available_dates: List[str]
    success: bool
    error: Optional[str] = None