"""
TruthLayer — Database Layer
============================
SQLite-backed persistent storage for analysis results,
history, and forensic reports.
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any

from config import DB_PATH


# ─────────────────────────────────────────────────────────────────
#  Schema
# ─────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id              TEXT PRIMARY KEY,
    filename        TEXT NOT NULL,
    media_type      TEXT NOT NULL,
    verdict         TEXT NOT NULL,
    trust_score     REAL NOT NULL,
    synthetic_prob  REAL NOT NULL,
    risk_level      TEXT NOT NULL,
    confidence      REAL NOT NULL,
    timing_ms       REAL,
    summary         TEXT,
    evidence_json   TEXT,
    signals_json    TEXT,
    metadata_json   TEXT,
    flags_json      TEXT,
    created_at      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses(created_at);
CREATE INDEX IF NOT EXISTS idx_analyses_verdict  ON analyses(verdict);
"""


class TruthLayerDB:
    """SQLite database interface for TruthLayer."""

    def __init__(self):
        DB_PATH.parent.mkdir(exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def save_analysis(self, analysis_id: str, result: dict) -> bool:
        """Persist a forensic analysis result."""
        try:
            report = result["report"]
            self.conn.execute("""
                INSERT OR REPLACE INTO analyses
                (id, filename, media_type, verdict, trust_score, synthetic_prob,
                 risk_level, confidence, timing_ms, summary, evidence_json,
                 signals_json, metadata_json, flags_json, created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                analysis_id,
                result.get("filename", "—"),
                report.media_type,
                report.verdict,
                report.trust_score,
                report.synthetic_probability,
                report.risk_level,
                report.confidence_overall,
                result.get("timing_ms", 0),
                report.summary,
                json.dumps(report.evidence_chain),
                json.dumps({s.name: s.score for s in report.signals}),
                json.dumps(result.get("metadata", {}), default=str),
                json.dumps(report.metadata_flags),
                datetime.now().isoformat(),
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"DB save error: {e}")
            return False

    def get_history(self, limit: int = 50) -> List[Dict]:
        """Retrieve recent analysis history."""
        cursor = self.conn.execute(
            "SELECT * FROM analyses ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_analysis(self, analysis_id: str) -> Optional[Dict]:
        """Retrieve a single analysis by ID."""
        cursor = self.conn.execute(
            "SELECT * FROM analyses WHERE id = ?", (analysis_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_stats(self) -> Dict[str, Any]:
        """Get aggregate statistics."""
        cursor = self.conn.execute("""
            SELECT
                COUNT(*) as total,
                AVG(trust_score) as avg_trust,
                SUM(CASE WHEN verdict='MANIPULATED' THEN 1 ELSE 0 END) as manipulated,
                SUM(CASE WHEN verdict='AUTHENTIC' THEN 1 ELSE 0 END) as authentic,
                SUM(CASE WHEN verdict='SUSPICIOUS' THEN 1 ELSE 0 END) as suspicious
            FROM analyses
        """)
        row = cursor.fetchone()
        return dict(row) if row else {}

    def close(self):
        self.conn.close()
