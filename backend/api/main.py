from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json

from core.config import config
from core.memory_manager import memory_manager
from core.constraint_engine import get_constraint_engine
from agents.generator_agent import GeneratorAgent
from agents.critic_agent import CriticAgent
from agents.task_decomposer_agent import TaskDecomposerAgent
from agents.expert_agent import ExpertAgent
import uvicorn

app = FastAPI(title="VisArt Multi-Agent System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GenerateRequest(BaseModel):
    session_id: str
    user_prompt: str
    data_profile: str

class LintRequest(BaseModel):
    query: str
    data: List[Dict[str, Any]]
    viz_spec: Optional[Dict[str, Any]] = {}
    
class ChatResponse(BaseModel):
    code: str
    insight: str
    critic_score: int
    critic_feedback: str

@app.post("/process_visualization", response_model=ChatResponse)
async def process_visualization(req: GenerateRequest):
    session_id = req.session_id
    history = memory_manager.load_history(session_id)
    
    # Init agents
    generator = GeneratorAgent()
    critic = CriticAgent()
    
    # 1. GENERATOR PHASE
    print(f"\n--- Generator Phase for {session_id} ---")
    gen_result_str = generator.generate(req.user_prompt, req.data_profile)
    
    try:
        if "```json" in gen_result_str:
            clean = gen_result_str.split("```json")[1].split("```")[0].strip()
        else:
            clean = gen_result_str
        gen_result = json.loads(clean)
    except Exception:
        gen_result = {
            "thought_process": "Fallback thought",
            "rag_status": "failed",
            "code": gen_result_str,
            "insight": "Failed to parse generator output."
        }
        
    rag_status = gen_result.get("rag_status", "success")
    
    # 1.5 DECOMPOSER / EXPERT FALLBACK PHASE
    if rag_status == "failed":
        print(f"\n--- Sparse Knowledge Detected. Initializing Advanced Pipeline for {session_id} ---")
        decomposer = TaskDecomposerAgent()
        expert = ExpertAgent()
        
        # Decompose & Retrieve
        decomp_result = decomposer.decompose_and_retrieve(req.user_prompt)
        sub_tasks = decomp_result.get("sub_tasks", [])
        synthesized_rules = decomp_result.get("synthesized_rules", "")
        
        # Expert Architectural Design
        expert_result = expert.architect_design(req.user_prompt, req.data_profile, synthesized_rules)
        architectural_plan = expert_result.get("architectural_plan", "")
        glyph_design = expert_result.get("glyph_design_specs", "")
        
        # Rerun Generator with Deep Context
        print(f"\n--- Re-running Generator with Expert Context ---")
        deep_prompt = f"{req.user_prompt}\n\nEXPERT ARCHITECTURAL PLAN:\n{architectural_plan}\n\nGLYPH & PATTERN DESIGN SPECS:\n{glyph_design}\n\nSYNTHESIZED RULESET:\n{synthesized_rules}"
        
        gen_result_str = generator.generate(deep_prompt, req.data_profile)
        
        try:
            if "```json" in gen_result_str:
                clean = gen_result_str.split("```json")[1].split("```")[0].strip()
            else:
                clean = gen_result_str
            gen_result = json.loads(clean)
        except Exception:
            gen_result["code"] = gen_result_str

    code = gen_result.get("code", "")
    insight = gen_result.get("insight", "")
    
    # 2. CRITIC PHASE
    print(f"\n--- Critic Phase for {session_id} ---")
    critique = critic.evaluate(req.user_prompt, code)
    
    passed = critique.get("passed", True)
    feedback = critique.get("feedback", "")
    score = critique.get("score", 100)
    
    if not passed:
        # Simple iterative healing - we ask generator to fix it once.
        print("\n--- Auto Healing Phase ---")
        fix_prompt = f"The critic rejected your code. Feedback: {feedback}. Please fix the code. Return the same JSON format."
        memory_manager.add_message(session_id, "user", fix_prompt)
        
        fixed_result_str = generator.generate(fix_prompt, req.data_profile)
        try:
            if "```json" in fixed_result_str:
                clean = fixed_result_str.split("```json")[1].split("```")[0].strip()
            else:
                clean = fixed_result_str
            fixed_result = json.loads(clean)
            code = fixed_result.get("code", code)
            insight = fixed_result.get("insight", insight)
        except Exception:
            pass
            
    # Save to memory
    memory_manager.add_message(session_id, "user", req.user_prompt)
    memory_manager.add_message(session_id, "assistant", json.dumps({
        "code": code,
        "insight": insight,
        "critic_score": score
    }))
    
    return ChatResponse(
        code=code,
        insight=insight,
        critic_score=score,
        critic_feedback=feedback
    )

@app.get("/health")
def health():
    return {"status": "ok", "mode": "multi-agent-mcp"}

@app.post("/lint")
def lint_visualization(req: LintRequest):
    engine = get_constraint_engine()
    # Profile data and infer task
    profile = engine.analyze_data(req.data)
    task = engine.infer_task(req.query)
    
    # Evaluate constraints
    report = engine.evaluate_constraints(req.viz_spec, profile, task)
    
    return {
        "hard_violations": [v.__dict__ for v in report.hard_violations],
        "soft_violations": [v.__dict__ for v in report.soft_violations],
        "score": report.design_quality_score
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
