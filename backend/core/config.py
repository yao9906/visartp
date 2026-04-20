import os
from pathlib import Path
from dotenv import load_dotenv

# Always load from backend/.env regardless of working directory
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)

class Config:
    # LLM Settings
    # Example: "gemini/gemini-1.5-flash", "openai/gpt-4o", "ollama/qwen2.5:14b", "openai/custom-model" 
    LLM_PROVIDER_MODEL = os.getenv("LLM_PROVIDER_MODEL", "gemini/gemini-3.0-flash-preview")
    LLM_API_BASE = os.getenv("LLM_API_BASE", None) # For local models or proxies
    LLM_API_KEY = os.getenv("LLM_API_KEY", None)

    # Embedding Settings
    # Example: "huggingface/all-MiniLM-L6-v2", "openai/text-embedding-3-small"
    EMB_PROVIDER_MODEL = os.getenv("EMB_PROVIDER_MODEL", "huggingface/sentence-transformers/all-MiniLM-L6-v2")
    EMB_API_BASE = os.getenv("EMB_API_BASE", None)
    EMB_API_KEY = os.getenv("EMB_API_KEY", None)

    # Database
    FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "knowledge_base.index")

config = Config()
