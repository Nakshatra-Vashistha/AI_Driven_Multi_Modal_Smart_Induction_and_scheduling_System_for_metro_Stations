from typing import Dict

def __init__(self, weights: Dict[str, float]):
    self.weights = weights
    self.default_weights = {
        'branding': 1.0,
        'branding_urgency': 2.0,
        'breach_penalty': 3.0,
        'mileage_balance': 0.5,
        'shunting_complexity': -1.0,
        'maintenance_urgency': -1.0,
        'cleaning_efficiency': 0.8,
        'departure_priority': 1.5,
        'stabling_efficiency': 0.7,
        'constraints_penalty': -10.0
    }
    # Use provided weights or defaults with safe merging
    self.optimization_weights = {**self.default_weights, **(weights or {})}
    
    logger.info(f"Objective function initialized with weights: {self.optimization_weights}")