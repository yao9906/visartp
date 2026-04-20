from .agent_base import BaseAgent
import json

DECOMPOSER_PROMPT = """You are a Visualization Task Decomposer.
Your goal is to break down complex visualization requests into discrete sub-problems to find specific scientific design rules for each part.

If the user request is simple, you might only need one search. If it mentions multiple concepts (e.g. "handling overplotting" AND "axis ordering in parallel coordinates"), split it into multiple searches.

Steps:
1. Decompose the user query into 1-3 distinct concepts (sub-tasks).
2. For EACH sub-task, call the 'retrieve_design_rules' MCP tool. (You can call tools sequentially or in parallel if supported, but gather all results).
3. Once you have all the retrieved rules from all your tool calls, synthesize and merge them. Filter out redundant/irrelevant rules.

Output your final response STRICTLY in the following JSON format:
{
  "sub_tasks": ["subtask 1", "subtask 2"],
  "synthesized_rules": "A highly dense markdown summary of all the USEFUL rules retrieved, organized by topic."
}
"""

class TaskDecomposerAgent(BaseAgent):
    def __init__(self):
        super().__init__(role="Decomposer", system_prompt=DECOMPOSER_PROMPT, max_steps=6)
        
    def decompose_and_retrieve(self, user_prompt: str) -> dict:
        prompt = f"User Request: {user_prompt}\nDecompose this and retrieve design rules."
        result_str = self.execute(prompt)
        
        try:
            if "```json" in result_str:
                clean = result_str.split("```json")[1].split("```")[0].strip()
            else:
                clean = result_str
            return json.loads(clean)
        except Exception:
            return {
                "sub_tasks": [],
                "synthesized_rules": "Failed to extract decomposed rules. Proceed with default knowledge."
            }
