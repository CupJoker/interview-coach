"""
Shared state definition for the interview analysis LangGraph workflow.
"""

from typing import TypedDict, Optional, Any


class QAPair(TypedDict, total=False):
    id: int
    question: str
    answer: str
    category: str
    feedback: Optional[dict]


class Review(TypedDict, total=False):
    overall_score: Optional[int]
    summary: str
    top_strengths: list[str]
    critical_weaknesses: list[dict]
    category_scores: dict[str, Optional[int]]


class LearningPlan(TypedDict, total=False):
    focus_areas: list[str]
    weekly_plan: list[dict]
    recommended_resources: list[dict]


class InterviewState(TypedDict):
    """State that flows through the interview analysis agent graph."""
    # Input
    audio_path: str
    pre_transcript: str       # If uploaded as text, skip transcription
    original_filename: str    # Original filename (for saving transcript .md)
    position: str
    company: str
    api_key: str
    model_name: str  # ASR model
    
    # LLM provider config
    llm_provider: str       # "openai" | "deepseek" | "siliconflow" | "bailian" | "custom"
    llm_model: str          # e.g. "gpt-4o", "deepseek-chat", "qwen-plus"
    llm_base_url: str       # custom API endpoint
    
    # Intermediate results
    transcript: str
    transcript_segments: list[dict]
    qa_pairs: list[dict]  # list of QAPair
    feedback_list: list[dict]
    
    # Final results
    review: dict  # Review
    learning_plan: dict  # LearningPlan
    
    # Progress tracking
    current_step: str
    progress: float  # 0.0 to 1.0
    error: Optional[str]
