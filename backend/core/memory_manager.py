import json
import os
from typing import List, Dict, Any

class MemoryManager:
    """
    Manages multi-turn conversation memory using file-based session storage.
    Implements a sliding window to keep context manageable.
    """
    def __init__(self, storage_dir: str = "sessions", max_history: int = 20):
        self.storage_dir = storage_dir
        self.max_history = max_history
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)

    def get_session_file(self, session_id: str) -> str:
        # Prevent path traversal
        session_id = os.path.basename(session_id)
        return os.path.join(self.storage_dir, f"{session_id}.json")

    def load_history(self, session_id: str) -> List[Dict[str, Any]]:
        file_path = self.get_session_file(session_id)
        if os.path.exists(file_path):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"[MemoryManager] Failed to load {session_id}: {e}")
        return []

    def save_history(self, session_id: str, history: List[Dict[str, Any]]):
        # Truncate to sliding window (keep last N items, but try to keep the first system prompt)
        if len(history) > self.max_history:
            system_prompts = [m for m in history if m.get("role") == "system"]
            recent_history = history[-(self.max_history - len(system_prompts)):]
            history = system_prompts + recent_history

        file_path = self.get_session_file(session_id)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)

    def add_message(self, session_id: str, role: str, content: str):
        history = self.load_history(session_id)
        history.append({"role": role, "content": content})
        self.save_history(session_id, history)
        
    def add_messages(self, session_id: str, messages: List[Dict[str, Any]]):
        history = self.load_history(session_id)
        history.extend(messages)
        self.save_history(session_id, history)

    def clear(self, session_id: str):
        file_path = self.get_session_file(session_id)
        if os.path.exists(file_path):
            os.remove(file_path)

memory_manager = MemoryManager()
