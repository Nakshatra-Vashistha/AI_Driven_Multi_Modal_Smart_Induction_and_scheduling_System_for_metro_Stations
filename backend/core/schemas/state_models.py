from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from enum import Enum

class FitnessStatus(str, Enum):
    VALID = "valid"
    EXPIRING_SOON = "expiring_soon"
    INVALID = "invalid"
    UNKNOWN = "unknown"

class MaintenanceUrgency(str, Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class CleaningPriority(str, Enum):
    NONE = "none"
    ROUTINE = "routine"
    DEEP_CLEAN = "deep_clean"
    URGENT = "urgent"

class BrandingPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class RevenueRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class TrainCategory(str, Enum):
    ELIGIBLE = "eligible"
    CLEANING_REQUIRED = "cleaning_required"
    MAINTENANCE_REQUIRED = "maintenance_required"
    UNFIT = "unfit"
    BRANDING_CRITICAL = "branding_critical"  # New category

@dataclass
class FitnessCertificates:
    """Represents the fitness certificates for a train"""
    rolling_stock: FitnessStatus
    rolling_stock_expiry: Optional[datetime] = None
    signalling: FitnessStatus
    signalling_expiry: Optional[datetime] = None
    telecom: FitnessStatus
    telecom_expiry: Optional[datetime] = None
    
    def is_fully_valid(self) -> bool:
        return all([
            self.rolling_stock == FitnessStatus.VALID,
            self.signalling == FitnessStatus.VALID,
            self.telecom == FitnessStatus.VALID
        ])

@dataclass
class MaintenanceState:
    """Represents the maintenance state of a train"""
    total_mileage_km: int
    last_service_km: int
    next_service_due_km: int
    brake_pad_health_pct: int
    bogie_wear_pct: int
    hvac_health_pct: int
    open_work_orders: int
    critical_open_issue: bool
    unexpected_fault_flag: bool
    highest_priority_wo: Optional[str] = None
    urgency: MaintenanceUrgency = MaintenanceUrgency.NONE
    
    def calculate_urgency(self) -> MaintenanceUrgency:
        """Calculate maintenance urgency based on multiple factors"""
        score = 0
        
        if self.brake_pad_health_pct < 20:
            score += 2
        elif self.brake_pad_health_pct < 40:
            score += 1
            
        if self.bogie_wear_pct > 80:
            score += 2
        elif self.bogie_wear_pct > 60:
            score += 1
            
        if self.hvac_health_pct < 30:
            score += 2
        elif self.hvac_health_pct < 50:
            score += 1
            
        if self.open_work_orders > 3:
            score += 2
        elif self.open_work_orders > 1:
            score += 1
            
        if self.critical_open_issue:
            score += 3
            
        if score >= 5:
            return MaintenanceUrgency.CRITICAL
        elif score >= 3:
            return MaintenanceUrgency.HIGH
        elif score >= 2:
            return MaintenanceUrgency.MEDIUM
        elif score >= 1:
            return MaintenanceUrgency.LOW
        else:
            return MaintenanceUrgency.NONE

@dataclass
class BrandingContract:
    """Represents branding contract information with enhanced metrics"""
    partner: Optional[str] = None
    contract_start: Optional[datetime] = None
    contract_end: Optional[datetime] = None
    daily_min_exposure_hours: int = 0
    served_today_hours: int = 0
    revenue_penalty_risk: RevenueRisk = RevenueRisk.LOW
    priority: BrandingPriority = BrandingPriority.LOW
    deficit_hours: float = 0.0
    exposure_urgency: float = 0.0
    breach_severity: float = 0.0
    contract_active: bool = False
    contract_breached: bool = False
    
    def calculate_deficit(self) -> float:
        """Calculate branding exposure deficit"""
        return max(0, self.daily_min_exposure_hours - self.served_today_hours)
    
    def calculate_exposure_urgency(self) -> float:
        """Calculate urgency based on hours remaining and exposure needed"""
        current_hour = datetime.now().hour
        hours_remaining = max(0, 24 - current_hour)
        exposure_needed = self.calculate_deficit()
        
        if hours_remaining == 0 or exposure_needed == 0:
            return 0.0
            
        return exposure_needed / hours_remaining
    
    def calculate_breach_severity(self) -> float:
        """Calculate breach severity based on risk and urgency"""
        if not self.contract_breached:
            return 0.0
            
        risk_multiplier = {
            RevenueRisk.LOW: 1.0,
            RevenueRisk.MEDIUM: 2.0,
            RevenueRisk.HIGH: 3.0
        }
        
        return risk_multiplier.get(self.revenue_penalty_risk, 1.0) * self.exposure_urgency

@dataclass
class CleaningState:
    """Represents cleaning state and requirements"""
    cleaning_done: bool = False
    cleaning_type: str = "Routine"
    cleaning_bay: Optional[str] = None
    cleaning_slot_time: Optional[datetime] = None
    priority: CleaningPriority = CleaningPriority.NONE
    required: bool = False
    
    def determine_priority(self, mileage: int, work_orders: int) -> CleaningPriority:
        """Determine cleaning priority based on various factors"""
        if not self.required:
            return CleaningPriority.NONE
            
        score = 0
        if self.cleaning_type == "Deep-clean":
            score += 2
        else:
            score += 1
            
        if mileage > 300:  # High daily usage
            score += 1
            
        if work_orders > 0:  # Recent maintenance
            score += 1
            
        if score >= 3:
            return CleaningPriority.URGENT
        elif score >= 2:
            return CleaningPriority.DEEP_CLEAN
        else:
            return CleaningPriority.ROUTINE

@dataclass
class StablingGeometry:
    """Represents stabling position and shunting requirements"""
    stabling_bay: int
    stabling_position: str  # 'head', 'middle', 'tail'
    shunting_required_minutes: int
    earliest_ready_time: Optional[datetime] = None
    target_departure_time: Optional[datetime] = None
    max_shunt_minutes: int = 30
    
    def calculate_shunting_complexity(self) -> float:
        """Calculate shunting complexity score (lower is better)"""
        base_complexity = self.shunting_required_minutes / 5.0  # 5 minutes = 1 complexity point
        
        # Additional complexity based on position
        position_factor = 1.0
        if self.stabling_position == 'middle':
            position_factor = 1.5
        elif self.stabling_position == 'tail':
            position_factor = 2.0
            
        return base_complexity * position_factor

@dataclass
class TrainState:
    """Complete state representation for a single train"""
    train_id: str
    date: datetime
    fitness: FitnessCertificates
    maintenance: MaintenanceState
    branding: BrandingContract
    cleaning: CleaningState
    stabling: StablingGeometry
    daily_avg_km: int = 0
    category: TrainCategory = TrainCategory.ELIGIBLE
    rejection_reasons: List[str] = field(default_factory=list)
    utility_score: float = 0.0
    current_bid: float = 0.0
    branding_metrics: Dict[str, float] = field(default_factory=dict)  # New field for optimization
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'train_id': self.train_id,
            'fitness_valid': self.fitness.is_fully_valid(),
            'maintenance_urgency': self.maintenance.urgency.value,
            'branding_partner': self.branding.partner,
            'branding_priority': self.branding.priority.value,
            'revenue_risk': self.branding.revenue_penalty_risk.value,
            'exposure_deficit': self.branding.deficit_hours,
            'exposure_urgency': self.branding.exposure_urgency,
            'breach_severity': self.branding.breach_severity,
            'cleaning_priority': self.cleaning.priority.value,
            'shunting_complexity': self.stabling.calculate_shunting_complexity(),
            'category': self.category.value,
            'rejection_reasons': self.rejection_reasons,
            'utility_score': self.utility_score,
            'current_bid': self.current_bid
        }

@dataclass
class OptimizationWeights:
    """Weights for the utility function optimization - updated to match objective_function"""
    branding: float = 1.0           # FIXED: Matches objective_function
    branding_urgency: float = 2.0   # FIXED: Matches objective_function
    breach_penalty: float = 3.0     # FIXED: Matches objective_function
    mileage_balance: float = 0.5    # FIXED: Changed from mileage: -0.7 (positive is better)
    shunting_complexity: float = -1.0 # FIXED: Changed from shunting: -1.5
    maintenance_urgency: float = -1.0 # FIXED: Changed from maintenance: -1.2
    cleaning_efficiency: float = 0.8  # ADDED: Missing from original
    departure_priority: float = 1.5   # ADDED: Missing from original
    stabling_efficiency: float = 0.7  # ADDED: Missing from original
    constraints_penalty: float = -10.0 # ADDED: Missing from original
    
    def to_dict(self) -> Dict[str, float]:
        return {
            'branding': self.branding,
            'branding_urgency': self.branding_urgency,
            'breach_penalty': self.breach_penalty,
            'mileage_balance': self.mileage_balance,
            'shunting_complexity': self.shunting_complexity,
            'maintenance_urgency': self.maintenance_urgency,
            'cleaning_efficiency': self.cleaning_efficiency,
            'departure_priority': self.departure_priority,
            'stabling_efficiency': self.stabling_efficiency,
            'constraints_penalty': self.constraints_penalty
        }
    
    @classmethod
    def from_dict(cls, weights_dict: Dict[str, float]) -> 'OptimizationWeights':
        # Handle backward compatibility with old weight names
        compatible_dict = weights_dict.copy()
        if 'mileage' in compatible_dict:
            compatible_dict['mileage_balance'] = -compatible_dict.pop('mileage')  # Convert negative to positive
        if 'shunting' in compatible_dict:
            compatible_dict['shunting_complexity'] = compatible_dict.pop('shunting')
        if 'maintenance' in compatible_dict:
            compatible_dict['maintenance_urgency'] = compatible_dict.pop('maintenance')
        
        return cls(**compatible_dict)

@dataclass
class SystemState:
    """Global system state and configuration"""
    total_trains: int = 0
    trains_needed: int = 25
    available_cleaning_bays: int = 3
    available_cleaning_staff: int = 5
    optimization_weights: OptimizationWeights = field(default_factory=OptimizationWeights)
    categorization_results: Dict[TrainCategory, List[TrainState]] = field(default_factory=dict)
    final_schedule: List[TrainState] = field(default_factory=list)
    global_best_score: float = 0.0
    optimization_time_seconds: float = 0.0
    branding_analysis: Dict[str, Any] = field(default_factory=dict)  # New field for branding insights
    
    def get_category_counts(self) -> Dict[TrainCategory, int]:
        """Get count of trains in each category"""
        return {category: len(trains) for category, trains in self.categorization_results.items()}
    
    def get_eligible_trains(self) -> List[TrainState]:
        """Get all eligible trains"""
        return self.categorization_results.get(TrainCategory.ELIGIBLE, [])
    
    def get_branding_critical_trains(self) -> List[TrainState]:
        """Get all branding-critical trains"""
        return self.categorization_results.get(TrainCategory.BRANDING_CRITICAL, [])

@dataclass
class RLFeedback:
    """Reinforcement learning feedback data"""
    schedule_id: str
    execution_date: datetime
    actual_vs_planned: Dict[str, float]  # train_id: actual_utility
    issues_encountered: List[str]
    performance_score: float
    branding_performance: Dict[str, float] = field(default_factory=dict)  # New: branding-specific metrics
    suggested_weight_adjustments: Dict[str, float] = field(default_factory=dict)
    
    def calculate_reward(self) -> float:
        """Calculate reward signal for RL"""
        base_reward = self.performance_score
        
        # Add branding performance bonus
        branding_bonus = sum(self.branding_performance.values()) / max(1, len(self.branding_performance))
        base_reward += branding_bonus * 0.3  # 30% weighting for branding
        
        # Penalize for issues
        issue_penalty = len(self.issues_encountered) * 0.1
        reward = base_reward - issue_penalty
        
        return max(0, min(1, reward))  # Normalize to [0, 1]