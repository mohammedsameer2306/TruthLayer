"""
TruthLayer Configuration
Central config for all platform constants, thresholds, and settings.
"""

import os
from pathlib import Path

# ─────────────────────────────────────────────
#  Paths
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
UPLOADS_DIR = BASE_DIR / "uploads"
REPORTS_DIR = BASE_DIR / "reports"
MODELS_DIR = BASE_DIR / "models"
ASSETS_DIR = BASE_DIR / "assets"
DB_PATH = BASE_DIR / "database" / "truthlayer.db"

for d in [UPLOADS_DIR, REPORTS_DIR, MODELS_DIR]:
    d.mkdir(exist_ok=True)

# ─────────────────────────────────────────────
#  Platform Identity
# ─────────────────────────────────────────────
PLATFORM_NAME = "TruthLayer"
PLATFORM_VERSION = "2.0.0"
PLATFORM_TAGLINE = "AI Authenticity & Digital Forensics Platform"

# ─────────────────────────────────────────────
#  Analysis Thresholds
# ─────────────────────────────────────────────
TRUST_THRESHOLDS = {
    "AUTHENTIC":    (68, 100),   # green — calibrated with ML + forensics
    "SUSPICIOUS":   (38, 67),    # amber
    "MANIPULATED":  (0,  37),    # red
}

RISK_LEVELS = {
    "LOW":      (0, 30),
    "MEDIUM":   (31, 60),
    "HIGH":     (61, 85),
    "CRITICAL": (86, 100),
}

# ─────────────────────────────────────────────
#  Supported Media
# ─────────────────────────────────────────────
SUPPORTED_IMAGES = [".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"]
SUPPORTED_VIDEOS = [".mp4", ".avi", ".mov", ".mkv", ".webm"]
SUPPORTED_AUDIO  = [".mp3", ".wav", ".flac", ".ogg", ".m4a"]
MAX_UPLOAD_MB    = 200

# ─────────────────────────────────────────────
#  UI Design Tokens (mirrors CSS variables)
# ─────────────────────────────────────────────
COLORS = {
    "bg_deep":       "#04060F",
    "bg_panel":      "#080C1A",
    "bg_card":       "#0C1224",
    "accent_cyan":   "#00D4FF",
    "accent_green":  "#00FF88",
    "accent_red":    "#FF2D55",
    "accent_amber":  "#FFB800",
    "accent_purple": "#BD00FF",
    "text_primary":  "#E8F4FD",
    "text_muted":    "#5A7A9A",
    "border":        "#1A2A4A",
    "glow_cyan":     "rgba(0, 212, 255, 0.15)",
    "glow_red":      "rgba(255, 45, 85, 0.15)",
}

# ─────────────────────────────────────────────
#  Trust Score Weights (per media type — sums to 1.0)
# ─────────────────────────────────────────────
TRUST_WEIGHTS_IMAGE = {
    "ai_ml_detection":      0.30,
    "face_analysis":        0.12,
    "noise_analysis":       0.12,
    "spectral_analysis":    0.12,
    "texture_analysis":     0.08,
    "metadata_integrity":   0.10,
    "compression_analysis": 0.06,
    "ela_analysis":         0.05,
    "heatmap_analysis":     0.05,
}

TRUST_WEIGHTS_VIDEO = {
    "temporal_analysis":    0.26,
    "noise_analysis":       0.22,
    "ela_analysis":         0.20,
    "face_analysis":        0.18,
    "metadata_integrity":   0.14,
}

TRUST_WEIGHTS_AUDIO = {
    "noise_analysis":       0.26,
    "face_analysis":        0.24,
    "compression_analysis": 0.22,
    "ela_analysis":         0.14,
    "metadata_integrity":   0.14,
}

# Default fallback
TRUST_WEIGHTS = TRUST_WEIGHTS_IMAGE

# ─────────────────────────────────────────────
#  Heatmap Settings
# ─────────────────────────────────────────────
HEATMAP_COLORMAP = "RdYlGn_r"   # red = suspicious, green = authentic
HEATMAP_ALPHA    = 0.6
ELA_SCALE        = 10            # ELA amplification factor
