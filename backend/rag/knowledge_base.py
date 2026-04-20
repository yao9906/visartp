import json
import os
import faiss
import numpy as np
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from core.llm_factory import LLMFactory
from core.config import config

import time

class KnowledgeItem(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any]

class KnowledgeBase:
    def __init__(self, index_path: str = None):
        if index_path is None:
            index_path = config.FAISS_INDEX_PATH
        self.index_path = index_path
        self.index = None
        self.doc_store: Dict[int, KnowledgeItem] = {}
        self.load_index()

    def load_index(self):
        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
            store_path = self.index_path + ".store"
            if os.path.exists(store_path):
                with open(store_path, "r", encoding="utf-8") as f:
                    raw_store = json.load(f)
                    self.doc_store = {int(k): KnowledgeItem(**v) for k, v in raw_store.items()}
            print(f"[KnowledgeBase] Loaded FAISS index with {self.index.ntotal} vectors.")
        else:
            print("[KnowledgeBase] No FAISS index found. Initialize empty.")

    def save_index(self):
        if self.index is not None:
            faiss.write_index(self.index, self.index_path)
            store_path = self.index_path + ".store"
            with open(store_path, "w", encoding="utf-8") as f:
                json.dump({str(k): v.model_dump() for k, v in self.doc_store.items()}, f, ensure_ascii=False)
            print("[KnowledgeBase] FAISS index saved.")

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        response = LLMFactory.get_embedding(texts=texts)
        # Assuming litellm standard response
        embeddings = [data["embedding"] for data in response.get("data", [])]
        return embeddings

    def add_documents(self, documents: List[KnowledgeItem]):
        if not documents:
            return

        texts = [doc.content for doc in documents]
        # Batch requests if large to avoid 429 Rate Limits / TPM Quota
        batch_size = 10
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            emb = self.get_embeddings(batch)
            all_embeddings.extend(emb)
            print(f"[KnowledgeBase] Embedded batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}... pausing to respect API limits.")
            time.sleep(0.5) # Wait lightly between batches

            
        emb_matrix = np.array(all_embeddings).astype('float32')

        dim = emb_matrix.shape[1]
        if self.index is None:
            self.index = faiss.IndexFlatL2(dim)
        
        start_id = self.index.ntotal
        self.index.add(emb_matrix)
        
        for i, doc in enumerate(documents):
            self.doc_store[start_id + i] = doc
            
    def similarity_search(self, query: str, top_k: int = 5) -> List[Dict]:
        if self.index is None or self.index.ntotal == 0:
            return []
            
        query_emb = np.array(self.get_embeddings([query])).astype('float32')
        distances, indices = self.index.search(query_emb, top_k)
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1 and idx in self.doc_store:
                doc = self.doc_store[idx].model_dump()
                doc["distance"] = float(dist)
                results.append(doc)
                
        return results

# Singleton instance
kb = KnowledgeBase()
