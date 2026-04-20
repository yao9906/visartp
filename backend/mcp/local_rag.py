from typing import List, Dict, Any
from .server_base import MCPServerBase

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from rag.knowledge_base import kb

class LocalRAGServer(MCPServerBase):
    @property
    def tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "retrieve_design_rules",
                    "description": "Searches the local FAISS database for color, interaction, and D3 structural rules based on semantic similarity.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The search query, e.g. 'How to handle overplotting scatterplot' or 'Colors for categorical mapping'."
                            },
                        },
                        "required": ["query"]
                    }
                }
            }
        ]

    def execute(self, tool_name: str, **kwargs) -> Any:
        if tool_name == "retrieve_design_rules":
            query = kwargs.get("query", "")
            results = kb.similarity_search(query, top_k=6)
            
            # Format results
            if not results:
                return "No relevant design rules found."
            
            formatted = "RETRIEVED KNOWLEDGE:\n"
            for r in results:
                formatted += f"- ID: {r.get('id')} (Distance: {r.get('distance'):.2f})\n"
                formatted += f"  Type: {r.get('metadata', {}).get('type')}\n"
                formatted += f"  Content: {r.get('content')}\n"
            return formatted
        
        raise ValueError(f"Unknown tool: {tool_name}")
