from typing import Dict, Any
import numpy as np
import logging
import pandas as pd
from datetime import datetime

logger = logging.getLogger(__name__)

class TrainAgent:
    """
    An intelligent agent representing a single eligible train.
    It participates in the swarm optimization to bid for a spot.
    """
    agent_id_counter = 0  # Class variable to assign unique IDs

    def __init__(self, train_data: Dict[str, Any], weights: Dict[str, float]):
        self.unique_id = TrainAgent.agent_id_counter
        TrainAgent.agent_id_counter += 1
            
        # Initialize assignment attributes FIRST
        self.assigned_bay = None
        self.assigned_position = None
        self.is_assigned = False
        self.shunting_complexity = 0.0  # Initialize with default
         
        self.train_id = train_data.get('train_id', 'N/A')
        self.original_data = train_data  # Keep a reference to all original data
            
        # Initialize cleaning attributes with safe defaults
        self.cleaning_done = False
        self.cleaning_type = 'routine'
            
        # Extract and calculate key numerical metrics for optimization
        self._extract_branding_metrics(train_data)
        self._extract_maintenance_metrics(train_data)
        self._extract_operational_metrics(train_data)
        self._extract_stabling_metrics(train_data)  # This will update shunting_complexity
            
        # PSO State - The agent's "bid" is its position
        self.position = np.random.uniform(0.5, 1.0)  # Start with a random bid between 0.5 and 1.0
        self.velocity = 0.0
        self.best_personal_position = self.position
        self.best_personal_score = -np.inf  # Negative infinity
            
        # Weights for utility calculation (passed from the model/LLM)
        self.weights = weights

    def _extract_branding_metrics(self, train_data: Dict[str, Any]):
        """Extract and calculate branding-related metrics"""
        # Branding partner presence
        self.has_branding = bool(train_data.get('brand_partner')) and not pd.isna(train_data.get('brand_partner'))
        
        # Branding priority (converted to numerical)
        priority_str = train_data.get('branding_priority', '')
        priority_map = {'high': 3, 'medium': 2, 'low': 1}
        self.branding_priority = priority_map.get(str(priority_str).lower().strip(), 0) if priority_str else 0
        
        # Revenue risk (converted to numerical)
        risk_str = train_data.get('revenue_penalty_risk', '')
        risk_map = {'high': 3, 'medium': 2, 'low': 1}
        self.revenue_risk = risk_map.get(str(risk_str).lower().strip(), 0) if risk_str else 0
        
        # Exposure metrics
        self.daily_min_exposure = float(train_data.get('daily_min_exposure_hours', 0)) or 0
        self.served_today = float(train_data.get('served_today_hours', 0)) or 0
        self.exposure_deficit = max(0, self.daily_min_exposure - self.served_today)
        
        # Time urgency (hours remaining in day)
        current_hour = datetime.now().hour
        self.hours_remaining = max(0, 24 - current_hour)
        self.exposure_urgency = self.exposure_deficit / max(1, self.hours_remaining)
        
        # Contract status
        self._calculate_contract_status(train_data)

    def _calculate_contract_status(self, train_data: Dict[str, Any]):
        """Calculate contract status and breach severity"""
        self.contract_active = False
        self.contract_breached = False
        self.breach_severity = 0
        
        if not self.has_branding:
            return
            
        try:
            today = datetime.now().date()
            contract_start = train_data.get('contract_start')
            contract_end = train_data.get('contract_end')
            
            # Parse dates if they are strings
            if contract_start and isinstance(contract_start, str):
                contract_start = datetime.strptime(contract_start, '%d-%m-%Y').date()
            if contract_end and isinstance(contract_end, str):
                contract_end = datetime.strptime(contract_end, '%d-%m-%Y').date()
            
            # Check if contract is active
            if contract_start and hasattr(contract_start, 'date'):
                contract_start = contract_start.date()
            if contract_end and hasattr(contract_end, 'date'):
                contract_end = contract_end.date()
                
            if contract_start and contract_start > today:
                return  # Contract hasn't started
            if contract_end and contract_end < today:
                return  # Contract expired
                
            self.contract_active = True
            
            # Check for breach
            if self.served_today < self.daily_min_exposure:
                self.contract_breached = True
                self.breach_severity = self.revenue_risk * self.exposure_urgency
                
        except (ValueError, TypeError) as e:
            logger.warning(f"Error parsing contract dates for train {self.train_id}: {e}")

    def _extract_maintenance_metrics(self, train_data: Dict[str, Any]):
        """Extract maintenance-related metrics"""
        self.brake_health = float(train_data.get('brake_pad_health_pct', 100)) or 100
        self.bogie_wear = float(train_data.get('bogie_wear_pct', 0)) or 0
        self.open_work_orders = int(train_data.get('open_work_orders', 0)) or 0
        self.critical_issue = bool(train_data.get('critical_open_issue', False))
        self.maintenance_urgency = self._calculate_maintenance_urgency()
        
        # Calculate maintenance urgency score
        maintenance_score = 0
        if self.brake_health < 30:
            maintenance_score += 2
        elif self.brake_health < 50:
            maintenance_score += 1
            
        if self.bogie_wear > 70:
            maintenance_score += 2
        elif self.bogie_wear > 50:
            maintenance_score += 1
            
        if self.open_work_orders > 2:
            maintenance_score += 1
        elif self.open_work_orders > 0:
            maintenance_score += 0.5
            
        self.maintenance_urgency = min(5.0, maintenance_score)  # Cap at 5.0

    def _extract_operational_metrics(self, train_data: Dict[str, Any]):
        """Extract operational metrics"""
        self.mileage = float(train_data.get('mileage', 0)) or 0
        
        # Certificates
        self.rolling_stock_valid = bool(train_data.get('rolling_stock_valid', True))
        self.signalling_valid = bool(train_data.get('signalling_valid', True))
        self.telecom_valid = bool(train_data.get('telecom_valid', True))
        
    def _extract_stabling_metrics(self, train_data: Dict[str, Any]):
        """Extract stabling-related metrics"""
        self.shunting_required_minutes = float(train_data.get('shunting_required_minutes', 0)) or 0
        self.max_shunt_minutes = float(train_data.get('max_shunt_minutes', 60)) or 60  # Default 60 minutes
        
        # Calculate shunting complexity
        self.shunting_complexity = self._calculate_shunting_complexity()
        
        # Extract time metrics for departure urgency
        earliest_ready_time = train_data.get('earliest_ready_time')
        target_departure_time = train_data.get('target_departure_time')
        self.departure_urgency = self._calculate_departure_urgency(earliest_ready_time, target_departure_time)

    def _extract_operational_metrics(self, train_data: Dict[str, Any]):
        """Extract operational metrics"""
        self.mileage = float(train_data.get('mileage', 0)) or 0
        
        # Certificates
        self.rolling_stock_valid = bool(train_data.get('rolling_stock_valid', True))
        self.signalling_valid = bool(train_data.get('signalling_valid', True))
        self.telecom_valid = bool(train_data.get('telecom_valid', True))
        
        # Extract cleaning status with safe defaults
        self.cleaning_done = bool(train_data.get('cleaning_done', False))
        self.cleaning_type = str(train_data.get('cleaning_type', 'routine')).lower()
        
        # Ensure cleaning_type is one of the expected values
        valid_cleaning_types = ['routine', 'quick', 'deep-clean', 'deep_clean', 'deep']
        if self.cleaning_type not in valid_cleaning_types:
            self.cleaning_type = 'routine'
        
    def _calculate_shunting_complexity(self) -> float:
        """Calculate shunting complexity score (0-1 scale) matching objective_function.py"""
        complexity = self.shunting_required_minutes
        max_complexity = self.max_shunt_minutes
        
        if max_complexity <= 0:
            return 0.0
            
        # Normalize complexity (0-1 scale) - same as objective_function.py
        normalized = complexity / max_complexity
        return min(1.0, normalized)

    def _calculate_departure_urgency(self, ready_time, depart_time):
        """Calculate departure timeliness score (0-1 scale) matching objective_function.py"""
        if not ready_time or not depart_time:
            return 0.5  # Default medium priority
        
        try:
            # Parse times (simplified - same as objective_function.py)
            if isinstance(ready_time, str):
                ready_hour = int(ready_time.split('T')[1].split(':')[0])
            else:
                ready_hour = ready_time.hour if hasattr(ready_time, 'hour') else 0
                
            if isinstance(depart_time, str):
                target_hour = int(depart_time.split('T')[1].split(':')[0])
            else:
                target_hour = depart_time.hour if hasattr(depart_time, 'hour') else 0
                
            # Score based on proximity to target time (0-1 scale)
            time_diff = abs(ready_hour - target_hour)
            score = max(0.0, 1.0 - (time_diff / 12.0))  # 0-1 scale
            return score
            
        except (ValueError, TypeError, AttributeError, IndexError) as e:
            logger.warning(f"Error parsing time data for train {self.train_id}: {e}")
            return 0.5

        
    def compute_utility(self) -> float:
        """
        Calculates how beneficial it is to choose this train,
        based on its current state and position (bid).
        """
        # If not assigned, utility should be very low
        if not self.is_assigned:
            return -10.0  # Strong penalty for unassigned trains
        
        utility = 0.0
        
        # BRANDING UTILITY (Positive - we want to maximize this)
        if self.contract_active:
            # Base utility for having an active contract
            utility += self.weights.get('branding', 1.0) * self.branding_priority
            
            # Urgency bonus for exposure deficit
            utility += self.weights.get('branding_urgency', 2.0) * self.exposure_urgency
            
            # High penalty for active breaches
            if self.contract_breached:
                utility += self.weights.get('breach_penalty', 3.0) * self.breach_severity
        
        # STABLING AND OPERATIONAL UTILITY 
        # FIXED: Use correct weight names that match objective_function.py
        utility += self.weights.get('shunting_complexity', -1.0) * self.shunting_complexity
        utility += self.weights.get('departure_priority', 1.5) * self.departure_urgency

        # MAINTENANCE UTILITY (Negative - we want to minimize this)
        utility += self.weights.get('maintenance_urgency', -1.0) * self.maintenance_urgency
        
        # MILEAGE UTILITY (Positive - inverted mileage is better)
        # FIXED: Use inverted mileage calculation like objective_function.py
        if self.mileage <= 0:
            inverted_mileage = 1.0
        else:
            import math
            inverted_mileage = 1.0 / (1.0 + math.log1p(self.mileage) / 10.0)
            inverted_mileage = max(0.1, inverted_mileage)
        
        utility += self.weights.get('mileage_balance', 0.5) * inverted_mileage
        
        # CLEANING EFFICIENCY BONUS (if applicable)
        cleaning_done = getattr(self, 'cleaning_done', False)
        if cleaning_done:
            utility += self.weights.get('cleaning_efficiency', 0.8) * 1.0
        
        # Scale by the agent's current bid (position)
        total_utility = utility * self.position
        return total_utility    
    

    def update_velocity_and_position(self, global_best_position: float, inertia: float = 0.8, cognitive_coeff: float = 1.5, social_coeff: float = 1.5):
        """Updates the agent's velocity and position based on PSO rules."""
        r1, r2 = np.random.random(), np.random.random()
        
        # PSO Velocity Update Formula
        cognitive_component = cognitive_coeff * r1 * (self.best_personal_position - self.position)
        social_component = social_coeff * r2 * (global_best_position - self.position)
        
        self.velocity = (inertia * self.velocity) + cognitive_component + social_component
        # Update the position (the bid)
        self.position += self.velocity
        # Optional: Keep the bid within a reasonable range [0.1, 2.0]
        self.position = np.clip(self.position, 0.1, 2.0)

    def update_personal_best(self):
        """Updates the agent's memory of its best personal performance."""
        current_score = self.compute_utility()
        if current_score > self.best_personal_score:
            self.best_personal_score = current_score
            self.best_personal_position = self.position
            
    def _calculate_maintenance_urgency(self) -> float:
        """Calculate maintenance urgency score matching objective_function.py"""
        urgency = 0.0
        
        # Brake health
        if self.brake_health < 30:
            urgency += 3.0
        elif self.brake_health < 50:
            urgency += 1.5
        elif self.brake_health < 70:
            urgency += 0.5
            
        # Bogie wear
        if self.bogie_wear > 70:
            urgency += 3.0
        elif self.bogie_wear > 50:
            urgency += 1.5
        elif self.bogie_wear > 30:
            urgency += 0.5
            
        # Open work orders
        urgency += min(3.0, self.open_work_orders * 0.5)
        
        # Critical issues
        if self.critical_issue:
            urgency += 5.0
            
        return min(10.0, urgency)  # Cap at 10.0 like objective_function.py
            
    def assign_to_bay(self, bay_id: str, position: str):
        """Assign this train to a specific stabling bay and position"""
        self.assigned_bay = bay_id
        self.assigned_position = position
        self.is_assigned = True
        
        # Also update the original data dict if it exists
        if hasattr(self, 'original_data') and isinstance(self.original_data, dict):
            self.original_data['assigned_bay'] = bay_id
            self.original_data['assigned_position'] = position
            self.original_data['is_assigned'] = True

    def reset_assignment(self):
        """Reset assignment (for re-optimization)"""
        self.assigned_bay = None
        self.assigned_position = None
        self.is_assigned = False
        
        # Also update the original data dict if it exists
        if hasattr(self, 'original_data') and isinstance(self.original_data, dict):
            self.original_data['assigned_bay'] = None
            self.original_data['assigned_position'] = None
            self.original_data['is_assigned'] = False

    def step(self):
        """
        Empty step method to maintain compatibility with Mesa framework.
        The actual PSO optimization is handled by the PSOOptimizer.
        """
        # This method is kept for Mesa compatibility but does nothing
        # The real optimization happens in the PSOOptimizer
        pass