import os
from litellm import completion, embedding
from core.config import config

# ── Inject API keys into environment at startup ──────────────────────────────
# litellm uses env vars internally to decide routing (AI Studio vs Vertex AI).
# Setting them here before any call ensures gemini/ → AI Studio, not Vertex AI.
if config.LLM_API_KEY:
    os.environ.setdefault("GEMINI_API_KEY", config.LLM_API_KEY)
if config.EMB_API_KEY:
    os.environ.setdefault("GEMINI_API_KEY", config.EMB_API_KEY)
# ─────────────────────────────────────────────────────────────────────────────


class LLMFactory:
    """Provides a unified interface for chat completions and embeddings via litellm."""
    
    @staticmethod
    def get_chat_completion(messages, **kwargs):
        """
        Wrapper around litellm.completion for generating standard responses.
        Uses config.LLM_PROVIDER_MODEL for routing to explicit API.
        """
        call_kwargs = {
            "model": config.LLM_PROVIDER_MODEL,
            "messages": messages,
            **kwargs
        }
        
        if config.LLM_API_BASE:
            call_kwargs["api_base"] = config.LLM_API_BASE
        if config.LLM_API_KEY:
            call_kwargs["api_key"] = config.LLM_API_KEY
            if config.LLM_PROVIDER_MODEL.startswith("gemini/"):
                os.environ["GEMINI_API_KEY"] = config.LLM_API_KEY
                
        # Inject Nvidia Kimi specific kwargs for thinking mode
        if "moonshot" in config.LLM_PROVIDER_MODEL.lower() or "kimi" in config.LLM_PROVIDER_MODEL.lower():
            if "extra_body" not in call_kwargs:
                call_kwargs["extra_body"] = {}
            call_kwargs["extra_body"]["chat_template_kwargs"] = {"thinking": True}
            if "max_tokens" not in call_kwargs:
                call_kwargs["max_tokens"] = 8192
            
        try:
            response = completion(**call_kwargs)
            return response
        except Exception as e:
            print(f"[LLM Factory] Chat Completion Error: {e}")
            raise e

    @staticmethod
    def get_embedding(texts, **kwargs):
        """
        Wrapper around litellm.embedding. Currently litellm supports multiple endpoints.
        """
        call_kwargs = {
            "model": config.EMB_PROVIDER_MODEL,
            "input": texts,
            **kwargs
        }
        
        if config.EMB_API_BASE:
            call_kwargs["api_base"] = config.EMB_API_BASE
        if config.EMB_API_KEY:
            call_kwargs["api_key"] = config.EMB_API_KEY
            if config.EMB_PROVIDER_MODEL.startswith("gemini/"):
                os.environ["GEMINI_API_KEY"] = config.EMB_API_KEY
        
        # OpenAI compatible REST APIs (Nvidia, Aliyun) need explicit encoding_format
        if "openai/" in config.EMB_PROVIDER_MODEL:
            if "encoding_format" not in call_kwargs:
                call_kwargs["encoding_format"] = "float"
            
        try:
            response = embedding(**call_kwargs)
            return response
        except Exception as e:
            print(f"[LLM Factory] Embedding Error: {e}")
            raise e
