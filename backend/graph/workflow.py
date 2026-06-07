"""
LangGraph workflow builder for the interview analysis agent.
Compiles a StateGraph with 5 sequential nodes.
"""

from langgraph.graph import StateGraph, END
from .state import InterviewState
from .nodes import (
    transcribe_node,
    extract_qa_node,
    feedback_node,
    review_node,
    learning_plan_node,
)


def create_workflow() -> StateGraph:
    """Build and compile the interview analysis agent graph.
    
    Flow:
        transcribe → extract_qa → feedback → review → learning_plan → END
    """
    builder = StateGraph(InterviewState)
    
    # Add nodes
    builder.add_node("transcribe", transcribe_node)
    builder.add_node("extract_qa", extract_qa_node)
    builder.add_node("feedback", feedback_node)
    builder.add_node("review", review_node)
    builder.add_node("learning_plan", learning_plan_node)
    
    # Set entry point
    builder.set_entry_point("transcribe")
    
    # Wire sequential edges
    builder.add_edge("transcribe", "extract_qa")
    builder.add_edge("extract_qa", "feedback")
    builder.add_edge("feedback", "review")
    builder.add_edge("review", "learning_plan")
    builder.add_edge("learning_plan", END)
    
    return builder.compile()
