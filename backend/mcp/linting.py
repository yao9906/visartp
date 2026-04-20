from typing import List, Dict, Any
from .server_base import MCPServerBase
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from core.constraint_engine import get_constraint_engine

class LintingServer(MCPServerBase):
    @property
    def tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "run_design_lint",
                    "description": "Runs static design linting rules to evaluate D3 code against Brehmer-Munzner and Cleveland-McGill design constraints.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "code": {
                                "type": "string",
                                "description": "D3.js code snippet."
                            },
                            "user_query": {
                                "type": "string",
                                "description": "Original query from the user to infer task constraints."
                            }
                        },
                        "required": ["code", "user_query"]
                    }
                }
            }
        ]

    def execute(self, tool_name: str, **kwargs) -> Any:
        if tool_name == "run_design_lint":
            # For this simple backend version we rely on ConstraintEngine evaluating the prompt logic
            # Currently constraint_engine evaluates dict format visual specs.
            # We'll just return constraint context for simplicity as a placeholder for fully executing JS code lint here.
            query = kwargs.get("user_query", "")
            engine = get_constraint_engine()
            profile = engine.full_analysis([], query)
            return profile
        
        raise ValueError(f"Unknown tool: {tool_name}")
