from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
import logging
import json
from typing import Dict, Any, List, Optional
import asyncio
from contextlib import asynccontextmanager
# Add these imports at the top of the file (with other imports)
from datetime import datetime, timedelta
from fastapi import status
from typing import Union, Any
from redis import Redis
from app.api.dependencies import get_redis_client


# Import your core components
from core.preprocessing.data_ingestor import DataIngestor
from core.preprocessing.rule_filter import RuleBasedFilter
from core.models.swarm_model import RailSyncSwarmModel
from ml.llm_orchestrator.local_llm_client import LocalLLMClient
from ml.llm_orchestrator.prompts import PromptTemplates
from core.schemas.pydantic_models import ScheduleRequest, ScheduleResponse, TrainStatus

# Import dependencies
from app.api.dependencies import (
    get_config,
    get_data_loader,
    get_llm_client,
    get_pso_negotiator,
    get_ga_scheduler,
    get_redis_client,
    get_rate_limiter,
    get_cache_manager,
    rate_limit_check,
    CommonQueryParams,
    OptimizationParams,
    validate_date_format,
    validate_train_count
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variable to store the latest schedule results
latest_schedule_result = None
processing_lock = asyncio.Lock()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize resources
    logger.info("Starting RailSync Backend Server...")
    logger.info("Loading configuration and dependencies...")
    
    # Pre-warm dependencies
    try:
        config = get_config()
        logger.info(f"Configuration loaded: {config.APP_NAME} v{config.APP_VERSION}")
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
    
    yield
    
    # Shutdown: Cleanup resources
    logger.info("Shutting down RailSync Backend Server...")

# Create FastAPI app with lifespan
app = FastAPI(
    title="RailSync API",
    description="AI-Driven Train Induction Scheduling System for Kochi Metro",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware to allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # React frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include routers
from app.api.endpoints import schedule_router, feedback_router
app.include_router(schedule_router, prefix="/api/v1", tags=["schedule"])
app.include_router(feedback_router, prefix="/api/v1", tags=["feedback"])

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "RailSync API is running!",
        "version": "1.0.0",
        "endpoints": {
            "POST /schedule": "Generate optimal train schedule",
            "GET /status": "Get current system status",
            "POST /feedback": "Submit feedback for RL training"
        }
    }

@app.get("/status")
async def get_status():
    """Get current system status and latest schedule"""
    if latest_schedule_result:
        return {
            "status": "ready",
            "last_schedule_time": latest_schedule_result.get("timestamp"),
            "eligible_trains": len(latest_schedule_result.get("eligible_trains", [])),
            "schedule_generated": len(latest_schedule_result.get("final_schedule", []))
        }
    return {"status": "idle", "message": "No schedule generated yet"}

@app.get("/available-dates")
async def get_available_dates(data_loader: DataIngestor = Depends(get_data_loader)):
    """Get list of available dates in the dataset"""
    try:
        dates = data_loader.get_available_dates()
        return {"available_dates": dates, "success": True}
    except Exception as e:
        logger.error(f"Error fetching available dates: {e}")
        return {"available_dates": [], "success": False, "error": str(e)}

# @app.post("/schedule", response_model=ScheduleResponse)
# async def generate_schedule(
#     request: ScheduleRequest, 
#     background_tasks: BackgroundTasks,
#     _: None = Depends(rate_limit_check),  # Rate limiting
#     llm_client: Optional[LocalLLMClient] = Depends(get_llm_client),
#     data_loader: DataIngestor = Depends(get_data_loader)
# ):
#     """
#     Generate an optimal train induction schedule based on current data and constraints.
#     """
#     global latest_schedule_result
    
#     async with processing_lock:
#         try:
#             logger.info("Received schedule generation request")
#             logger.info(f"Request parameters: {request.dict()}")
            
#             # Validate inputs
#             validate_date_format(request.date)
#             validate_train_count(request.trains_needed)
            
#             # 1. Ingest Data for specific date
#             logger.info("Step 1: Ingesting data...")
            
#             # Use the date from request or default to most recent
#             data = data_loader.fetch_raw_data(request.date)
            
#             if not data:
#                 logger.error("CRITICAL: No data returned from ingestor!")
#                 # Try to get available dates to help with debugging
#                 available_dates = data_loader.get_available_dates()
#                 error_detail = f"Failed to fetch train data for date: {request.date}. "
#                 if available_dates:
#                     error_detail += f"Available dates: {available_dates}"
#                 else:
#                     error_detail += "No valid dates found in dataset."
                
#                 raise HTTPException(status_code=500, detail=error_detail)
            
#             logger.info(f"Successfully loaded {len(data)} trains")
            
#             # 2. Apply Rules and Categorize Trains
#             logger.info("Step 2: Categorizing trains...")
#             categorized_trains = RuleBasedFilter.categorize_trains(
#                 data, 
#                 available_cleaning_bays=request.available_cleaning_bays,
#                 available_cleaning_staff=request.available_cleaning_staff,
#                 trains_needed=request.trains_needed  # Pass trains_needed to ensure enough eligible trains
#             )
            
#             eligible_trains = categorized_trains['eligible']
#             soft_constrained = categorized_trains.get('soft_constrained', [])
#             cleaning_required = categorized_trains.get('cleaning_required', [])
#             unfit_trains = categorized_trains.get('unfit', [])
            
#             logger.info(f"Found {len(eligible_trains)} eligible trains")
#             logger.info(f"Categorized: {len(eligible_trains)} eligible, "
#                        f"{len(soft_constrained)} soft_constrained, "
#                        f"{len(cleaning_required)} cleaning_required, "
#                        f"{len(unfit_trains)} unfit")
            
#             # Helper function to fill schedule with trains from backup categories
#             def fill_schedule_with_backup_trains(base_schedule, needed_count):
#                 """Fill schedule with trains from backup categories if needed"""
#                 current_count = len(base_schedule)
#                 if current_count >= needed_count:
#                     return base_schedule
                
#                 result = base_schedule.copy()
#                 remaining_needed = needed_count - current_count
                
#                 # First try soft_constrained
#                 if soft_constrained and remaining_needed > 0:
#                     take_count = min(remaining_needed, len(soft_constrained))
#                     result.extend(soft_constrained[:take_count])
#                     remaining_needed -= take_count
#                     logger.info(f"Added {take_count} soft_constrained trains to fill schedule")
                
#                 # Then try cleaning_required if still needed
#                 if cleaning_required and remaining_needed > 0:
#                     take_count = min(remaining_needed, len(cleaning_required))
#                     result.extend(cleaning_required[:take_count])
#                     remaining_needed -= take_count
#                     logger.info(f"Added {take_count} cleaning_required trains to fill schedule")
                
#                 # Finally try unfit as last resort
#                 if unfit_trains and remaining_needed > 0:
#                     take_count = min(remaining_needed, len(unfit_trains))
#                     logger.info(f"Adding {take_count} unfit trains as last resort")
                    
#                     for i in range(take_count):
#                         unfit_train = unfit_trains[i]
#                         # Create a minimal train dict from unfit entry
#                         fallback_train = {
#                             'train_id': unfit_train.get('train_id', f'unfit_{i}'),
#                             'utility_score': 0.3,  # Very low score for unfit trains
#                             'stabling_bay': 1,
#                             'stabling_position': 'tail',  # Least desirable position
#                             'shunting_complexity': 8.0,  # High complexity
#                             'earliest_ready_time': None,
#                             'target_departure_time': None,
#                             'is_backup': True,
#                             'backfill_source': 'unfit',
#                             'reasons': unfit_train.get('reasons', ['Safety override for demo'])
#                         }
#                         result.append(fallback_train)
                    
#                     remaining_needed -= take_count
                
#                 # Ensure all trains have required attributes
#                 for train in result:
#                     if isinstance(train, dict):
#                         train.setdefault('utility_score', 0.5)
#                         train.setdefault('stabling_bay', 1)
#                         train.setdefault('stabling_position', 'head')
#                         train.setdefault('shunting_complexity', 0)
#                         train.setdefault('is_backup', False)
#                     else:
#                         # Convert objects to dicts
#                         train_dict = {
#                             'train_id': getattr(train, 'train_id', 'unknown'),
#                             'utility_score': round(getattr(train, 'utility_score', 0.5), 2),
#                             'stabling_bay': getattr(train, 'stabling_bay', 1),
#                             'stabling_position': getattr(train, 'stabling_position', 'head'),
#                             'shunting_complexity': round(getattr(train, 'shunting_complexity', 0), 2),
#                             'earliest_ready_time': getattr(train, 'ready_time', None),
#                             'target_departure_time': getattr(train, 'depart_time', None),
#                             'is_backup': getattr(train, 'is_backup', False),
#                             'backfill_source': getattr(train, 'backfill_source', None)
#                         }
#                         # Replace object with dict
#                         result[result.index(train)] = train_dict
                
#                 return result[:needed_count]  # Ensure exact count
            
#             # 3. Get LLM Strategy (if enabled and LLM client is available)
#             strategic_weights = request.default_weights
            
#             if request.use_llm_strategy and eligible_trains and llm_client:
#                 logger.info("Step 3: Getting LLM strategy...")
#                 try:
#                     strategy_prompt = PromptTemplates.get_strategy_directive_prompt(
#                         eligible_trains, 
#                         request.llm_constraints
#                     )
#                     llm_response = llm_client.generate(strategy_prompt)
                    
#                     if llm_response["success"]:
#                         try:
#                             strategic_weights = json.loads(llm_response["response"])
#                             logger.info(f"LLM provided weights: {strategic_weights}")
#                         except json.JSONDecodeError:
#                             logger.warning("LLM returned invalid JSON, using default weights")
#                     else:
#                         logger.warning("LLM call failed, using default weights")
#                 except Exception as e:
#                     logger.warning(f"LLM strategy generation failed: {e}, using default weights")
#             else:
#                 logger.info("Skipping LLM strategy (disabled, no eligible trains, or LLM unavailable)")
            
#             # 4. Run Swarm Optimization (only if we have eligible trains)
#             final_schedule = []
#             best_score = 0.0
            
#             if not eligible_trains:
#                 logger.warning("No eligible trains for optimization, using backup categories")
#                 # Start with empty and fill from backup categories
#                 final_schedule = fill_schedule_with_backup_trains([], request.trains_needed)
#                 best_score = 0.3  # Lower score for backup-only schedule
#             else:
#                 logger.info("Step 4: Running swarm optimization...")
#                 try:
#                     model = RailSyncSwarmModel(
#                         eligible_trains, 
#                         num_trains_to_select=min(request.trains_needed, len(eligible_trains)),
#                         weights=strategic_weights
#                     )
#                     optimized_schedule, best_score = model.run_optimization(max_steps=request.optimization_steps)
#                     logger.info(f"Optimization completed with score: {best_score}")
                    
#                     # Fill with backup trains if optimization returned fewer than needed
#                     final_schedule = fill_schedule_with_backup_trains(optimized_schedule, request.trains_needed)
                    
#                     # Assign stabling positions with available bays
#                     logger.info("Assigning optimal stabling positions...")
#                     position_assignments = model.assign_stabling_positions(
#                         final_schedule, 
#                         total_bays=request.available_stabling_bays
#                     )
                    
#                     # Update agents with assigned positions (convert to dicts)
#                     for i, (agent, assignment) in enumerate(zip(final_schedule, position_assignments)):
#                         if hasattr(agent, 'stabling_position'):
#                             # It's an object - update attributes
#                             agent.stabling_position = assignment['assigned_position']
#                             agent.stabling_bay = assignment['recommended_bay']
#                             agent.shunting_complexity = assignment['shunting_complexity']
#                         elif isinstance(agent, dict):
#                             # It's a dict - update keys
#                             agent['stabling_position'] = assignment['assigned_position']
#                             agent['stabling_bay'] = assignment['recommended_bay']
#                             agent['shunting_complexity'] = assignment['shunting_complexity']
                        
#                 except Exception as e:
#                     logger.error(f"Swarm optimization failed: {e}")
#                     # Fallback: use backup categories filling logic
#                     final_schedule = fill_schedule_with_backup_trains([], request.trains_needed)
#                     best_score = 0.3  # Default score for fallback
#                     logger.info(f"Using fallback selection of {len(final_schedule)} trains")
            
#             # 5. Convert all agents to dicts for consistent response format
#             logger.info("Converting all schedule items to dict format...")
#             final_schedule_dicts = []
#             for agent in final_schedule:
#                 if isinstance(agent, dict):
#                     final_schedule_dicts.append(agent)
#                 else:
#                     # Convert object to dict
#                     agent_dict = {
#                         'train_id': getattr(agent, 'train_id', 'unknown'),
#                         'utility_score': round(getattr(agent, 'utility_score', 0.5), 2),
#                         'stabling_bay': getattr(agent, 'stabling_bay', 1),
#                         'stabling_position': getattr(agent, 'stabling_position', 'head'),
#                         'shunting_complexity': round(getattr(agent, 'shunting_complexity', 0), 2),
#                         'earliest_ready_time': getattr(agent, 'ready_time', None),
#                         'target_departure_time': getattr(agent, 'depart_time', None),
#                         'is_backup': getattr(agent, 'is_backup', False),
#                         'backfill_source': getattr(agent, 'backfill_source', None)
#                     }
#                     final_schedule_dicts.append(agent_dict)
            
#             final_schedule = final_schedule_dicts
            
#             # 6. Get LLM Explanation and Stabling Instructions (if enabled and LLM available)
#             llm_explanation = None
#             stabling_instructions = None
            
#             if request.use_llm_explanation and final_schedule and llm_client:
#                 logger.info("Step 6: Getting LLM analysis...")
#                 try:
#                     # Get performance explanation
#                     explanation_prompt = PromptTemplates.get_explanation_prompt(
#                         final_schedule, 
#                         eligible_trains
#                     )
#                     explanation_response = llm_client.generate(explanation_prompt)
                    
#                     if explanation_response["success"]:
#                         llm_explanation = explanation_response["response"]
#                         logger.info("LLM explanation generated")
                    
#                     # Get stabling instructions for supervisors
#                     stabling_prompt = PromptTemplates.get_stabling_instructions_prompt(final_schedule)
#                     stabling_response = llm_client.generate(stabling_prompt)
                    
#                     if stabling_response["success"]:
#                         stabling_instructions = stabling_response["response"]
#                         logger.info("Stabling instructions generated")
                        
#                 except Exception as e:
#                     logger.warning(f"LLM analysis generation failed: {e}")
#             else:
#                 logger.info("Skipping LLM analysis (disabled, no schedule, or LLM unavailable)")
            
#             # 7. Prepare Response
#             logger.info("Step 7: Preparing response...")
            
#             # Convert final schedule to API response format
#             schedule_output = []
#             for i, train in enumerate(final_schedule, 1):
#                 train_id = train.get('train_id', 'unknown')
#                 utility_score = train.get('utility_score', 0.5)
#                 stabling_bay = train.get('stabling_bay', 1)
#                 stabling_position = train.get('stabling_position', 'head')
#                 shunting_complexity = train.get('shunting_complexity', 0)
#                 ready_time = train.get('earliest_ready_time')
#                 departure_time = train.get('target_departure_time')
#                 is_backup = train.get('is_backup', False)
#                 backfill_source = train.get('backfill_source')
                
#                 # Generate appropriate reasoning
#                 if backfill_source == 'unfit':
#                     reasoning = f"SAFETY OVERRIDE: {stabling_position} position in bay {stabling_bay} (complexity: {shunting_complexity:.1f})"
#                 elif is_backup:
#                     reasoning = f"Fallback: {stabling_position} position in bay {stabling_bay} (complexity: {shunting_complexity:.1f})"
#                 else:
#                     reasoning = f"Selected: {stabling_position} position in bay {stabling_bay}, "
#                     reasoning += f"shunting complexity: {shunting_complexity:.1f}"
                
#                 if departure_time:
#                     reasoning += f", departs: {departure_time}"
                
#                 schedule_output.append({
#                     "rank": i,
#                     "train_id": train_id,
#                     "utility_score": utility_score,
#                     "bid_value": round(utility_score * 100, 2),
#                     "stabling_bay": stabling_bay,
#                     "stabling_position": stabling_position,
#                     "shunting_complexity": shunting_complexity,
#                     "ready_time": ready_time,
#                     "departure_time": departure_time,
#                     "reasoning": reasoning
#                 })
            
#             # Generate stabling analysis
#             stabling_analysis = _analyze_stabling_geometry(final_schedule)
            
#             # Prepare categorized trains for response
#             categorized_output = {}
#             for category in ['eligible', 'soft_constrained', 'cleaning_required', 'unfit']:
#                 categorized_output[category] = []
#                 for train in categorized_trains.get(category, []):
#                     train_info = {
#                         "train_id": train.get('train_id', 'unknown'),
#                         "reasons": train.get('reasons', []),
#                         "urgency": train.get('urgency_score', 0)
#                     }
#                     # Add additional info for different categories
#                     if category == 'cleaning_required':
#                         train_info["cleaning_type"] = train.get('cleaning_type', 'Routine')
#                         train_info["cleaning_priority"] = train.get('cleaning_priority', 'Medium')
#                     elif category == 'soft_constrained':
#                         train_info["constraint_type"] = train.get('constraint_type', 'unknown')
#                         train_info["constraint_priority"] = train.get('constraint_priority', 'Medium')
#                     categorized_output[category].append(train_info)
            
#             # Store results globally
#             latest_schedule_result = {
#                 "timestamp": datetime.now().isoformat(),
#                 "eligible_trains": eligible_trains,
#                 "categorized_trains": categorized_trains,
#                 "final_schedule": final_schedule,
#                 "strategic_weights": strategic_weights,
#                 "llm_explanation": llm_explanation,
#                 "stabling_instructions": stabling_instructions,
#                 "stabling_analysis": stabling_analysis
#             }
            
#             # 8. Return Response
#             return ScheduleResponse(
#                 success=True,
#                 message="Schedule generated successfully",
#                 trains_needed=request.trains_needed,
#                 trains_available=len(eligible_trains),
#                 optimization_score=round(best_score, 2),
#                 strategic_weights=strategic_weights,
#                 llm_explanation=llm_explanation,
#                 stabling_instructions=stabling_instructions,
#                 final_schedule=schedule_output,
#                 train_categories=categorized_output,
#                 stabling_analysis=stabling_analysis
#             )
            
#         except HTTPException:
#             # Re-raise HTTP exceptions as they are
#             raise
#         except Exception as e:
#             logger.error(f"Error generating schedule: {str(e)}")
#             import traceback
#             logger.error(f"Traceback: {traceback.format_exc()}")
#             raise HTTPException(status_code=500, detail=f"Schedule generation failed: {str(e)}")

def _analyze_stabling_geometry(final_schedule: List[Any]) -> Dict[str, Any]:
    """Analyze stabling geometry for optimal positioning"""
    if not final_schedule:
        return {
            'bay_assignments': {},
            'total_shunting_complexity': 0,
            'average_complexity': 0,
            'position_distribution': {'head': 0, 'middle': 0, 'tail': 0},
            'head_position_ratio': 0,
            'efficiency_score': 0
        }
    
    bay_assignments = {}
    total_shunting_complexity = 0
    position_counts = {'head': 0, 'middle': 0, 'tail': 0}

    for agent in final_schedule:
        # Handle both object and dictionary types
        if isinstance(agent, dict):
            bay = agent.get('stabling_bay')
            position = agent.get('stabling_position', 'head')
            complexity = agent.get('shunting_complexity', 0)
            train_id = agent.get('train_id', 'unknown')
        else:
            bay = getattr(agent, 'stabling_bay', None)
            position = getattr(agent, 'stabling_position', 'head')
            complexity = getattr(agent, 'shunting_complexity', 0)
            train_id = getattr(agent, 'train_id', 'unknown')

        if bay not in bay_assignments:
            bay_assignments[bay] = {
                'trains': [],
                'total_complexity': 0,
                'positions': {'head': 0, 'middle': 0, 'tail': 0}
            }

        bay_assignments[bay]['trains'].append({
            'train_id': train_id,
            'position': position,
            'complexity': complexity
        })
        bay_assignments[bay]['total_complexity'] += complexity
        bay_assignments[bay]['positions'][position] += 1

        total_shunting_complexity += complexity
        position_counts[position] += 1

    # Calculate efficiency metrics
    avg_complexity = total_shunting_complexity / len(final_schedule)
    head_position_ratio = position_counts['head'] / len(final_schedule)

    return {
        'bay_assignments': bay_assignments,
        'total_shunting_complexity': round(total_shunting_complexity, 2),
        'average_complexity': round(avg_complexity, 2),
        'position_distribution': position_counts,
        'head_position_ratio': round(head_position_ratio, 2),
        'efficiency_score': round(max(0, 1.0 - (avg_complexity / 10.0)), 2)  # 0-1 scale
    }

@app.post("/feedback")
async def submit_feedback(
    feedback_data: Dict[str, Any],
    background_tasks: BackgroundTasks,
    redis_client: Redis = Depends(get_redis_client),
    _: None = Depends(rate_limit_check)
):
    """
    Submit feedback for reinforcement learning training and system improvement.
    """
    try:
        logger.info(f"Received feedback: {feedback_data}")
        
        # Validate feedback data structure
        if not feedback_data.get('feedback_type'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Feedback type is required"
            )
        
        # Store feedback in Redis for later processing (with graceful fallback)
        feedback_id = f"feedback:{datetime.now().isoformat()}"
        
        # Enhanced feedback data with metadata
        enhanced_feedback = {
            **feedback_data,
            "timestamp": datetime.now().isoformat(),
            "feedback_id": feedback_id,
            "processed": False
        }
        
        # Store in Redis with 30-day expiration (graceful handling)
        try:
            if redis_client:
                redis_client.setex(
                    feedback_id,
                    timedelta(days=30),
                    json.dumps(enhanced_feedback)
                )
                logger.info(f"Feedback stored with ID: {feedback_id}")
            else:
                logger.warning("Redis not available, feedback will not be persisted")
        except Exception as redis_error:
            logger.warning(f"Failed to store feedback in Redis (continuing without persistence): {redis_error}")
        
        # Process different types of feedback
        feedback_type = feedback_data.get('feedback_type', '').lower()
        
        if feedback_type == 'schedule_quality':
            # Handle schedule quality feedback
            background_tasks.add_task(
                process_schedule_feedback,
                enhanced_feedback,
                redis_client
            )
            logger.info("Schedule quality feedback queued for processing")
            
        elif feedback_type == 'llm_suggestion':
            # Handle LLM suggestion feedback
            background_tasks.add_task(
                process_llm_feedback,
                enhanced_feedback,
                redis_client
            )
            logger.info("LLM suggestion feedback queued for processing")
            
        elif feedback_type == 'system_issue':
            # Handle system issue feedback
            background_tasks.add_task(
                process_system_feedback,
                enhanced_feedback,
                redis_client
            )
            logger.info("System issue feedback queued for processing")
            
        else:
            logger.warning(f"Unknown feedback type: {feedback_type}")
        
        return {
            "success": True,
            "message": "Feedback received successfully",
            "feedback_id": feedback_id,
            "timestamp": enhanced_feedback["timestamp"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing feedback: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process feedback"
        )

# Background task functions for processing feedback
async def process_schedule_feedback(feedback: Dict[str, Any], redis_client: Redis):
    """Process schedule quality feedback for RL training"""
    try:
        logger.info(f"Processing schedule feedback: {feedback.get('feedback_id')}")
        
        # Extract relevant information from feedback
        schedule_data = feedback.get('schedule_data', {})
        rating = feedback.get('rating')
        comments = feedback.get('comments', '')
        
        # TODO: Implement actual RL training logic here
        # This would typically update model weights or training data
        
        # Mark as processed
        if redis_client:
            feedback["processed"] = True
            feedback["processed_at"] = datetime.now().isoformat()
            redis_client.setex(
                feedback["feedback_id"],
                timedelta(days=30),
                json.dumps(feedback)
            )
        
        logger.info(f"Schedule feedback processed: {feedback.get('feedback_id')}")
        
    except Exception as e:
        logger.error(f"Error processing schedule feedback: {e}")

async def process_llm_feedback(feedback: Dict[str, Any], redis_client: Redis):
    """Process LLM suggestion feedback"""
    try:
        logger.info(f"Processing LLM feedback: {feedback.get('feedback_id')}")
        
        # Extract LLM feedback details
        llm_response = feedback.get('llm_response', {})
        suggestion = feedback.get('suggestion', '')
        rating = feedback.get('rating')
        
        # TODO: Implement LLM feedback processing
        # This could update prompt templates or LLM configuration
        
        # Mark as processed
        if redis_client:
            feedback["processed"] = True
            feedback["processed_at"] = datetime.now().isoformat()
            redis_client.setex(
                feedback["feedback_id"],
                timedelta(days=30),
                json.dumps(feedback)
            )
        
        logger.info(f"LLM feedback processed: {feedback.get('feedback_id')}")
        
    except Exception as e:
        logger.error(f"Error processing LLM feedback: {e}")

async def process_system_feedback(feedback: Dict[str, Any], redis_client: Redis):
    """Process system issue feedback"""
    try:
        logger.info(f"Processing system feedback: {feedback.get('feedback_id')}")
        
        # Extract system issue details
        issue_type = feedback.get('issue_type', '')
        description = feedback.get('description', '')
        severity = feedback.get('severity', 'medium')
        
        # TODO: Implement system issue processing
        # This could trigger alerts or update system configuration
        
        # Mark as processed
        if redis_client:
            feedback["processed"] = True
            feedback["processed_at"] = datetime.now().isoformat()
            redis_client.setex(
                feedback["feedback_id"],
                timedelta(days=30),
                json.dumps(feedback)
            )
        
        logger.info(f"System feedback processed: {feedback.get('feedback_id')}")
        
    except Exception as e:
        logger.error(f"Error processing system feedback: {e}")

@app.get("/feedback/stats")
async def get_feedback_stats(
    redis_client: Redis = Depends(get_redis_client),
    _: None = Depends(rate_limit_check)
):
    """Get feedback statistics"""
    try:
        if not redis_client:
            return {
                "total_feedback": 0,
                "processed": 0,
                "by_type": {},
                "message": "Redis not available"
            }
        
        # Scan for all feedback keys when Redis is available
        feedback_keys = []
        cursor = 0
        try:
            while True:
                cursor, keys = redis_client.scan(cursor, match="feedback:*", count=100)
                feedback_keys.extend(keys)
                if cursor == 0:
                    break
        except Exception as scan_error:
            logger.warning(f"Error scanning Redis keys: {scan_error}")
            return {
                "total_feedback": 0,
                "processed": 0,
                "by_type": {},
                "message": "Error accessing Redis"
            }
        
        # Count feedback by type and status
        stats = {
            "total_feedback": len(feedback_keys),
            "processed": 0,
            "by_type": {},
            "recent_feedback": []
        }
        
        for key in feedback_keys[:10]:  # Get first 10 for recent list
            try:
                feedback_data = redis_client.get(key)
                if feedback_data:
                    feedback = json.loads(feedback_data)
                    feedback_type = feedback.get('feedback_type', 'unknown')
                    
                    # Update type counts
                    if feedback_type not in stats["by_type"]:
                        stats["by_type"][feedback_type] = 0
                    stats["by_type"][feedback_type] += 1
                    
                    # Update processed count
                    if feedback.get('processed'):
                        stats["processed"] += 1
                    
                    # Add to recent feedback
                    if len(stats["recent_feedback"]) < 5:
                        stats["recent_feedback"].append({
                            "id": feedback.get('feedback_id'),
                            "type": feedback_type,
                            "timestamp": feedback.get('timestamp'),
                            "processed": feedback.get('processed', False)
                        })
            except Exception as e:
                logger.warning(f"Error processing feedback key {key}: {e}")
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting feedback stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve feedback statistics"
        )