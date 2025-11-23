from fastapi import APIRouter, HTTPException
import logging
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/feedback")
async def submit_feedback(feedback_data: Dict[str, Any]):
    """
    Submit feedback for reinforcement learning training
    """
    try:
        logger.info(f"Received feedback: {feedback_data}")
        
        # Validate required fields
        required_fields = ['schedule_id', 'execution_date', 'performance_score']
        for field in required_fields:
            if field not in feedback_data:
                raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
        
        # Store feedback for RL training (in production, this would go to a database)
        feedback = {
            'schedule_id': feedback_data['schedule_id'],
            'execution_date': feedback_data['execution_date'],
            'performance_score': feedback_data['performance_score'],
            'submission_time': datetime.now().isoformat(),
            'issues_encountered': feedback_data.get('issues_encountered', []),
            'actual_vs_planned': feedback_data.get('actual_vs_planned', {}),
            'branding_performance': feedback_data.get('branding_performance', {}),
            'stabling_efficiency': feedback_data.get('stabling_efficiency'),
            'suggested_weight_adjustments': feedback_data.get('suggested_weight_adjustments', {})
        }
        
        # TODO: Implement actual RL training logic here
        # For now, just log the feedback
        logger.info(f"Stored feedback for RL training: {feedback}")
        
        # Calculate reward signal (simple implementation)
        reward = _calculate_reward(feedback)
        logger.info(f"Calculated reward signal: {reward}")
        
        return {
            "success": True, 
            "message": "Feedback received successfully",
            "reward_signal": reward,
            "schedule_id": feedback_data['schedule_id']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing feedback: {e}")
        raise HTTPException(status_code=500, detail="Failed to process feedback")

def _calculate_reward(feedback: Dict[str, Any]) -> float:
    """
    Calculate reward signal for reinforcement learning
    """
    base_reward = feedback.get('performance_score', 0.5)
    
    # Penalize for issues
    issues_penalty = len(feedback.get('issues_encountered', [])) * 0.1
    
    # Bonus for good branding performance
    branding_bonus = 0.0
    branding_performance = feedback.get('branding_performance', {})
    if branding_performance:
        avg_branding = sum(branding_performance.values()) / len(branding_performance)
        branding_bonus = avg_branding * 0.2
    
    # Bonus for stabling efficiency
    stabling_bonus = feedback.get('stabling_efficiency', 0.5) * 0.3
    
    reward = base_reward - issues_penalty + branding_bonus + stabling_bonus
    
    # Normalize to 0-1 range
    return max(0.0, min(1.0, reward))