from typing import List, Dict, Any, Optional
import json

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from core.llm_factory import LLMFactory
from mcp import registry

class BaseAgent:
    def __init__(self, role: str, system_prompt: str, max_steps: int = 5):
        self.role = role
        self.system_prompt = system_prompt
        self.max_steps = max_steps
        
        # Pull standard MCP tools 
        self.tools = registry.get_all_tool_schemas()
        
    def _run_loop(self, messages: List[Dict[str, Any]], context_data: Any = None) -> Any:
        step = 0
        
        while step < self.max_steps:
            step += 1
            print(f"[{self.role}] Step {step}/{self.max_steps}")
            
            # Request LLM
            # litellm requires tools to be passed directly
            llm_kwargs = {}
            if self.tools:
                llm_kwargs["tools"] = self.tools
                
            response = LLMFactory.get_chat_completion(messages=messages, **llm_kwargs)
            message = response.choices[0].message
            
            # If Content, log it
            if message.content:
                print(f"[{self.role} Thought]: {message.content}")
                
            messages.append(message.model_dump(exclude_none=True))
            
            # Handle tool calls
            tool_calls = getattr(message, "tool_calls", None)
            if not tool_calls:
                return message.content
                
            for tool_call in tool_calls:
                tool_name = tool_call.function.name
                try:
                    args = json.loads(tool_call.function.arguments)
                except Exception as e:
                    args = {}
                    
                print(f"[{self.role} MCP Call]: {tool_name}({args})")
                try:
                    # Execute MCP integration
                    result = registry.dispatch(tool_name, **args)
                except Exception as e:
                    result = f"Error executing tool {tool_name}: {str(e)}"
                    
                print(f"[{self.role} MCP Observation]: {str(result)[:200]}...")
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": str(result)
                })
        
        return "Max steps reached without concluding."

    def execute(self, user_prompt: str, history: List[Dict[str, Any]] = None, **kwargs) -> str:
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        if history:
            messages.extend(history)
            
        messages.append({"role": "user", "content": user_prompt})
        
        return self._run_loop(messages, **kwargs)
