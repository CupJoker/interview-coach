"""
FunASR Paraformer — Chinese-optimized ASR with built-in VAD and punctuation.
Lazy-loads model on first use, caches in memory for subsequent calls.
Uses MPS (Apple GPU) for fast inference on M-series chips.
"""

import time
from typing import Callable, Optional
from funasr import AutoModel

# Singleton
_model = None


def transcribe(
    audio_path: str,
    model_name: str = "paraformer-large",
    language: str = "zh",
    progress_callback: Optional[Callable[[str, float], None]] = None,
) -> dict:
    """
    Transcribe audio to text using FunASR Paraformer.
    First call loads model (~15s), stays cached for subsequent calls.
    """
    global _model

    # ── Load model (once) ─────────────────────────────────────
    if _model is None:
        t0 = time.time()
        if progress_callback:
            progress_callback("加载 Paraformer 模型（首次约15秒）...", 0.03)

        _model = AutoModel(
            model="iic/speech_paraformer-large-vad-punc_asr_nat-zh-cn-16k-common-vocab8404-pytorch",
            vad_model="fsmn-vad",
            punc_model="ct-punc",
            device="mps",          # Apple GPU
            disable_pbar=True,
            disable_update=True,
        )
        if progress_callback:
            progress_callback(f"模型加载完成 ({time.time()-t0:.0f}s)，开始转写...", 0.08)

    # ── Transcribe ────────────────────────────────────────────
    if progress_callback:
        progress_callback("正在转写音频（MPS 加速）...", 0.10)

    t0 = time.time()
    result = _model.generate(input=audio_path)
    elapsed = time.time() - t0

    if progress_callback:
        progress_callback(f"转写完成 ({elapsed:.0f}s)", 1.0)
    else:
        print(f"[FunASR] Transcription: {elapsed:.1f}s")

    if not result or len(result) == 0:
        return {"text": "", "segments": []}

    r = result[0]
    full_text = r.get("text", "")

    sentences = r.get("sentences", [])
    segments = []
    if sentences:
        for sent in sentences:
            segments.append({
                "start": round(sent.get("start", 0) / 1000.0, 2),
                "end": round(sent.get("end", 0) / 1000.0, 2),
                "text": sent.get("text", "").strip(),
            })
    else:
        segments.append({"start": 0, "end": 0, "text": full_text})

    return {"text": full_text.strip(), "segments": segments}
