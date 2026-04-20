from .server_base import MCPServerBase, registry
from .local_rag import LocalRAGServer
from .arxiv_search import ArxivSearchServer
from .linting import LintingServer

registry.register_server(LocalRAGServer())
registry.register_server(ArxivSearchServer())
registry.register_server(LintingServer())

__all__ = ["MCPServerBase", "registry"]
