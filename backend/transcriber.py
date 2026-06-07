"""
Whisper-based audio transcription with MPS acceleration for Apple Silicon.
"""

import whisper
from typing import Callable, Optional


_model = None


def _load_model(model_name: str = "medium") -> whisper.Whisper:
    """Lazy-load and cache the Whisper model."""
    global _model
    if _model is None:
        _model = whisper.load_model(model_name)
    return _model


def transcribe(
    audio_path: str,
    model_name: str = "medium",
    language: str = "zh",
    progress_callback: Optional[Callable[[str, float], None]] = None,
) -> dict:
    """
    Transcribe audio file to text.
    
    Args:
        audio_path: Path to audio file (should be 16kHz mono WAV)
        model_name: Whisper model size (tiny/base/small/medium/large)
        language: Language code (zh for Chinese, en for English)
        progress_callback: Optional callback(status_msg, progress_0_to_1)
    
    Returns:
        dict with keys: text (full transcript), segments (list of {start, end, text})
    """
    model = _load_model(model_name)
    
    if progress_callback:
        progress_callback("Loading Whisper model...", 0.1)
    
    result = model.transcribe(
        audio_path,
        language=language,
        verbose=False,
        fp16=False,  # MPS works better with fp32
    )
    
    if progress_callback:
        progress_callback("Transcription complete", 1.0)
    
    return {
        "text": result["text"].strip(),
        "segments": [
            {"start": seg["start"], "end": seg["end"], "text": seg["text"].strip()}
            for seg in result.get("segments", [])
        ],
    }
