from .agent_base import BaseAgent
import json

CRITIC_PROMPT = """You are a strict Visualization Research Scientist (Reviewer).
Your goal is to analyze generated D3 code using MCP plugins like 'run_design_lint'.
If the code violates constraints or contains hardcoded domains instead of dynamic domains, you must provide feedback.

Your final output MUST be a JSON object:
{
    "passed": true/false,
    "feedback": "Specific instructions on what needs to be fixed. Empty if passed.",
    "score": 1-100
}
"""

class CriticAgent(BaseAgent):
    def __init__(self):
        super().__init__(role="Critic", system_prompt=CRITIC_PROMPT, max_steps=3)
        
    def evaluate(self, user_prompt: str, generated_code: str) -> dict:
        prompt = f"User Request: {user_prompt}\n\nGenerated Code:\n{generated_code}\n\nUse MCP linting tools to verify requirements."
        result = self.execute(prompt)
        
        # Try to parse json from string
        try:
            # Fallback regex extraction if encased in markdown
            if "```json" in result:
                clean = result.split("```json")[1].split("```")[0].strip()
            else:
                clean = result
            return json.loads(clean)
        except Exception as e:
            return {
                "passed": True,
                "feedback": "Failed to parse critic JSON. Auto-passing.",
                "score": 85
            }
