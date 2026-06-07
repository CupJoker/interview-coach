"""
FastAPI application — interview coach backend.
Routes: upload audio, SSE analysis stream, export reports, list configured providers.
"""

import asyncio
import json
import os
import uuid
import tempfile
import threading
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

from graph import create_workflow, InterviewState
from exporter import export_markdown, export_pdf
from config import get_api_key, get_configured_providers

app = FastAPI(title="Interview Coach API", version="0.1.0")

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store
sessions: dict[str, dict] = {}
sessions_lock = threading.Lock()

UPLOAD_DIR = Path(tempfile.gettempdir()) / "interview-coach-uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


# ─── Routes ────────────────────────────────────────────────────────

@app.get("/api/providers")
async def list_providers():
    """Return list of providers with pre-configured API keys."""
    return {"providers": get_configured_providers()}


@app.post("/api/upload")
async def upload_audio(
    file: UploadFile = File(...),
    position: str = Form(""),
    company: str = Form(""),
    model_name: str = Form("base"),
    llm_provider: str = Form("openai"),
    llm_model: str = Form(""),
    llm_base_url: str = Form(""),
):
    """Upload an audio file and create a new analysis session.
    API key is read from backend config, never from the frontend."""
    
    # Read API key from backend config
    api_key = get_api_key(llm_provider)
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail=f"No API key configured for provider '{llm_provider}'. "
                   f"Set the corresponding environment variable on the backend."
        )
    
    session_id = str(uuid.uuid4())

    # Save uploaded file
    ext = file.filename.rsplit(".", 1)[-1] if file.filename and "." in file.filename else "wav"
    file_path = UPLOAD_DIR / f"{session_id}.{ext}"
    content = await file.read()
    file_path.write_bytes(content)

    with sessions_lock:
        sessions[session_id] = {
            "state": {
                "audio_path": str(file_path),
                "position": position,
                "company": company,
                "api_key": api_key,
                "model_name": model_name,
                "llm_provider": llm_provider,
                "llm_model": llm_model,
                "llm_base_url": llm_base_url,
            },
            "result": None,
            "events": asyncio.Queue(),
            "status": "pending",
        }

    return {"session_id": session_id, "filename": file.filename}


@app.get("/api/analyze/{session_id}")
async def analyze_stream(session_id: str):
    """SSE endpoint — streams analysis progress events."""
    with sessions_lock:
        session = sessions.get(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session["status"] == "pending":
        session["status"] = "running"
        threading.Thread(
            target=_run_analysis,
            args=(session_id,),
            daemon=True,
        ).start()

    async def event_generator():
        queue: asyncio.Queue = session["events"]
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=300)
                yield {
                    "event": event.get("type", "message"),
                    "data": json.dumps(event.get("data", {}), ensure_ascii=False),
                }
                if event.get("type") in ("done", "error"):
                    break
            except asyncio.TimeoutError:
                yield {"event": "ping", "data": "{}"}

    return EventSourceResponse(event_generator())


@app.get("/api/export/{session_id}")
async def export_report(session_id: str, format: str = Query("md")):
    """Export the analysis report as Markdown or PDF."""
    with sessions_lock:
        session = sessions.get(session_id)

    if not session or not session.get("result"):
        raise HTTPException(status_code=404, detail="Session or results not found")

    output_dir = os.path.join(os.path.dirname(__file__), "..", "outputs")
    md_path = export_markdown(session["result"], output_dir)

    if format == "pdf":
        try:
            pdf_path = export_pdf(md_path)
            return {"file": pdf_path, "format": "pdf"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    return {"file": md_path, "format": "markdown"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# ─── Background Analysis ───────────────────────────────────────────

def _run_analysis(session_id: str):
    """Run the LangGraph agent in a background thread, pushing events to queue."""
    with sessions_lock:
        session = sessions.get(session_id)
        if not session:
            return
        state_data = session["state"]
        queue = session["events"]

    async def push_event(event_type: str, data: dict):
        await queue.put({"type": event_type, "data": data})

    loop = asyncio.new_event_loop()

    try:
        workflow = create_workflow()

        initial_state: InterviewState = {
            "audio_path": state_data.get("audio_path", ""),
            "position": state_data.get("position", ""),
            "company": state_data.get("company", ""),
            "api_key": state_data.get("api_key", ""),
            "model_name": state_data.get("model_name", "medium"),
            "llm_provider": state_data.get("llm_provider", "openai"),
            "llm_model": state_data.get("llm_model", ""),
            "llm_base_url": state_data.get("llm_base_url", ""),
            "transcript": "",
            "transcript_segments": [],
            "qa_pairs": [],
            "feedback_list": [],
            "review": {},
            "learning_plan": {},
            "current_step": "starting",
            "progress": 0.0,
            "error": None,
        }

        accumulated = dict(initial_state)
        for step_output in workflow.stream(initial_state):
            for node_name, node_out in step_output.items():
                accumulated.update(node_out)

                event_data = {
                    "step": node_name,
                    "progress": node_out.get("progress", 0),
                }

                if node_name == "transcribe":
                    event_data["transcript"] = node_out.get("transcript", "")
                elif node_name == "extract_qa":
                    event_data["qa_pairs"] = node_out.get("qa_pairs", [])
                elif node_name == "feedback":
                    event_data["qa_pairs"] = node_out.get("qa_pairs", [])
                elif node_name == "review":
                    event_data["review"] = node_out.get("review", {})
                elif node_name == "learning_plan":
                    event_data["learning_plan"] = node_out.get("learning_plan", {})

                loop.run_until_complete(push_event("step", event_data))

        with sessions_lock:
            sessions[session_id]["result"] = {
                "transcript": accumulated.get("transcript", ""),
                "qa_pairs": accumulated.get("qa_pairs", []),
                "review": accumulated.get("review", {}),
                "learning_plan": accumulated.get("learning_plan", {}),
                "position": state_data.get("position", ""),
                "company": state_data.get("company", ""),
            }
            sessions[session_id]["status"] = "done"

        loop.run_until_complete(push_event("done", {"message": "Analysis complete"}))

    except Exception as e:
        with sessions_lock:
            sessions[session_id]["status"] = "error"
        loop.run_until_complete(push_event("error", {"message": str(e)}))
    finally:
        loop.close()


# ─── Entry Point ───────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
