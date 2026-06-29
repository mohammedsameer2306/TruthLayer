"""
TruthLayer — Utility Helpers
"""
from __future__ import annotations
import hashlib, time
from pathlib import Path
from functools import wraps
import numpy as np
from PIL import Image


def get_file_hash(path, algo="sha256"):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def human_size(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def resize_for_display(img: Image.Image, max_dim: int = 800) -> Image.Image:
    w, h = img.size
    if max(w, h) <= max_dim:
        return img
    scale = max_dim / max(w, h)
    return img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)


def normalize_array(arr: np.ndarray) -> np.ndarray:
    mn, mx = arr.min(), arr.max()
    if mx - mn < 1e-8:
        return np.zeros_like(arr, dtype=np.float32)
    return ((arr - mn) / (mx - mn)).astype(np.float32)


def clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def timeit(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        t0     = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"[TruthLayer] {func.__name__} → {(time.perf_counter()-t0)*1000:.1f}ms")
        return result
    return wrapper


def score_to_risk_label(score: float) -> str:
    if score >= 86: return "CRITICAL"
    if score >= 61: return "HIGH"
    if score >= 31: return "MEDIUM"
    return "LOW"


def invert_score(score: float) -> float:
    return round(clamp(100.0 - score), 1)


def weighted_average(values: list, weights: list) -> float:
    total_w = sum(weights)
    if total_w < 1e-8:
        return sum(values) / len(values) if values else 0.0
    return sum(v * w for v, w in zip(values, weights)) / total_w


def truncate(text: str, max_len: int = 60) -> str:
    return text if len(text) <= max_len else text[:max_len - 3] + "..."
