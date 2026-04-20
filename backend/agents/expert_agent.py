from .agent_base import BaseAgent
import json

EXPERT_PROMPT = """You are a Senior Visualization Architect and Information Design Expert.
You receive:
1. The User's Goal.
2. The Synthesized Design Rules from the Decomposer Agent.
3. The Data Profile.

Your task is to design a high-level architectural plan for the visualization.

The user's query may involve multiple sub-tasks.
CRITICAL DESIGN PRINCIPLE: Instead of simply putting multiple disconnected views side-by-side, you should strive to COMBINE multiple pieces of information into ONE unified view by designing clever small patterns, glyphs, nested visual encodings, or faceting (small multiples). 
For example, if the data has variables A, B, and C:
- Base view could be a scatterplot (A vs B).
- Instead of another bar chart for C, maybe C is encoded as the SHAPE or INTERNAL TEXTURE/PATTERN of the scatter plot marks.
- Or use complex Glyphs (like star glyphs, pie chart nodes on a map) to represent multi-dimensional data at each point.

You do NOT write the final D3 script. You output an Architectural Plan and specific Pattern/Glyph Implementation Specs that the GeneratorAgent will follow.

Output JSON:
{
  "architectural_plan": "A description of the overall layout, the main visual metaphor, and how multiple facets are unified into one view.",
  "glyph_design_specs": "Specific instructions on how to draw the individual data points (e.g. 'Each node is a group containing a circle and an inner arc representing X').",
  "data_mapping": "How fields in the data map to visual channels.",
  "pseudocode_hints": "Important D3 conceptual hints for the Generator (e.g., 'Use d3.pie() inside the scatterplot node selection')."
}
"""

class ExpertAgent(BaseAgent):
    def __init__(self):
        # We don't necessarily need MCP tools for the expert, they rely on LLM knowledge + context provided
        super().__init__(role="Expert", system_prompt=EXPERT_PROMPT, max_steps=2)
        # Clear default tools if we only want reasoning
        self.tools = []
        
    def architect_design(self, user_prompt: str, data_profile: str, synthesized_rules: str) -> dict:
        prompt = f"User Request: {user_prompt}\n\nData Profile:\n{data_profile}\n\nSynthesized Rules (From Decomposer):\n{synthesized_rules}\n\nCreate the visualization architecture."
        result_str = self.execute(prompt)
        
        try:
            if "```json" in result_str:
                clean = result_str.split("```json")[1].split("```")[0].strip()
            else:
                clean = result_str
            return json.loads(clean)
        except Exception:
            return {
                "architectural_plan": "Default to standard D3 charts as prompt is too complex to parse.",
                "glyph_design_specs": "Standard svg shapes.",
                "data_mapping": "Auto-mapped.",
                "pseudocode_hints": result_str
            }
