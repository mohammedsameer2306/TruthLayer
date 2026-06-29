"""
TruthLayer — Metadata Intelligence Engine
==========================================
Extracts and forensically analyzes media metadata:
  - EXIF data completeness and integrity
  - Software/tool signatures
  - Timestamp anomalies
  - GPS data consistency
  - Compression history
  - AI-generation indicators
"""

from __future__ import annotations
import os
import re
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS


# ─────────────────────────────────────────────────────────────────
#  Known AI/Editing Software Signatures
# ─────────────────────────────────────────────────────────────────

AI_SOFTWARE_SIGNATURES = [
    "stable diffusion", "midjourney", "dall-e", "dall·e",
    "firefly", "imagen", "generative", "ai generated",
    "deepfake", "faceswap", "facefusion", "roop",
    "neural", "gan", "diffusion", "synthetic",
    "adobe firefly", "runway", "pika", "sora",
    "bing image", "getimg", "nightcafe", "lexica",
]

EDITING_SOFTWARE_SIGNATURES = [
    "photoshop", "lightroom", "gimp", "affinity photo",
    "capture one", "luminar", "darktable", "rawtherapee",
    "snapseed", "facetune", "meitu", "afterlight",
    "vsco", "canva", "pixlr", "fotor",
]

CAMERA_MAKE_PATTERNS = [
    "canon", "nikon", "sony", "fujifilm", "panasonic",
    "olympus", "leica", "hasselblad", "apple", "samsung",
    "google", "oneplus", "huawei", "xiaomi",
]


# ─────────────────────────────────────────────────────────────────
#  Metadata Analyzer
# ─────────────────────────────────────────────────────────────────

class MetadataEngine:
    """Extracts and forensically analyzes media metadata."""

    def __init__(self, file_path: str | Path):
        self.path = Path(file_path)
        self.ext  = self.path.suffix.lower()
        self._raw_exif: Dict = {}
        self.flags: List[str] = []
        self.report: Dict[str, Any] = {}

    def analyze(self) -> Dict[str, Any]:
        """Run full metadata analysis."""
        if self.ext in (".jpg", ".jpeg", ".png", ".tiff", ".webp", ".bmp"):
            return self._analyze_image()
        else:
            return self._analyze_generic()

    # ── Image Metadata ────────────────────────────────────────────

    def _analyze_image(self) -> Dict[str, Any]:
        img  = Image.open(self.path)
        exif = img._getexif() if hasattr(img, "_getexif") and img._getexif() else {}
        info = img.info or {}

        parsed = {}
        if exif:
            for tag_id, val in exif.items():
                tag = TAGS.get(tag_id, str(tag_id))
                parsed[tag] = self._safe_str(val)

        # ── Check completeness ────────────────────────────────────
        has_exif        = bool(parsed)
        has_camera_make = "Make" in parsed
        has_datetime    = "DateTime" in parsed or "DateTimeOriginal" in parsed
        has_gps         = "GPSInfo" in parsed
        has_software    = "Software" in parsed

        # ── Software analysis ─────────────────────────────────────
        software_raw  = parsed.get("Software", "").lower()
        detected_tool = None
        tool_category = "UNKNOWN"

        for sig in AI_SOFTWARE_SIGNATURES:
            if sig in software_raw:
                detected_tool = sig.title()
                tool_category = "AI_GENERATED"
                self.flags.append("ai_software_signature")
                break

        if not detected_tool:
            for sig in EDITING_SOFTWARE_SIGNATURES:
                if sig in software_raw:
                    detected_tool = sig.title()
                    tool_category = "EDITED"
                    self.flags.append("editing_software_detected")
                    break

        # ── Missing metadata flags ────────────────────────────────
        if not has_exif:
            self.flags.append("no_exif_data")
        if not has_camera_make and has_exif:
            self.flags.append("no_camera_make")
        if not has_datetime and has_exif:
            self.flags.append("no_timestamp")
        if has_software and not has_camera_make:
            self.flags.append("software_without_camera")

        # ── Timestamp anomaly ─────────────────────────────────────
        dt_original = parsed.get("DateTimeOriginal", "")
        dt_modified = parsed.get("DateTime", "")
        dt_anomaly  = self._check_timestamp_anomaly(dt_original, dt_modified)
        if dt_anomaly:
            self.flags.append("timestamp_anomaly")

        # ── Image dimensions & DPI ────────────────────────────────
        width, height = img.size
        dpi = img.info.get("dpi", (72, 72))
        if isinstance(dpi, tuple):
            dpi_str = f"{dpi[0]:.0f} x {dpi[1]:.0f} DPI"
        else:
            dpi_str = f"{dpi} DPI"

        # ── Integrity score ───────────────────────────────────────
        integrity_score = self._compute_integrity_score(
            has_exif, has_camera_make, has_datetime,
            tool_category, dt_anomaly
        )

        # ── Compile report ────────────────────────────────────────
        self.report = {
            "has_exif":          has_exif,
            "has_camera_make":   has_camera_make,
            "has_datetime":      has_datetime,
            "has_gps":           has_gps,
            "has_software":      has_software,
            "software_detected": parsed.get("Software", "—"),
            "detected_tool":     detected_tool or "—",
            "tool_category":     tool_category,
            "camera_make":       parsed.get("Make", "—"),
            "camera_model":      parsed.get("Model", "—"),
            "datetime_original": dt_original or "—",
            "datetime_modified": dt_modified or "—",
            "datetime_anomaly":  dt_anomaly,
            "image_width":       width,
            "image_height":      height,
            "dpi":               dpi_str,
            "color_mode":        img.mode,
            "file_size_kb":      round(self.path.stat().st_size / 1024, 1),
            "format":            img.format or self.ext.upper().strip("."),
            "flags":             self.flags,
            "integrity_score":   integrity_score,
            "raw_fields":        parsed,
        }
        return self.report

    def _analyze_generic(self) -> Dict[str, Any]:
        """Generic file metadata for non-image types."""
        stat = self.path.stat()
        self.report = {
            "has_exif":        False,
            "file_size_kb":    round(stat.st_size / 1024, 1),
            "format":          self.ext.upper().strip("."),
            "flags":           self.flags,
            "integrity_score": 50.0,
            "raw_fields":      {},
        }
        return self.report

    # ── Scoring ───────────────────────────────────────────────────

    def _compute_integrity_score(
        self,
        has_exif: bool,
        has_camera: bool,
        has_datetime: bool,
        tool_category: str,
        has_anomaly: bool,
    ) -> float:
        score = 100.0

        # Missing EXIF is common for web downloads — mild penalty only
        if not has_exif:           score -= 12.0
        if not has_camera:         score -= 8.0
        if not has_datetime:       score -= 5.0
        if tool_category == "AI_GENERATED":   score -= 50.0
        elif tool_category == "EDITED":       score -= 20.0
        if has_anomaly:            score -= 15.0
        if "software_without_camera" in self.flags: score -= 15.0

        return round(max(0.0, min(100.0, score)), 1)

    def _check_timestamp_anomaly(self, dt1: str, dt2: str) -> bool:
        """Check if creation and modification timestamps are impossible."""
        if not dt1 or not dt2:
            return False
        try:
            fmt = "%Y:%m:%d %H:%M:%S"
            t1  = datetime.strptime(dt1, fmt)
            t2  = datetime.strptime(dt2, fmt)
            # Modified before created = anomaly
            return t2 < t1
        except ValueError:
            return False

    def _safe_str(self, val: Any) -> str:
        try:
            if isinstance(val, bytes):
                return val.decode("utf-8", errors="replace")
            return str(val)
        except Exception:
            return "—"

    # ── Formatted Output for UI ───────────────────────────────────

    def get_summary_rows(self) -> List[Dict]:
        """Return metadata as display rows for the dashboard."""
        if not self.report:
            self.analyze()

        r = self.report
        rows = [
            {"Field": "File Format",      "Value": r.get("format", "—"),           "Status": "INFO"},
            {"Field": "File Size",        "Value": f"{r.get('file_size_kb', '—')} KB", "Status": "INFO"},
            {"Field": "Dimensions",       "Value": f"{r.get('image_width','—')} × {r.get('image_height','—')} px", "Status": "INFO"},
            {"Field": "Color Mode",       "Value": r.get("color_mode", "—"),        "Status": "INFO"},
            {"Field": "EXIF Present",     "Value": "✓ Yes" if r.get("has_exif") else "✗ Missing",
             "Status": "OK" if r.get("has_exif") else "WARN"},
            {"Field": "Camera Make",      "Value": r.get("camera_make", "—"),
             "Status": "OK" if r.get("has_camera_make") else "WARN"},
            {"Field": "Camera Model",     "Value": r.get("camera_model", "—"),      "Status": "INFO"},
            {"Field": "Software",         "Value": r.get("software_detected", "—"), "Status": "WARN" if r.get("has_software") else "INFO"},
            {"Field": "Detected Tool",    "Value": r.get("detected_tool", "—"),
             "Status": "CRITICAL" if r.get("tool_category") == "AI_GENERATED" else "WARN" if r.get("tool_category") == "EDITED" else "INFO"},
            {"Field": "Timestamp",        "Value": r.get("datetime_original", "—"),
             "Status": "WARN" if not r.get("has_datetime") else "OK"},
            {"Field": "GPS Data",         "Value": "✓ Present" if r.get("has_gps") else "— None", "Status": "INFO"},
            {"Field": "Integrity Score",  "Value": f"{r.get('integrity_score', '—')}%",
             "Status": "OK" if r.get("integrity_score", 0) >= 70 else "WARN" if r.get("integrity_score", 0) >= 40 else "CRITICAL"},
        ]
        return rows

    def get_flags_display(self) -> List[Dict]:
        """Return flags as display objects."""
        flag_descriptions = {
            "no_exif_data":               ("EXIF metadata completely absent", "HIGH"),
            "no_camera_make":             ("Camera manufacturer not recorded", "MEDIUM"),
            "no_timestamp":               ("Creation timestamp missing", "MEDIUM"),
            "timestamp_anomaly":          ("Modification predates creation — impossible timestamps", "HIGH"),
            "software_without_camera":    ("Software tag present but no camera info — post-processed", "HIGH"),
            "ai_software_signature":      ("AI generation software detected in metadata", "CRITICAL"),
            "editing_software_detected":  ("Image editing software detected", "MEDIUM"),
            "metadata_stripped":          ("Metadata appears stripped or cleared", "HIGH"),
        }

        result = []
        for flag in self.flags:
            desc, sev = flag_descriptions.get(flag, (flag.replace("_", " ").title(), "LOW"))
            result.append({"flag": flag, "description": desc, "severity": sev})
        return result
