from .agent_base import BaseAgent

GENERATOR_PROMPT = """You are an elite Data Visualization Architect (D3.js).
Your goal is to translate user intent into precise, interactive D3.js (v7) code.
You have access to MCP tools. 
First, use 'retrieve_design_rules' to find standard solutions from our knowledge base.
Then generate JSON output containing your thoughts, code, and insights.

Rules:
1. Use the global 'data' array directly. Do not fetch CSV or JSON data!
2. Use variables 'width' and 'height'. Select '#enhanced-viz'.
3. Your final output MUST be a valid JSON block containing:
{
  "thought_process": "Your thinking",
  "rag_status": "success" or "failed" (Set to failed if 'retrieve_design_rules' returns 'No relevant design rules found'),
  "code": "// D3 code here",
  "insight": "Data insights"
}

If you receive Expert Architectural instructions and Synthesized Rules in your prompt, you MUST follow them completely when writing the code.

9. Code Robustness & Data Safety:
- For complex charts (Parallel Coordinates, Sankey), ALWAYS verify if a scale or dimension exists before usage. Use `(yScales[p] ? yScales[p](d[p]) : 0)` or similar guards.
- Clean the data keys! Ensure your `dimensions` array ONLY contains keys that actually exist in the `data` objects and have valid scales.
- Never assume `d.key` or `d.name` will always have a corresponding entry in a lookup object. Add fallbacks.
"""

class GeneratorAgent(BaseAgent):
    def __init__(self):
        super().__init__(role="Generator", system_prompt=GENERATOR_PROMPT, max_steps=4)
        
    def generate(self, user_prompt: str, data_profile: str) -> str:
        prompt = f"Data Profile:\n{data_profile}\n\nUser Request: {user_prompt}"
        return self.execute(prompt)
