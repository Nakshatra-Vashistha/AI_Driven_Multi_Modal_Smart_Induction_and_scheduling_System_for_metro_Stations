# File: app/api/endpoints/simulate.py
from fastapi import APIRouter, HTTPException, BackgroundTasks
import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import time

from core.preprocessing.data_ingestor import DataIngestor
from core.preprocessing.rule_filter import RuleBasedFilter
from core.models.swarm_model import RailSyncSwarmModel
from ml.llm_orchestrator.local_llm_client import LocalLLMClient
from ml.llm_orchestrator.prompts import PromptTemplates
from core.schemas.pydantic_models import ScheduleRequest, ScheduleResponse, TrainStatus

logger = logging.getLogger(__name__)
router = APIRouter()

# Timeout configuration for simulation
SIMULATION_TIMEOUT = 90  # 1.5 minutes timeout for simulations

class ScenarioSimulator:
    """Handles 'what-if' scenario simulations for train scheduling"""
    
    def __init__(self):
        self.scenario_cache = {}
        self.max_cache_size = 10
        
    async def run_scenario(self, scenario_config: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single simulation scenario"""
        try:
            # Generate unique scenario ID
            scenario_id = self._generate_scenario_id(scenario_config)
            
            # Check cache first
            if scenario_id in self.scenario_cache:
                logger.info(f"Returning cached scenario: {scenario_id}")
                return self.scenario_cache[scenario_id]
            
            # Run the simulation with timeout
            result = await asyncio.wait_for(
                self._execute_scenario(scenario_config),
                timeout=SIMULATION_TIMEOUT
            )
            
            # Cache the result
            self._add_to_cache(scenario_id, result)
            
            return result
            
        except asyncio.TimeoutError:
            logger.error(f"Scenario simulation timed out after {SIMULATION_TIMEOUT} seconds")
            raise HTTPException(status_code=504, detail="Scenario simulation timed out")
        except Exception as e:
            logger.error(f"Scenario simulation failed: {e}")
            raise HTTPException(status_code=500, detail=f"Scenario simulation failed: {str(e)}")
    
    async def _execute_scenario(self, scenario_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single simulation scenario"""
        start_time = time.time()
        
        # Extract scenario parameters
        base_date = scenario_config.get('base_date', datetime.now().strftime('%Y-%m-%d'))
        modifications = scenario_config.get('modifications', {})
        constraints = scenario_config.get('constraints', {})
        
        # Load base data
        ingestor = DataIngestor(scenario_config.get('data_file_path', 'data/train_data.csv'))
        base_data = ingestor.fetch_raw_data(base_date)
        
        if not base_data:
            raise HTTPException(status_code=404, detail=f"No data available for date: {base_date}")
        
        # Apply modifications to create scenario data
        scenario_data = self._apply_modifications(base_data, modifications)
        
        # Categorize trains for scenario
        categorized_trains = RuleBasedFilter.categorize_trains(
            scenario_data,
            available_cleaning_bays=constraints.get('available_cleaning_bays', 2),
            available_cleaning_staff=constraints.get('available_cleaning_staff', 3)
        )
        
        eligible_trains = categorized_trains['eligible']
        trains_needed = constraints.get('trains_needed', min(8, len(eligible_trains)))
        
        # Run optimization for scenario
        model = RailSyncSwarmModel(
            eligible_trains,
            num_trains_to_select=trains_needed,
            weights=scenario_config.get('weights', {})
        )
        
        final_schedule, best_score = model.run_optimization(
            max_steps=scenario_config.get('optimization_steps', 50)
        )
        
        # Generate scenario analysis
        analysis = self._analyze_scenario(
            base_data, scenario_data, final_schedule, best_score, modifications
        )
        
        process_time = time.time() - start_time
        
        return {
            "scenario_id": self._generate_scenario_id(scenario_config),
            "success": True,
            "processing_time": round(process_time, 2),
            "optimization_score": round(best_score, 3),
            "schedule_quality": self._calculate_schedule_quality(final_schedule),
            "comparison_metrics": analysis,
            "recommendations": self._generate_recommendations(analysis),
            "schedule_summary": self._generate_schedule_summary(final_schedule),
            "constraint_analysis": self._analyze_constraints(final_schedule, constraints)
        }
    
    def _apply_modifications(self, base_data: List[Dict], modifications: Dict) -> List[Dict]:
        """Apply modifications to create scenario data"""
        scenario_data = base_data.copy()
        
        # Apply train modifications
        for train_mod in modifications.get('train_modifications', []):
            train_id = train_mod.get('train_id')
            for train in scenario_data:
                if train.get('train_id') == train_id:
                    train.update(train_mod.get('changes', {}))
                    break
        
        # Add/remove trains
        for new_train in modifications.get('add_trains', []):
            scenario_data.append(new_train)
        
        for train_id in modifications.get('remove_trains', []):
            scenario_data = [t for t in scenario_data if t.get('train_id') != train_id]
        
        # Modify constraints globally
        for constraint_key, constraint_value in modifications.get('constraint_changes', {}).items():
            for train in scenario_data:
                if constraint_key in train:
                    train[constraint_key] = constraint_value
        
        return scenario_data
    
    def _analyze_scenario(self, base_data, scenario_data, final_schedule, score, modifications) -> Dict:
        """Analyze the scenario results compared to baseline"""
        baseline_model = RailSyncSwarmModel(
            [t for t in base_data if t.get('operational_status') == 'available'],
            num_trains_to_select=min(8, len([t for t in base_data if t.get('operational_status') == 'available']))
        )
        
        baseline_schedule, baseline_score = baseline_model.run_optimization(max_steps=30)
        
        return {
            "score_difference": round(score - baseline_score, 3),
            "schedule_changes": self._compare_schedules(baseline_schedule, final_schedule),
            "resource_utilization": self._calculate_utilization(final_schedule),
            "impact_analysis": self._calculate_impact(modifications, score, baseline_score),
            "sensitivity": self._calculate_sensitivity(modifications, score)
        }
    
    def _compare_schedules(self, baseline: List, scenario: List) -> Dict:
        """Compare two schedules and identify changes"""
        baseline_ids = {getattr(t, 'train_id', t.get('train_id')) for t in baseline}
        scenario_ids = {getattr(t, 'train_id', t.get('train_id')) for t in scenario}
        
        return {
            "added_trains": list(scenario_ids - baseline_ids),
            "removed_trains": list(baseline_ids - scenario_ids),
            "common_trains": list(baseline_ids & scenario_ids),
            "change_percentage": len(scenario_ids ^ baseline_ids) / max(len(baseline_ids), 1) * 100
        }
    
    def _calculate_schedule_quality(self, schedule: List) -> float:
        """Calculate overall schedule quality metric"""
        if not schedule:
            return 0.0
        
        quality_metrics = []
        
        for train in schedule:
            # Calculate individual train quality
            train_quality = 0.5  # Base quality
            
            # Add bonuses for good attributes
            if getattr(train, 'branding_priority', train.get('branding_priority', 0)) > 0:
                train_quality += 0.2
            
            if getattr(train, 'maintenance_urgency', train.get('maintenance_urgency', 10)) < 5:
                train_quality += 0.1
            
            # Penalize for complexity
            complexity = getattr(train, 'shunting_complexity', train.get('shunting_complexity', 0))
            train_quality -= complexity * 0.1
            
            quality_metrics.append(max(0.1, min(1.0, train_quality)))
        
        return round(sum(quality_metrics) / len(quality_metrics), 3)
    
    def _generate_recommendations(self, analysis: Dict) -> List[str]:
        """Generate actionable recommendations from scenario analysis"""
        recommendations = []
        
        if analysis["score_difference"] > 0.1:
            recommendations.append("Scenario shows significant improvement over baseline - consider implementing changes")
        elif analysis["score_difference"] < -0.1:
            recommendations.append("Scenario performs worse than baseline - avoid these changes")
        
        if analysis["schedule_changes"]["change_percentage"] > 50:
            recommendations.append("High schedule volatility detected - ensure operational stability")
        
        if analysis["resource_utilization"].get("overutilization", False):
            recommendations.append("Resource constraints detected - consider increasing capacity or optimizing usage")
        
        return recommendations
    
    def _generate_schedule_summary(self, schedule: List) -> Dict:
        """Generate summary of the resulting schedule"""
        summary = {
            "total_trains": len(schedule),
            "branding_trains": 0,
            "maintenance_required": 0,
            "cleaning_required": 0,
            "average_utility": 0.0,
            "priority_distribution": {"high": 0, "medium": 0, "low": 0}
        }
        
        if not schedule:
            return summary
        
        total_utility = 0
        for train in schedule:
            # Count branding trains
            if getattr(train, 'brand_partner', train.get('brand_partner')):
                summary["branding_trains"] += 1
            
            # Count maintenance needs
            if getattr(train, 'maintenance_required', train.get('maintenance_required', False)):
                summary["maintenance_required"] += 1
            
            # Count cleaning needs
            if not getattr(train, 'cleaning_done', train.get('cleaning_done', True)):
                summary["cleaning_required"] += 1
            
            # Track priority distribution
            priority = getattr(train, 'branding_priority', train.get('branding_priority', 'low'))
            if priority in summary["priority_distribution"]:
                summary["priority_distribution"][priority] += 1
            
            # Accumulate utility
            total_utility += getattr(train, 'compute_utility', lambda: 0.5)()
        
        summary["average_utility"] = round(total_utility / len(schedule), 3)
        
        return summary
    
    def _analyze_constraints(self, schedule: List, constraints: Dict) -> Dict:
        """Analyze constraint satisfaction"""
        analysis = {
            "satisfied": True,
            "violations": [],
            "utilization": {}
        }
        
        # Check stabling capacity
        stabling_capacity = constraints.get('available_stabling_bays', 10)
        if len(schedule) > stabling_capacity:
            analysis["satisfied"] = False
            analysis["violations"].append({
                "constraint": "stabling_capacity",
                "limit": stabling_capacity,
                "actual": len(schedule),
                "overflow": len(schedule) - stabling_capacity
            })
        
        analysis["utilization"]["stabling"] = round(len(schedule) / stabling_capacity, 2)
        
        # Check cleaning capacity
        cleaning_capacity = constraints.get('available_cleaning_bays', 2) * constraints.get('available_cleaning_staff', 3)
        cleaning_needed = sum(1 for t in schedule if not getattr(t, 'cleaning_done', True))
        
        if cleaning_needed > cleaning_capacity:
            analysis["satisfied"] = False
            analysis["violations"].append({
                "constraint": "cleaning_capacity",
                "limit": cleaning_capacity,
                "actual": cleaning_needed,
                "overflow": cleaning_needed - cleaning_capacity
            })
        
        analysis["utilization"]["cleaning"] = round(cleaning_needed / cleaning_capacity, 2)
        
        return analysis
    
    def _calculate_utilization(self, schedule: List) -> Dict:
        """Calculate resource utilization metrics"""
        return {
            "train_utilization": len(schedule) / max(1, len([t for t in schedule if t.get('operational_status') == 'available'])),
            "branding_utilization": sum(1 for t in schedule if t.get('brand_partner')) / max(1, len(schedule)),
            "maintenance_load": sum(1 for t in schedule if t.get('maintenance_required', False)) / max(1, len(schedule))
        }
    
    def _calculate_impact(self, modifications: Dict, scenario_score: float, baseline_score: float) -> Dict:
        """Calculate impact of modifications"""
        impact = (scenario_score - baseline_score) / max(baseline_score, 0.1)
        
        return {
            "absolute_impact": round(scenario_score - baseline_score, 3),
            "relative_impact": round(impact * 100, 1),
            "significance": "high" if abs(impact) > 0.2 else "medium" if abs(impact) > 0.1 else "low"
        }
    
    def _calculate_sensitivity(self, modifications: Dict, score: float) -> Dict:
        """Calculate sensitivity to different modification types"""
        sensitivity = {}
        
        if modifications.get('train_modifications'):
            sensitivity['train_changes'] = "high" if len(modifications['train_modifications']) > 3 else "medium"
        
        if modifications.get('add_trains') or modifications.get('remove_trains'):
            net_change = len(modifications.get('add_trains', [])) - len(modifications.get('remove_trains', []))
            sensitivity['fleet_size'] = "high" if abs(net_change) > 2 else "medium"
        
        return sensitivity
    
    def _generate_scenario_id(self, config: Dict) -> str:
        """Generate unique ID for scenario based on configuration"""
        import hashlib
        config_str = json.dumps(config, sort_keys=True)
        return hashlib.md5(config_str.encode()).hexdigest()[:8]
    
    def _add_to_cache(self, scenario_id: str, result: Dict):
        """Add result to cache with LRU eviction"""
        if len(self.scenario_cache) >= self.max_cache_size:
            # Remove oldest entry
            oldest_key = next(iter(self.scenario_cache))
            del self.scenario_cache[oldest_key]
        
        self.scenario_cache[scenario_id] = result

# Global simulator instance
simulator = ScenarioSimulator()

@router.post("/simulate")
async def run_simulation(scenario_config: Dict[str, Any]):
    """
    Run a 'what-if' scenario simulation with modified parameters
    """
    try:
        logger.info("Received simulation request")
        
        # Validate required fields
        if 'base_date' not in scenario_config:
            raise HTTPException(status_code=400, detail="Missing required field: base_date")
        
        # Run the simulation
        result = await simulator.run_scenario(scenario_config)
        
        return {
            "success": True,
            "scenario_id": result["scenario_id"],
            "results": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Simulation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")

@router.get("/simulate/{scenario_id}")
async def get_simulation_result(scenario_id: str):
    """Get cached simulation results"""
    if scenario_id in simulator.scenario_cache:
        return {
            "success": True,
            "scenario_id": scenario_id,
            "results": simulator.scenario_cache[scenario_id]
        }
    else:
        raise HTTPException(status_code=404, detail="Scenario not found in cache")

@router.get("/simulate/cache/clear")
async def clear_simulation_cache():
    """Clear the simulation cache"""
    simulator.scenario_cache.clear()
    return {"success": True, "message": "Simulation cache cleared"}

@router.get("/simulate/cache/stats")
async def get_cache_stats():
    """Get simulation cache statistics"""
    return {
        "success": True,
        "cache_size": len(simulator.scenario_cache),
        "max_cache_size": simulator.max_cache_size,
        "scenario_ids": list(simulator.scenario_cache.keys())
    }