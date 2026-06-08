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
from fastapi.responses import HTMLResponse
from sse_starlette.sse import EventSourceResponse

from graph import create_workflow, InterviewState
from exporter import export_markdown, export_pdf
from print_template import generate_print_html
from config import get_api_key, get_configured_providers, get_output_dir
from session_store import SessionStore

app = FastAPI(title="Interview Coach API", version="0.1.0")

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# File-backed session store (survives restarts)
store = SessionStore()
sessions_lock = threading.Lock()

UPLOAD_DIR = Path(tempfile.gettempdir()) / "interview-coach-uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

OUTPUT_DIR = get_output_dir()


# ─── Routes ────────────────────────────────────────────────────────

@app.get("/api/config")
async def get_config():
    """Return backend config that the frontend needs to know."""
    return {
        "output_dir": os.path.abspath(OUTPUT_DIR),
    }


@app.get("/api/providers")
async def list_providers():
    """Return list of providers with pre-configured API keys."""
    return {"providers": get_configured_providers()}


@app.post("/api/upload")
async def upload_audio(
    file: UploadFile = File(...),
    position: str = Form(""),
    company: str = Form(""),
    whisper_model: str = Form("medium"),
    llm_provider: str = Form("openai"),
    llm_model: str = Form(""),
    llm_base_url: str = Form(""),
):
    """Upload an audio or text file and create a new analysis session.
    - Audio (.wav/.mp3/.m4a/etc): will be transcribed with Paraformer
    - Text (.txt/.md): skip transcription, use text directly as transcript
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
    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else "wav"
    file_bytes = await file.read()

    # Detect file type
    text_exts = {"txt", "md", "markdown"}
    is_text = ext in text_exts
    audio_path = ""
    pre_transcript = ""

    if is_text:
        # Text file: read transcript directly, no audio path
        pre_transcript = file_bytes.decode("utf-8", errors="replace")
    else:
        # Audio file: save to temp dir for transcription
        file_path = UPLOAD_DIR / f"{session_id}.{ext}"
        file_path.write_bytes(file_bytes)
        audio_path = str(file_path)

    session_data = {
        "state": {
            "audio_path": audio_path,
            "pre_transcript": pre_transcript,
            "original_filename": file.filename or "recording",
            "position": position,
            "company": company,
            "api_key": api_key,
            "whisper_model": whisper_model,
            "llm_provider": llm_provider,
            "llm_model": llm_model,
            "llm_base_url": llm_base_url,
        },
        "result": None,
        "status": "pending",
    }
    store.set(session_id, session_data)

    # Also keep events queue in memory (can't serialize asyncio.Queue)
    with sessions_lock:
        if not hasattr(store, '_events'):
            store._events = {}
        store._events[session_id] = asyncio.Queue()

    return {
        "session_id": session_id,
        "filename": file.filename,
        "file_type": "text" if is_text else "audio",
    }


@app.get("/api/analyze/{session_id}")
async def analyze_stream(session_id: str):
    """SSE endpoint — streams analysis progress events."""
    session = store.get(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    with sessions_lock:
        queue = store._events.get(session_id) if hasattr(store, '_events') else None

    if not queue:
        raise HTTPException(status_code=500, detail="Event queue not found")

    if session["status"] == "pending":
        session["status"] = "running"
        store.set(session_id, session)
        threading.Thread(
            target=_run_analysis,
            args=(session_id,),
            daemon=True,
        ).start()

    async def event_generator():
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
    session = store.get(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.get("result"):
        raise HTTPException(status_code=404, detail="分析尚未完成或无结果")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    md_path = export_markdown(session["result"], OUTPUT_DIR)

    if format == "pdf":
        try:
            pdf_path = export_pdf(md_path)
            return {"file": pdf_path, "format": "pdf"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    return {"file": md_path, "format": "markdown"}


@app.get("/api/print/{session_id}")
async def print_report(session_id: str):
    """Return a styled HTML page suitable for browser printing / Save as PDF."""
    session = store.get(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.get("result"):
        raise HTTPException(status_code=404, detail="分析尚未完成或无结果")

    html = generate_print_html(session["result"])
    return HTMLResponse(content=html)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# ─── Background Analysis ───────────────────────────────────────────

def _run_analysis(session_id: str):
    """Run the LangGraph agent in a background thread, pushing events to queue."""
    session = store.get(session_id)
    if not session:
        return
    state_data = session["state"]

    with sessions_lock:
        queue = store._events.get(session_id) if hasattr(store, '_events') else None

    if not queue:
        return

    async def push_event(event_type: str, data: dict):
        await queue.put({"type": event_type, "data": data})

    loop = asyncio.new_event_loop()

    try:
        workflow = create_workflow()

        # Use whisper_model from state (default medium if not set)
        whisper_model = state_data.get("whisper_model", "medium")

        initial_state: InterviewState = {
            "audio_path": state_data.get("audio_path", ""),
            "pre_transcript": state_data.get("pre_transcript", ""),
            "original_filename": state_data.get("original_filename", "recording"),
            "position": state_data.get("position", ""),
            "company": state_data.get("company", ""),
            "api_key": state_data.get("api_key", ""),
            "model_name": whisper_model,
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
                    event_data["status"] = "已读取文本内容，跳过转写" if state_data.get("pre_transcript") else "音频转写完成"
                elif node_name == "extract_qa":
                    event_data["qa_pairs"] = node_out.get("qa_pairs", [])
                    qa_count = len(node_out.get("qa_pairs", []))
                    event_data["status"] = f"已提取 {qa_count} 组问答"
                elif node_name == "feedback":
                    qa_pairs = node_out.get("qa_pairs", [])
                    total = len(qa_pairs)
                    for fi in range(total):
                        loop.run_until_complete(push_event("step", {
                            "step": "feedback",
                            "progress": 0.4 + (fi + 1) / total * 0.2,
                            "status": f"正在分析第 {fi+1}/{total} 组问答...",
                            "qa_pairs": qa_pairs[:fi+1],
                        }))
                    event_data["qa_pairs"] = qa_pairs
                    event_data["status"] = f"已完成 {total} 组问答分析"
                elif node_name == "review":
                    event_data["review"] = node_out.get("review", {})
                    event_data["status"] = "综合评估完成"
                elif node_name == "learning_plan":
                    event_data["learning_plan"] = node_out.get("learning_plan", {})
                    event_data["status"] = "学习计划生成完成"

                loop.run_until_complete(push_event("step", event_data))

                # Persist partial result after each node (survives server reload)
                partial_result = {
                    "transcript": accumulated.get("transcript", ""),
                    "qa_pairs": accumulated.get("qa_pairs", []),
                    "review": accumulated.get("review", {}),
                    "learning_plan": accumulated.get("learning_plan", {}),
                    "position": state_data.get("position", ""),
                    "company": state_data.get("company", ""),
                }
                store.update(session_id, {"result": partial_result, "status": f"running_{node_name}"})

        loop.run_until_complete(push_event("done", {"message": "Analysis complete"}))

    except Exception as e:
        store.update(session_id, {"status": "error"})
        loop.run_until_complete(push_event("error", {"message": str(e)}))
    finally:
        loop.close()


# ─── Entry Point ───────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
