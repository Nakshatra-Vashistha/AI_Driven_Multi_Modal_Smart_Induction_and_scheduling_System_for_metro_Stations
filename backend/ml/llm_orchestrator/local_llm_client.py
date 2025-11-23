import requests
import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class LocalLLMClient:
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "Qwen-VL-Chat-7B"):
        """
        Initializes the LocalLLMClient with the specified base URL and model.
        """
        self.base_url = base_url
        self.model = model
        self.api_url = f"{base_url}/api/generate"

    def generate(self, prompt: str, format: str = None) -> Dict[str, Any]:
        """
        Sends a prompt to the local LLM and returns the response.
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1, # Low temperature for deterministic, logical output
                "num_predict": 500  # Limit response length for speed
            }
        }
        
        if format:
            payload["format"] = format

        try:
            logger.info(f"Sending request to local LLM: {self.model}")
            response = requests.post(self.api_url, json=payload, timeout=120) # 2 min timeout
            response.raise_for_status()  # Raises an exception for bad status codes
            response_data = response.json()
            
            # Extract the final response
            llm_response = response_data.get("response", "").strip()
            logger.info("Successfully received response from LLM.")
            return {"success": True, "response": llm_response}
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error communicating with Ollama: {e}")
            return {"success": False, "error": str(e), "response": ""}
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding LLM response: {e}")
            return {"success": False, "error": "Invalid JSON response", "response": ""}

    def generate_stabling_instructions(self, final_schedule: List[Any]) -> Dict[str, Any]:
        """
        NEW: Generate stabling instructions for supervisors
        """
        from ml.llm_orchestrator.prompts import PromptTemplates
        
        try:
            prompt = PromptTemplates.get_stabling_instructions_prompt(final_schedule)
            logger.info("Generating stabling instructions for supervisors...")
            
            # Use higher temperature for more creative, practical instructions
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,  # Slightly higher for creative instructions
                    "num_predict": 800   # Longer response for detailed instructions
                }
            }
            
            response = requests.post(self.api_url, json=payload, timeout=180) # 3 min timeout
            response.raise_for_status()
            response_data = response.json()
            
            instructions = response_data.get("response", "").strip()
            logger.info("Successfully generated stabling instructions.")
            return {"success": True, "response": instructions}
            
        except Exception as e:
            logger.error(f"Error generating stabling instructions: {e}")
            return {"success": False, "error": str(e), "response": ""}

    def generate_strategy(self, eligible_trains: List[Dict[str, Any]], constraints: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        NEW: Generate strategic directive with proper error handling
        """
        from ml.llm_orchestrator.prompts import PromptTemplates
        
        try:
            prompt = PromptTemplates.get_strategy_directive_prompt(eligible_trains, constraints)
            logger.info("Generating strategic directive...")
            
            # Use very low temperature for deterministic JSON output
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.05,  # Very low for consistent JSON
                    "num_predict": 300    # Shorter response for JSON
                }
            }
            
            response = requests.post(self.api_url, json=payload, timeout=90) # 1.5 min timeout
            response.raise_for_status()
            response_data = response.json()
            
            strategy = response_data.get("response", "").strip()
            logger.info("Successfully generated strategic directive.")
            return {"success": True, "response": strategy}
            
        except Exception as e:
            logger.error(f"Error generating strategy: {e}")
            return {"success": False, "error": str(e), "response": ""}

    def generate_explanation(self, final_schedule: List[Any], eligible_trains: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        NEW: Generate performance explanation with proper error handling
        """
        from ml.llm_orchestrator.prompts import PromptTemplates
        
        try:
            prompt = PromptTemplates.get_explanation_prompt(final_schedule, eligible_trains)
            logger.info("Generating performance explanation...")
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,  # Balanced for analytical response
                    "num_predict": 600   # Medium length for analysis
                }
            }
            
            response = requests.post(self.api_url, json=payload, timeout=120) # 2 min timeout
            response.raise_for_status()
            response_data = response.json()
            
            explanation = response_data.get("response", "").strip()
            logger.info("Successfully generated performance explanation.")
            return {"success": True, "response": explanation}
            
        except Exception as e:
            logger.error(f"Error generating explanation: {e}")
            return {"success": False, "error": str(e), "response": ""}

# Example usage for testing:
if __name__ == "__main__":
    client = LocalLLMClient()
    
    # Test strategy generation
    test_prompt = "You are an expert scheduler. Your task is to generate a JSON object with strategic weights for train selection. The keys should be: branding, branding_urgency, breach_penalty, mileage, shunting, maintenance, departure_priority. Respond with ONLY the JSON, no other text."
    result = client.generate(test_prompt)
    print("Strategy test:", result)
    
    # Test stabling instructions
    test_schedule = [{"train_id": "TR101", "stabling_position": "head", "stabling_bay": 1, "depart_time": "2025-09-02T06:15:00"}]
    instructions_result = client.generate_stabling_instructions(test_schedule)
    print("Stabling instructions test:", instructions_result)