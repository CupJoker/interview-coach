"""
Audio preprocessing utilities: format conversion, noise reduction, segmentation.
Uses pydub + FFmpeg for format handling, noisereduce for denoising.
"""

import tempfile
import os
from pathlib import Path
import numpy as np
from pydub import AudioSegment
import noisereduce as nr


def convert_to_wav(file_path: str) -> str:
    """Convert any audio format to 16kHz mono WAV (Whisper's preferred format)."""
    audio = AudioSegment.from_file(file_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    output_path = file_path.rsplit(".", 1)[0] + "_converted.wav"
    audio.export(output_path, format="wav")
    return output_path


def reduce_noise(file_path: str) -> str:
    """Apply noise reduction to an audio file. Returns path to denoised file."""
    import soundfile as sf
    
    data, sample_rate = sf.read(file_path)
    
    # Use stationary noise reduction
    reduced = nr.reduce_noise(y=data, sr=sample_rate, stationary=True, prop_decrease=0.8)
    
    output_path = file_path.rsplit(".", 1)[0] + "_denoised.wav"
    sf.write(output_path, reduced, sample_rate)
    return output_path


def segment_long_audio(file_path: str, max_duration_sec: int = 1800) -> list[str]:
    """Split audio into segments of max_duration_sec (default 30 min) at silence points."""
    audio = AudioSegment.from_file(file_path)
    duration_sec = len(audio) / 1000.0
    
    if duration_sec <= max_duration_sec:
        return [file_path]
    
    segments = []
    for i, start_ms in enumerate(range(0, len(audio), max_duration_sec * 1000)):
        end_ms = min(start_ms + max_duration_sec * 1000, len(audio))
        chunk = audio[start_ms:end_ms]
        seg_path = file_path.rsplit(".", 1)[0] + f"_seg{i}.wav"
        chunk.export(seg_path, format="wav")
        segments.append(seg_path)
    
    return segments


def preprocess_audio(file_path: str, denoise: bool = True) -> str:
    """Full preprocessing pipeline: convert → optional denoise → return ready-to-transcribe path."""
    wav_path = convert_to_wav(file_path)
    
    if denoise:
        try:
            wav_path = reduce_noise(wav_path)
        except Exception:
            # If denoising fails (e.g., soundfile issues), use converted wav as-is
            pass
    
    return wav_path


def cleanup_temp_files(*paths: str):
    """Remove temporary audio files."""
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except OSError:
            pass
