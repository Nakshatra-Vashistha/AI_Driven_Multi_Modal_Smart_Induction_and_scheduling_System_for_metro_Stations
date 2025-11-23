import logging
import json
from core.preprocessing.data_ingestor import DataIngestor
from core.preprocessing.rule_filter import RuleBasedFilter
from core.models.swarm_model import RailSyncSwarmModel
from ml.llm_orchestrator.local_llm_client import LocalLLMClient
from ml.llm_orchestrator.prompts import PromptTemplates

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting RailSync Simulation with LLM Orchestrator...")
    
    # 1. Ingest Data
    ingestor = DataIngestor()
    raw_data = ingestor.fetch_raw_data()
    logger.info(f"1. Data Ingested: {len(raw_data)} trains.")

    # 2. Apply Hard Constraints
    eligible_trains, rejected_trains = RuleBasedFilter.apply_hard_constraints(raw_data)
    logger.info(f"2. Filtering Complete. {len(eligible_trains)} eligible, {len(rejected_trains)} rejected.")

    if not eligible_trains:
        logger.error("No eligible trains for optimization. Exiting.")
        return

    # 3. Query LLM for Strategic Directive
    logger.info("3. Querying LLM Orchestrator for strategy...")
    llm_client = LocalLLMClient()
    
    strategy_prompt = PromptTemplates.get_strategy_directive_prompt(eligible_trains)
    llm_response = llm_client.generate(strategy_prompt)
    
    if not llm_response["success"]:
        logger.warning("LLM failed. Using default weights.")
        strategic_weights = {'branding': 0.7, 'mileage': 0.5, 'shunting': -0.8, 'maintenance': -0.9}
    else:
        try:
            # Parse the LLM's JSON response
            strategic_weights = json.loads(llm_response["response"])
            logger.info(f"LLM Strategic Weights: {strategic_weights}")
        except json.JSONDecodeError:
            logger.error("LLM returned invalid JSON. Using default weights.")
            strategic_weights = {'branding': 0.7, 'mileage': 0.5, 'shunting': -0.8, 'maintenance': -0.9}

    # 4. Run the Swarm Optimization with LLM's strategy
    logger.info("4. Running Swarm Optimization...")
    model = RailSyncSwarmModel(eligible_trains, num_trains_to_select=5, weights=strategic_weights) # Select 5 for demo
    final_schedule, best_score = model.run_optimization(max_steps=30) # Fewer steps for demo speed
    logger.info(f"Optimization Complete. Global Best Score: {best_score:.2f}")

    # 5. Get Explanation from LLM
    logger.info("5. Getting LLM Explanation...")
    explanation_prompt = PromptTemplates.get_explanation_prompt(final_schedule, eligible_trains)
    explanation_response = llm_client.generate(explanation_prompt)
    
    if explanation_response["success"]:
        logger.info("LLM Explanation:\n" + explanation_response["response"])
    else:
        logger.warning("Failed to get LLM explanation.")

    # 6. Print Final Schedule
    logger.info("6. Final Schedule:")
    for i, agent in enumerate(final_schedule, 1):
        logger.info(f"{i}. Train {agent.train_id} | Utility: {agent.compute_utility():.2f} | Bid: {agent.position:.2f}")

if __name__ == "__main__":
    main()