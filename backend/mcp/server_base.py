from abc import ABC, abstractmethod
from typing import List, Dict, Any, Callable

class MCPServerBase(ABC):
    """
    Base class for Model Context Protocol servers.
    Provides standard interfaces for exposing tools to agents.
    """
    
    @property
    @abstractmethod
    def tools(self) -> List[Dict[str, Any]]:
        """
        Returns a list of tool specifications conforming to the LLM Schema
        (e.g., OpenAI function calling schema).
        """
        pass

    @abstractmethod
    def execute(self, tool_name: str, **kwargs) -> Any:
        """
        Executes a named tool with the provided kwargs.
        """
        pass

class ToolRegistry:
    def __init__(self):
        self._servers: List[MCPServerBase] = []
        
    def register_server(self, server: MCPServerBase):
        self._servers.append(server)
        
    def get_all_tool_schemas(self) -> List[Dict[str, Any]]:
        schemas = []
        for s in self._servers:
            schemas.extend(s.tools)
        return schemas
        
    def dispatch(self, tool_name: str, **kwargs) -> Any:
        # Check through servers for matching tool
        for server in self._servers:
            # Simple check if tool_name is in server's tools
            if any(t["function"]["name"] == tool_name for t in server.tools):
                return server.execute(tool_name, **kwargs)
        raise ValueError(f"Tool {tool_name} not found in registered MCP servers.")

registry = ToolRegistry()
