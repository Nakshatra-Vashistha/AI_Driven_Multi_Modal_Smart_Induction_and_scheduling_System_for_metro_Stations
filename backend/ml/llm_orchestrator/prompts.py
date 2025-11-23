# File: ml/llm_orchestrator/prompts.py
import json
from typing import List, Dict, Any
from datetime import datetime

class PromptTemplates:
    
    @staticmethod
    def get_strategy_directive_prompt(eligible_trains: List[Dict[str, Any]], constraints: Dict[str, Any] = None) -> str:
        """
        Generates a prompt for the LLM to act as the Master Orchestrator and create a strategic directive.
        """
        branding_trains = [t for t in eligible_trains if t.get('brand_partner')]
        critical_branding = [t for t in eligible_trains if t.get('revenue_risk', 0) >= 2 and t.get('exposure_needed', 0) > 0]
        
        constraints_text = ""
        if constraints:
            constraints_text = f"\nAdditional Constraints: {json.dumps(constraints, indent=2)}"
        
        branding_analysis = ""
        if branding_trains:
            partners = set(t.get('brand_partner') for t in branding_trains)
            branding_analysis = f"""
**Branding Situation:**
- Trains with active branding contracts: {len(branding_trains)}
- Brand partners: {', '.join(partners)}
- Critical branding issues: {len(critical_branding)} trains with high revenue risk
"""
            
        prompt = f"""You are the Master Orchestrator for Kochi Metro's nightly train induction scheduling.
Your goal is to create a high-level strategy for an AI swarm that will select the optimal 25 trains from {len(eligible_trains)} eligible candidates.

**Current Context:**
- Total Eligible Trains: {len(eligible_trains)}
- Trains to Select: 25
- Key Decision Factors: Branding Exposure, Contract Obligations, Revenue Risk, Mileage Balancing, Shunting Complexity, Maintenance Urgency
{branding_analysis}{constraints_text}

**Your Task:**
Generate a concise strategic directive as a JSON object. This JSON will configure the AI swarm's optimization weights.

**Output Requirements:**
1. Respond with ONLY a valid JSON object.
2. Keys: "branding", "branding_urgency", "breach_penalty", "mileage", "shunting", "maintenance".
3. Assign a weight between -3.0 and 3.0 for each key.

**Example Output:**
{{
  "branding": 1.2,
  "branding_urgency": 2.5,
  "breach_penalty": 3.0,
  "mileage": -0.7,
  "shunting": -1.5,
  "maintenance": -1.2
}}

⚠️ IMPORTANT: Also provide a short Malayalam explanation of the strategy after the JSON, separated by two newlines.
"""
        return prompt

    @staticmethod
    def get_explanation_prompt(final_schedule: List[Any], eligible_trains: List[Dict[str, Any]]) -> str:
        """
        Generates a prompt for the LLM to evaluate optimization performance.
        """
        optimization_metrics = {
            "total_trains_scheduled": len(final_schedule),
            "average_utility_score": 0,
            "total_shunting_complexity": 0,
            "branding_contracts_fulfilled": 0,
            "early_departures_optimized": 0
        }
        
        utility_scores, branding_count, early_departures = [], 0, 0
        for agent in final_schedule:
            utility = agent.compute_utility() if hasattr(agent, 'compute_utility') else 0
            utility_scores.append(utility)
            train_data = agent.original_data if hasattr(agent, 'original_data') else {}
            if train_data.get('brand_partner'):
                branding_count += 1
            depart_time = getattr(agent, 'depart_time', None) or train_data.get('target_departure_time')
            if depart_time and hasattr(depart_time, 'hour') and depart_time.hour < 8:
                early_departures += 1
        
        if utility_scores:
            optimization_metrics['average_utility_score'] = round(sum(utility_scores) / len(utility_scores), 2)
        optimization_metrics['branding_contracts_fulfilled'] = branding_count
        optimization_metrics['early_departures_optimized'] = early_departures
        
        if hasattr(final_schedule[0], 'shunting_complexity'):
            total_complexity = sum(agent.shunting_complexity for agent in final_schedule)
            optimization_metrics['total_shunting_complexity'] = round(total_complexity, 2)
        
        prompt = f"""## OPTIMIZATION PERFORMANCE EVALUATION

**AI Swarm Optimization Results:**
{json.dumps(optimization_metrics, indent=2)}

**Dataset Context:**
- Total eligible trains available: {len(eligible_trains)}
- Target trains needed: {len(final_schedule)}

**Your Task:**
1. PERFORMANCE_SCORE: rate 1–10
2. Key Strengths
3. Improvement Areas
4. Constraint Impact
5. Next Steps

⚠️ Response must include:
- English analysis first
- Then the same explanation in Malayalam, separated by two newlines.

**Response:**
"""
        return prompt

    @staticmethod
    def get_branding_analysis_prompt(eligible_trains: List[Dict[str, Any]]) -> str:
        branding_trains = [t for t in eligible_trains if t.get('brand_partner')]
        if not branding_trains:
            return ""
            
        branding_summary = []
        for train in branding_trains[:10]:
            branding_summary.append({
                "train_id": train.get('train_id'),
                "partner": train.get('brand_partner'),
                "priority": train.get('branding_priority'),
                "risk": train.get('revenue_penalty_risk'),
                "exposure_needed": train.get('exposure_needed', 0),
                "served_today": train.get('served_today_hours', 0)
            })
        
        prompt = f"""**Branding Contract Analysis:**
{json.dumps(branding_summary, indent=2)}

Analyze exposure deficits and high-risk contracts.

⚠️ Provide output in English, then Malayalam translation after two newlines.
"""
        return prompt
    
    @staticmethod
    def get_stabling_instructions_prompt(final_schedule: List[Any]) -> str:
        train_details = []
        for agent in final_schedule:
            train_id = getattr(agent, 'train_id', 'unknown')
            position = getattr(agent, 'stabling_position', 'unknown')
            bay = getattr(agent, 'stabling_bay', 'TBD')
            depart_time = getattr(agent, 'depart_time', None)
            if depart_time and hasattr(depart_time, 'strftime'):
                depart_str = depart_time.strftime('%H:%M')
            else:
                depart_str = "Unknown"
            train_details.append({
                'train_id': train_id,
                'position': position,
                'bay': bay,
                'departure': depart_str
            })
        
        head_trains = [t for t in train_details if t['position'] == 'head']
        middle_trains = [t for t in train_details if t['position'] == 'middle']
        tail_trains = [t for t in train_details if t['position'] == 'tail']
        
        prompt = f"""**🎯 STABLING INSTRUCTIONS FOR NIGHT TEAM - KOCHI METRO**

**SELECTED TRAINS: {len(final_schedule)} trains**

**REAL TRAIN DATA FOR POSITIONING:**
HEAD POSITIONS:
{json.dumps(head_trains, indent=2)}

MIDDLE POSITIONS:
{json.dumps(middle_trains, indent=2)}

TAIL POSITIONS:
{json.dumps(tail_trains, indent=2)}

**Your Task:** Give actionable stabling instructions for the night team.

⚠️ Provide instructions in English, then Malayalam translation after two newlines.
"""
        return prompt

    @staticmethod
    def get_stabling_analysis_prompt(final_schedule: List[Any]) -> str:
        bay_assignments, total_complexity = {}, 0
        position_stats = {"head": 0, "middle": 0, "tail": 0}
        
        for agent in final_schedule:
            bay = getattr(agent, 'stabling_bay', 'unknown')
            position = getattr(agent, 'stabling_position', 'head')
            complexity = getattr(agent, 'shunting_complexity', 0)
            if bay not in bay_assignments:
                bay_assignments[bay] = []
            bay_assignments[bay].append({
                "train_id": agent.train_id,
                "position": position,
                "complexity": round(complexity, 2),
                "departure_time": getattr(agent, 'depart_time', None)
            })
            total_complexity += complexity
            position_stats[position] = position_stats.get(position, 0) + 1
        
        stabling_metrics = {
            "total_shunting_complexity": round(total_complexity, 2),
            "average_complexity_per_train": round(total_complexity / len(final_schedule), 2) if final_schedule else 0,
            "position_distribution": position_stats,
            "head_position_ratio": round(position_stats.get('head', 0) / len(final_schedule), 2) if final_schedule else 0
        }
        
        prompt = f"""## STABLING GEOMETRY OPTIMIZATION ANALYSIS

**Stabling Metrics:**
{json.dumps(stabling_metrics, indent=2)}

**Bay Assignments:**
{json.dumps(bay_assignments, indent=2)}

**Your Task:*
Give technical analysis (efficiency score, readiness, recommendations).

⚠️ Provide analysis in English, then Malayalam translation after two newlines.
"""
        return prompt
