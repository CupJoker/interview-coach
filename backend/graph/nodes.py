"""
LangGraph nodes for the interview analysis agent.
Each node is a pure function: (state) -> partial_state_update.
"""

import json
import sys
import os

from langchain_openai import ChatOpenAI

# Add parent dir to path so we can import sibling modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from transcriber import transcribe as whisper_transcribe
from audio_utils import preprocess_audio, cleanup_temp_files
from prompts import (
    extract_qa_prompt,
    feedback_prompt,
    review_prompt,
    learning_plan_prompt,
)
from .state import InterviewState


# ─── Provider defaults ─────────────────────────────────────────────

PROVIDER_DEFAULTS = {
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
    },
    "siliconflow": {
        "base_url": "https://api.siliconflow.cn/v1",
        "model": "Pro/deepseek-ai/DeepSeek-V3",
    },
    "bailian": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
    },
}


def _get_llm(state: InterviewState) -> ChatOpenAI:
    """Build ChatOpenAI instance from state's provider config."""
    provider = state.get("llm_provider", "openai")
    cfg = PROVIDER_DEFAULTS.get(provider, PROVIDER_DEFAULTS["openai"])
    
    base_url = state.get("llm_base_url") or cfg["base_url"]
    model = state.get("llm_model") or cfg["model"]
    api_key = state["api_key"]
    
    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=0.3,
    )


def _parse_json_response(text: str) -> dict:
    """Robust JSON parsing from LLM responses."""
    text = text.strip()
    # Remove markdown code fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:]) if lines[0].startswith("```") else text
        if text.endswith("```"):
            text = text[:-3]
    return json.loads(text)


# ─── Node 1: Transcribe ────────────────────────────────────────────

def transcribe_node(state: InterviewState) -> dict:
    """Preprocess audio and run Whisper transcription."""
    audio_path = state["audio_path"]
    
    # Preprocess
    wav_path = preprocess_audio(audio_path, denoise=True)
    
    # Transcribe
    result = whisper_transcribe(
        wav_path,
        model_name=state.get("model_name", "medium"),
        language="zh",
    )
    
    # Cleanup converted files (keep original)
    cleanup_temp_files(wav_path)
    
    return {
        "transcript": result["text"],
        "transcript_segments": result["segments"],
        "current_step": "transcribe",
        "progress": 0.2,
    }


# ─── Node 2: Extract Q&A ──────────────────────────────────────────

def extract_qa_node(state: InterviewState) -> dict:
    """Use LLM to extract question-answer pairs from the transcript."""
    llm = _get_llm(state)
    
    system, user = extract_qa_prompt(
        state["transcript"],
        state.get("position", ""),
        state.get("company", ""),
    )
    
    response = llm.invoke([
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    
    data = _parse_json_response(response.content)
    qa_pairs = data.get("qa_pairs", [])
    
    return {
        "qa_pairs": qa_pairs,
        "current_step": "extract_qa",
        "progress": 0.4,
    }


# ─── Node 3: Generate Feedback ─────────────────────────────────────

def feedback_node(state: InterviewState) -> dict:
    """Generate professional feedback for each Q&A pair."""
    llm = _get_llm(state)
    qa_pairs = state.get("qa_pairs", [])
    
    feedback_list = []
    
    for i, qa in enumerate(qa_pairs):
        system, user = feedback_prompt(
            qa.get("question", ""),
            qa.get("answer", ""),
            state.get("position", ""),
        )
        
        response = llm.invoke([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ])
        
        feedback = _parse_json_response(response.content)
        feedback["qa_id"] = qa.get("id", i + 1)
        feedback_list.append(feedback)
    
    # Merge feedback into qa_pairs
    enriched_qa = []
    for qa, fb in zip(qa_pairs, feedback_list):
        qa_copy = dict(qa)
        qa_copy["feedback"] = fb
        enriched_qa.append(qa_copy)
    
    return {
        "feedback_list": feedback_list,
        "qa_pairs": enriched_qa,
        "current_step": "feedback",
        "progress": 0.6,
    }


# ─── Node 4: Review ────────────────────────────────────────────────

def review_node(state: InterviewState) -> dict:
    """Generate comprehensive post-interview review."""
    llm = _get_llm(state)
    
    # Format all feedback as text
    feedback_text = ""
    for fb in state.get("feedback_list", []):
        feedback_text += json.dumps(fb, ensure_ascii=False) + "\n"
    
    system, user = review_prompt(
        feedback_text,
        state.get("position", ""),
        state.get("company", ""),
    )
    
    response = llm.invoke([
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    
    review = _parse_json_response(response.content)
    
    return {
        "review": review,
        "current_step": "review",
        "progress": 0.8,
    }


# ─── Node 5: Learning Plan ─────────────────────────────────────────

def learning_plan_node(state: InterviewState) -> dict:
    """Generate a structured learning plan based on weaknesses."""
    llm = _get_llm(state)
    
    # Extract weaknesses from review
    weaknesses = state.get("review", {}).get("critical_weaknesses", [])
    weakness_text = json.dumps(weaknesses, ensure_ascii=False)
    
    system, user = learning_plan_prompt(
        weakness_text,
        state.get("position", ""),
    )
    
    response = llm.invoke([
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    
    learning_plan = _parse_json_response(response.content)
    
    return {
        "learning_plan": learning_plan,
        "current_step": "learning_plan",
        "progress": 1.0,
    }
