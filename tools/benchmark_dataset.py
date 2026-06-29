"""
Benchmark TruthLayer against a labeled dataset manifest.

Manifest CSV columns:
  path,label

Labels are case-insensitive. Positive/synthetic labels:
  ai, synthetic, fake, manipulated, deepfake, spoof

Example:
  python tools/benchmark_dataset.py benchmarks/manifest.csv --out reports/benchmark_results.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.analyzer import ForensicsOrchestrator


POSITIVE_LABELS = {"ai", "synthetic", "fake", "manipulated", "deepfake", "spoof"}
POSITIVE_VERDICTS = {"LIKELY_AI", "MANIPULATED", "SUSPICIOUS"}


def _read_manifest(path: Path) -> list[dict]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    required = {"path", "label"}
    missing = required - set(rows[0].keys() if rows else [])
    if missing:
        raise ValueError(f"Manifest missing columns: {', '.join(sorted(missing))}")
    return rows


def _metrics(rows: list[dict]) -> dict:
    tp = fp = tn = fn = inconclusive = 0
    for row in rows:
        truth = str(row["label"]).strip().lower() in POSITIVE_LABELS
        verdict = row.get("verdict", "ERROR")
        pred_positive = verdict in POSITIVE_VERDICTS
        if verdict == "INCONCLUSIVE":
            inconclusive += 1
        if truth and pred_positive:
            tp += 1
        elif truth and not pred_positive:
            fn += 1
        elif not truth and pred_positive:
            fp += 1
        else:
            tn += 1

    total = max(1, tp + fp + tn + fn)
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    fpr = fp / max(1, fp + tn)
    fnr = fn / max(1, fn + tp)
    return {
        "total": total,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": (tp + tn) / total,
        "precision": precision,
        "recall": recall,
        "false_positive_rate": fpr,
        "false_negative_rate": fnr,
        "inconclusive_rate": inconclusive / total,
    }


def run_benchmark(manifest: Path, out: Path):
    rows = _read_manifest(manifest)
    results = []
    start = time.time()
    for row in rows:
        media_path = Path(row["path"])
        if not media_path.is_absolute():
            media_path = (manifest.parent / media_path).resolve()

        record = {
            "path": str(media_path),
            "label": row["label"],
            "verdict": "ERROR",
            "trust_score": 0,
            "synthetic_probability": 0,
            "confidence": 0,
            "risk_level": "UNKNOWN",
            "timing_ms": 0,
            "error": "",
        }
        try:
            result = ForensicsOrchestrator(media_path).analyze()
            report = result["report"]
            record.update({
                "verdict": report.verdict,
                "trust_score": report.trust_score,
                "synthetic_probability": report.synthetic_probability,
                "confidence": report.confidence_overall,
                "risk_level": report.risk_level,
                "timing_ms": result.get("timing_ms", 0),
            })
        except Exception as e:
            record["error"] = str(e)
        results.append(record)

    if not results:
        raise ValueError("Benchmark manifest contains no rows")

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    summary = _metrics(results)
    summary["elapsed_seconds"] = round(time.time() - start, 2)
    summary_path = out.with_suffix(".summary.json")
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary, out, summary_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "reports" / "benchmark_results.csv")
    args = parser.parse_args()
    summary, out, summary_path = run_benchmark(args.manifest, args.out)
    print(json.dumps({"results": str(out), "summary": str(summary_path), **summary}, indent=2))


if __name__ == "__main__":
    main()
