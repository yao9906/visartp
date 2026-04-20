import json
import os
from rag.knowledge_base import KnowledgeItem, kb

def load_jsonl(filepath):
    if not os.path.exists(filepath):
        print(f"Skipping {filepath}, not found.")
        return []
    items = []
    with open(filepath, 'r', encoding='utf-8') as f:
        # Some files might be plain string, array or jsonl
        content = f.read().strip()
        if content.startswith('[') and content.endswith(']'):
            try:
                data = json.loads(content)
                items.extend(data)
                return items
            except Exception:
                pass
                
        # Try JSONL
        for line in content.split('\n'):
            line = line.strip()
            if not line or line in ("[", "]"): continue
            if line.endswith(','): line = line[:-1]
            try:
                items.append(json.loads(line))
            except Exception as e:
                pass
    return items

def main():
    print("Migrating JSONL knowledge to FAISS...")
    docs = []
    
    # 1. Color Rules
    color_rules = load_jsonl("../data/color_rules.jsonl")
    for cr in color_rules:
        item = KnowledgeItem(
            id=cr.get("id", f"color_{len(docs)}"),
            content=f"Topic: {cr.get('topic', '')}\nRule: {cr.get('rule', '')}\nCondition: {cr.get('condition', '')}",
            metadata={"type": "color_rule", **cr}
        )
        docs.append(item)
        
    # 2. Interaction Rules
    interaction_rules = load_jsonl("../data/interaction_rules.jsonl")
    for ir in interaction_rules:
        item = KnowledgeItem(
            id=ir.get("id", f"interaction_{len(docs)}"),
            content=f"Topic: {ir.get('topic', '')}\nRule: {ir.get('rule', '')}\nCondition: {ir.get('condition', '')}",
            metadata={"type": "interaction_rule", **ir}
        )
        docs.append(item)
        
    # 3. D3 Knowledge Base
    d3_kb = load_jsonl("../data/d3_knowledge_base_full.jsonl")
    for d3 in d3_kb:
        item = KnowledgeItem(
            id=d3.get("id", f"d3_{len(docs)}"),
            content=f"Title: {d3.get('title', '')}\nTags: {', '.join(d3.get('tags', []))}\nDescription: {d3.get('description', '')}\nCode: {d3.get('code', '')}",
            metadata={"type": "d3_template", **d3}
        )
        docs.append(item)

    print(f"Total documents to index: {len(docs)}")
    if docs:
        kb.add_documents(docs)
        kb.save_index()
        print("Migration complete.")
    else:
        print("No documents found.")

if __name__ == "__main__":
    main()
