"""
TruthLayer — PDF Forensic Report Generator
===========================================
Generates a professional multi-page PDF report from a TrustReport.
Uses ReportLab for full layout control.

Output format:
  Page 1 — Cover + Verdict Summary
  Page 2 — Signal Analysis + Trust Score breakdown
  Page 3 — Metadata Intelligence + Evidence Chain
  Page 4 — Heatmap visualizations (if image)
"""

from __future__ import annotations
import io
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from config import REPORTS_DIR, COLORS, PLATFORM_NAME, PLATFORM_VERSION


# ── ReportLab imports (graceful fallback if not installed) ────────
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm, cm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors as rl_colors
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether, PageBreak, Image as RLImage,
    )
    from reportlab.graphics.shapes import Drawing, Rect, String, Line, Circle
    from reportlab.graphics import renderPDF
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


# ── Color palette matching the CSS design system ──────────────────
PDF_COLORS = {
    "bg_deep":      rl_colors.HexColor("#04060F") if REPORTLAB_AVAILABLE else None,
    "bg_panel":     rl_colors.HexColor("#080C1A") if REPORTLAB_AVAILABLE else None,
    "bg_card":      rl_colors.HexColor("#0C1224") if REPORTLAB_AVAILABLE else None,
    "cyan":         rl_colors.HexColor("#00D4FF") if REPORTLAB_AVAILABLE else None,
    "green":        rl_colors.HexColor("#00FF88") if REPORTLAB_AVAILABLE else None,
    "red":          rl_colors.HexColor("#FF2D55") if REPORTLAB_AVAILABLE else None,
    "amber":        rl_colors.HexColor("#FFB800") if REPORTLAB_AVAILABLE else None,
    "purple":       rl_colors.HexColor("#BD00FF") if REPORTLAB_AVAILABLE else None,
    "text_primary": rl_colors.HexColor("#E8F4FD") if REPORTLAB_AVAILABLE else None,
    "text_muted":   rl_colors.HexColor("#5A7A9A") if REPORTLAB_AVAILABLE else None,
    "border":       rl_colors.HexColor("#1A2A4A") if REPORTLAB_AVAILABLE else None,
    "white":        rl_colors.white if REPORTLAB_AVAILABLE else None,
}


class PDFReportGenerator:
    """
    Generates a styled PDF forensic report.
    Falls back to plain-text if ReportLab is not installed.
    """

    PAGE_W, PAGE_H = A4 if REPORTLAB_AVAILABLE else (595, 842)
    MARGIN = 18 * (mm if REPORTLAB_AVAILABLE else 3.78)

    def __init__(self, report, metadata: dict, heatmap_bytes: Optional[bytes] = None):
        self.report       = report          # TrustReport instance
        self.metadata     = metadata        # dict from MetadataEngine
        self.heatmap_bytes = heatmap_bytes  # composite heatmap PNG bytes
        self.buf          = io.BytesIO()
        self.styles       = self._build_styles() if REPORTLAB_AVAILABLE else {}

    # ── Public API ────────────────────────────────────────────────

    def generate(self) -> bytes:
        """Generate and return PDF bytes."""
        if not REPORTLAB_AVAILABLE:
            return self._plain_text_fallback().encode("utf-8")
        return self._build_pdf()

    def save(self, filename: Optional[str] = None) -> Path:
        """Save PDF to reports directory and return path."""
        pdf_bytes = self.generate()
        if not filename:
            ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"truthlayer_report_{ts}.{'pdf' if REPORTLAB_AVAILABLE else 'txt'}"
        out_path = REPORTS_DIR / filename
        out_path.write_bytes(pdf_bytes)
        return out_path

    # ── PDF Builder ───────────────────────────────────────────────

    def _build_pdf(self) -> bytes:
        doc = SimpleDocTemplate(
            self.buf,
            pagesize=A4,
            leftMargin=self.MARGIN,
            rightMargin=self.MARGIN,
            topMargin=self.MARGIN,
            bottomMargin=self.MARGIN,
            title=f"TruthLayer Forensic Report — {self.report.filename}",
            author="TruthLayer AI Forensics Platform",
        )

        story = []
        story += self._page_cover()
        story.append(PageBreak())
        story += self._page_signals()
        story.append(PageBreak())
        story += self._page_metadata()
        if self.heatmap_bytes:
            story.append(PageBreak())
            story += self._page_heatmap()

        doc.build(story,
                  onFirstPage=self._draw_page_frame,
                  onLaterPages=self._draw_page_frame)

        self.buf.seek(0)
        return self.buf.read()

    # ── Page 1: Cover ─────────────────────────────────────────────

    def _page_cover(self) -> list:
        r   = self.report
        S   = self.styles
        els = []

        # Header
        els.append(Spacer(1, 12*mm))
        els.append(Paragraph("⬡  TRUTHLAYER", S["brand"]))
        els.append(Paragraph("AI AUTHENTICITY & DIGITAL FORENSICS PLATFORM", S["brand_sub"]))
        els.append(Spacer(1, 6*mm))
        els.append(HRFlowable(width="100%", thickness=0.5,
                               color=PDF_COLORS["cyan"], spaceAfter=6*mm))

        # Title
        els.append(Paragraph("FORENSIC ANALYSIS REPORT", S["report_title"]))
        els.append(Spacer(1, 4*mm))

        # Meta row
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        els.append(Paragraph(
            f"<font color='#5A7A9A'>File:</font>  {r.filename}   "
            f"<font color='#5A7A9A'>|</font>   "
            f"<font color='#5A7A9A'>Type:</font>  {r.media_type.upper()}   "
            f"<font color='#5A7A9A'>|</font>   "
            f"<font color='#5A7A9A'>Generated:</font>  {ts}",
            S["meta_line"]
        ))
        els.append(Spacer(1, 10*mm))

        # Verdict block
        verdict_color = {
            "AUTHENTIC":   PDF_COLORS["green"],
            "SUSPICIOUS":  PDF_COLORS["amber"],
            "MANIPULATED": PDF_COLORS["red"],
        }.get(r.verdict, PDF_COLORS["amber"])

        verdict_bg = {
            "AUTHENTIC":   rl_colors.HexColor("#0A1F0A"),
            "SUSPICIOUS":  rl_colors.HexColor("#1F1500"),
            "MANIPULATED": rl_colors.HexColor("#1F0508"),
        }.get(r.verdict, rl_colors.HexColor("#1A1A2E"))

        verdict_tbl = Table(
            [[
                Paragraph(f"<font color='#5A7A9A'>VERDICT</font><br/>"
                           f"<font color='{verdict_color.hexval()}'>"
                           f"{'✗' if r.verdict=='MANIPULATED' else '⚠' if r.verdict=='SUSPICIOUS' else '✓'} "
                           f"{r.verdict}</font>", S["verdict_cell"]),
                Paragraph(f"<font color='#5A7A9A'>TRUST SCORE</font><br/>"
                           f"<font color='{verdict_color.hexval()}'>{r.trust_score:.0f}%</font>", S["metric_cell"]),
                Paragraph(f"<font color='#5A7A9A'>SYNTHETIC PROBABILITY</font><br/>"
                           f"<font color='{verdict_color.hexval()}'>{r.synthetic_probability:.0f}%</font>", S["metric_cell"]),
                Paragraph(f"<font color='#5A7A9A'>RISK LEVEL</font><br/>"
                           f"<font color='{verdict_color.hexval()}'>{r.risk_level}</font>", S["metric_cell"]),
            ]],
            colWidths=["30%", "23%", "27%", "20%"],
        )
        verdict_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), verdict_bg),
            ("BOX",        (0, 0), (-1, -1), 1, verdict_color),
            ("LINEAFTER",  (0, 0), (2, 0),   0.5, PDF_COLORS["border"]),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ]))
        els.append(verdict_tbl)
        els.append(Spacer(1, 8*mm))

        # Summary
        els.append(Paragraph("EXECUTIVE SUMMARY", S["section_header"]))
        els.append(Spacer(1, 2*mm))
        els.append(Paragraph(r.summary, S["body"]))
        els.append(Spacer(1, 6*mm))

        # Confidence row
        conf_tbl = Table(
            [[
                Paragraph(f"<font color='#5A7A9A'>Confidence Level</font>", S["kv_label"]),
                Paragraph(f"{r.confidence_overall*100:.0f}%", S["kv_value"]),
                Paragraph(f"<font color='#5A7A9A'>Signals Analyzed</font>", S["kv_label"]),
                Paragraph(f"{len(r.signals)}", S["kv_value"]),
                Paragraph(f"<font color='#5A7A9A'>Media Type</font>", S["kv_label"]),
                Paragraph(f"{r.media_type.upper()}", S["kv_value"]),
            ]],
            colWidths=["17%", "16%", "18%", "16%", "16%", "17%"],
        )
        conf_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), PDF_COLORS["bg_card"]),
            ("BOX",           (0, 0), (-1, -1), 0.5, PDF_COLORS["border"]),
            ("TOPPADDING",    (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ]))
        els.append(conf_tbl)
        return els

    # ── Page 2: Signals ───────────────────────────────────────────

    def _page_signals(self) -> list:
        r   = self.report
        S   = self.styles
        els = []

        els.append(Paragraph("FORENSIC SIGNAL ANALYSIS", S["page_title"]))
        els.append(HRFlowable(width="100%", thickness=0.5,
                               color=PDF_COLORS["cyan"], spaceAfter=5*mm))

        # Signal table
        header_row = [
            Paragraph("<font color='#5A7A9A'>SIGNAL MODULE</font>", S["th"]),
            Paragraph("<font color='#5A7A9A'>SCORE</font>", S["th"]),
            Paragraph("<font color='#5A7A9A'>SEVERITY</font>", S["th"]),
            Paragraph("<font color='#5A7A9A'>CONFIDENCE</font>", S["th"]),
            Paragraph("<font color='#5A7A9A'>DESCRIPTION</font>", S["th"]),
        ]
        rows = [header_row]

        for sig in sorted(r.signals, key=lambda s: s.score):
            sc   = PDF_COLORS["green"] if sig.score >= 75 else \
                   PDF_COLORS["amber"] if sig.score >= 40 else PDF_COLORS["red"]
            sev_c = {
                "CRITICAL": PDF_COLORS["red"],
                "HIGH":     PDF_COLORS["amber"],
                "MEDIUM":   PDF_COLORS["cyan"],
                "LOW":      PDF_COLORS["green"],
                "INFO":     PDF_COLORS["text_muted"],
            }.get(sig.severity, PDF_COLORS["text_muted"])
            rows.append([
                Paragraph(sig.name.replace("_", " ").upper(), S["td_mono"]),
                Paragraph(f"<font color='{sc.hexval()}'>{sig.score:.0f}%</font>", S["td_num"]),
                Paragraph(f"<font color='{sev_c.hexval()}'>{sig.severity}</font>", S["td_mono"]),
                Paragraph(f"{sig.confidence*100:.0f}%", S["td"]),
                Paragraph(sig.description[:80], S["td_small"]),
            ])

        sig_tbl = Table(rows, colWidths=["22%", "10%", "13%", "13%", "42%"])
        row_styles = [
            ("BACKGROUND",    (0, 0), (-1, 0),  PDF_COLORS["bg_panel"]),
            ("BACKGROUND",    (0, 1), (-1, -1), PDF_COLORS["bg_card"]),
            ("BOX",           (0, 0), (-1, -1), 0.5, PDF_COLORS["border"]),
            ("LINEBELOW",     (0, 0), (-1, -1), 0.3, PDF_COLORS["border"]),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ]
        # Alternate row shading
        for i in range(2, len(rows), 2):
            row_styles.append(("BACKGROUND", (0, i), (-1, i),
                                rl_colors.HexColor("#0E1828")))
        sig_tbl.setStyle(TableStyle(row_styles))
        els.append(sig_tbl)
        els.append(Spacer(1, 8*mm))

        # Signal detail with evidence
        els.append(Paragraph("SIGNAL EVIDENCE DETAIL", S["section_header"]))
        els.append(Spacer(1, 3*mm))

        for sig in sorted(r.signals, key=lambda s: s.score)[:4]:  # Top 4 most suspicious
            sc = PDF_COLORS["green"] if sig.score >= 75 else \
                 PDF_COLORS["amber"] if sig.score >= 40 else PDF_COLORS["red"]
            sig_block = Table([[
                Paragraph(
                    f"<font color='{sc.hexval()}'>{sig.name.replace('_',' ').upper()}"
                    f" — {sig.score:.0f}%</font>", S["sig_title"]
                ),
            ]], colWidths=["100%"])
            sig_block.setStyle(TableStyle([
                ("BACKGROUND",  (0, 0), (-1, -1), PDF_COLORS["bg_card"]),
                ("LINEABOVE",   (0, 0), (-1, 0),  1.5, sc),
                ("BOX",        (0, 0), (-1, -1),  0.5, PDF_COLORS["border"]),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0,0),(-1,-1),  7),
                ("LEFTPADDING",(0, 0), (-1, -1), 10),
            ]))
            els.append(sig_block)
            for ev in sig.evidence[:3]:
                els.append(Paragraph(f"  └─ {ev}", S["evidence_item"]))
            els.append(Spacer(1, 3*mm))

        return els

    # ── Page 3: Metadata ──────────────────────────────────────────

    def _page_metadata(self) -> list:
        S   = self.styles
        r   = self.report
        els = []

        els.append(Paragraph("METADATA INTELLIGENCE", S["page_title"]))
        els.append(HRFlowable(width="100%", thickness=0.5,
                               color=PDF_COLORS["cyan"], spaceAfter=5*mm))

        # Metadata flags
        flags = self.metadata.get("flags", [])
        if flags:
            els.append(Paragraph(
                f"⚠  {len(flags)} INTEGRITY VIOLATION(S) DETECTED", S["warning_header"]
            ))
            els.append(Spacer(1, 3*mm))
            flag_rows = []
            for fl in flags:
                flag_rows.append([
                    Paragraph(fl.replace("_", " ").upper(), S["td_mono"]),
                    Paragraph("CRITICAL" if "ai_software" in fl or "no_exif" in fl else "HIGH", S["td"]),
                ])
            flag_tbl = Table(flag_rows, colWidths=["75%", "25%"])
            flag_tbl.setStyle(TableStyle([
                ("BACKGROUND",    (0, 0), (-1, -1), PDF_COLORS["bg_card"]),
                ("BOX",           (0, 0), (-1, -1), 0.5, PDF_COLORS["red"]),
                ("LINEBELOW",     (0, 0), (-1, -1), 0.3, PDF_COLORS["border"]),
                ("TOPPADDING",    (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING",   (0, 0), (-1, -1), 10),
            ]))
            els.append(flag_tbl)
            els.append(Spacer(1, 6*mm))

        # Metadata fields
        els.append(Paragraph("METADATA FIELDS", S["section_header"]))
        els.append(Spacer(1, 3*mm))

        meta_fields = [
            ("File Format",     self.metadata.get("format", "—")),
            ("File Size",       f"{self.metadata.get('file_size_kb','—')} KB"),
            ("Dimensions",      f"{self.metadata.get('image_width','—')} × {self.metadata.get('image_height','—')} px"),
            ("Color Mode",      self.metadata.get("color_mode", "—")),
            ("EXIF Present",    "✓ Yes" if self.metadata.get("has_exif") else "✗ Missing"),
            ("Camera Make",     self.metadata.get("camera_make", "—")),
            ("Camera Model",    self.metadata.get("camera_model", "—")),
            ("Software",        self.metadata.get("software_detected", "—")),
            ("AI Tool Detected",self.metadata.get("detected_tool", "—")),
            ("Timestamp",       self.metadata.get("datetime_original", "—")),
            ("GPS Data",        "✓ Present" if self.metadata.get("has_gps") else "— None"),
            ("Integrity Score", f"{self.metadata.get('integrity_score','—')}%"),
        ]

        rows_left  = meta_fields[:6]
        rows_right = meta_fields[6:]
        paired = list(zip(rows_left, rows_right))

        tbl_data = []
        for (lk, lv), (rk, rv) in paired:
            tbl_data.append([
                Paragraph(lk, S["kv_label"]),
                Paragraph(str(lv), S["kv_value"]),
                Paragraph(rk, S["kv_label"]),
                Paragraph(str(rv), S["kv_value"]),
            ])

        meta_tbl = Table(tbl_data, colWidths=["22%", "28%", "22%", "28%"])
        meta_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), PDF_COLORS["bg_card"]),
            ("BOX",           (0, 0), (-1, -1), 0.5, PDF_COLORS["border"]),
            ("LINEBELOW",     (0, 0), (-1, -1), 0.3, PDF_COLORS["border"]),
            ("LINEAFTER",     (1, 0), (1, -1),  0.5, PDF_COLORS["border"]),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ]))
        els.append(meta_tbl)
        els.append(Spacer(1, 8*mm))

        # Evidence chain
        els.append(Paragraph("FORENSIC EVIDENCE CHAIN", S["section_header"]))
        els.append(Spacer(1, 3*mm))
        for item in r.evidence_chain:
            if item.startswith("⚠") or item.startswith("⚑"):
                els.append(Paragraph(item, S["ev_high"]))
            elif item.startswith("○"):
                els.append(Paragraph(item, S["ev_med"]))
            elif item.startswith("  └"):
                els.append(Paragraph(item, S["ev_sub"]))
            else:
                els.append(Paragraph(item, S["ev_ok"]))

        return els

    # ── Page 4: Heatmap ───────────────────────────────────────────

    def _page_heatmap(self) -> list:
        S   = self.styles
        els = []

        els.append(Paragraph("FORENSIC HEATMAP VISUALIZATION", S["page_title"]))
        els.append(HRFlowable(width="100%", thickness=0.5,
                               color=PDF_COLORS["cyan"], spaceAfter=5*mm))
        els.append(Paragraph(
            "The composite forensic heatmap fuses ELA, noise, DCT frequency, and gradient "
            "inconsistency signals into a single visual overlay. Red regions indicate high "
            "manipulation probability; green regions are consistent with authentic content.",
            S["body"]
        ))
        els.append(Spacer(1, 5*mm))

        img_buf = io.BytesIO(self.heatmap_bytes)
        img     = RLImage(img_buf)
        avail_w = self.PAGE_W - 2 * self.MARGIN
        img.drawWidth  = avail_w
        img.drawHeight = avail_w * 0.42  # Maintain aspect ratio for composite (3:1 ish)
        els.append(img)
        els.append(Spacer(1, 4*mm))

        # Legend
        legend = Table([[
            Paragraph("<font color='#FF2D55'>■</font>  HIGH RISK / MANIPULATED", S["td_mono"]),
            Paragraph("<font color='#FFB800'>■</font>  MEDIUM RISK", S["td_mono"]),
            Paragraph("<font color='#00FF88'>■</font>  LOW RISK / AUTHENTIC", S["td_mono"]),
        ]], colWidths=["33%", "33%", "34%"])
        legend.setStyle(TableStyle([
            ("BACKGROUND",  (0, 0), (-1, -1), PDF_COLORS["bg_card"]),
            ("BOX",         (0, 0), (-1, -1), 0.5, PDF_COLORS["border"]),
            ("TOPPADDING",  (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING",(0,0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ]))
        els.append(legend)
        return els

    # ── Page frame decorator ──────────────────────────────────────

    def _draw_page_frame(self, canvas, doc):
        """Draw header/footer on every page."""
        W, H = A4
        canvas.saveState()

        # Header line
        canvas.setStrokeColor(PDF_COLORS["border"])
        canvas.setLineWidth(0.5)
        canvas.line(self.MARGIN, H - 12*mm, W - self.MARGIN, H - 12*mm)
        canvas.setFont("Courier", 7)
        canvas.setFillColor(PDF_COLORS["text_muted"])
        canvas.drawString(self.MARGIN, H - 10*mm, "TRUTHLAYER AI FORENSICS PLATFORM")
        canvas.drawRightString(W - self.MARGIN, H - 10*mm,
                               f"CONFIDENTIAL · {datetime.now().strftime('%Y-%m-%d')}")

        # Footer line
        canvas.line(self.MARGIN, 12*mm, W - self.MARGIN, 12*mm)
        canvas.drawString(self.MARGIN, 8*mm,
                          f"File: {self.report.filename}  ·  Verdict: {self.report.verdict}  ·  Trust Score: {self.report.trust_score:.0f}%")
        canvas.drawRightString(W - self.MARGIN, 8*mm,
                               f"Page {doc.page}  ·  {PLATFORM_VERSION}")
        canvas.restoreState()

    # ── Style sheet ───────────────────────────────────────────────

    def _build_styles(self) -> dict:
        base = getSampleStyleSheet()
        def S(name, **kw):
            return ParagraphStyle(name, **kw)

        mono = "Courier"
        sans = "Helvetica"

        return {
            "brand": S("brand",
                fontName=mono, fontSize=16, textColor=PDF_COLORS["text_primary"],
                spaceAfter=2, letterSpacing=3),
            "brand_sub": S("brand_sub",
                fontName=mono, fontSize=7, textColor=PDF_COLORS["text_muted"],
                spaceAfter=4, letterSpacing=2),
            "report_title": S("report_title",
                fontName=mono, fontSize=20, textColor=PDF_COLORS["cyan"],
                spaceAfter=4, letterSpacing=2),
            "page_title": S("page_title",
                fontName=mono, fontSize=14, textColor=PDF_COLORS["cyan"],
                spaceAfter=4, letterSpacing=1.5),
            "section_header": S("section_header",
                fontName=mono, fontSize=8, textColor=PDF_COLORS["cyan"],
                spaceAfter=3, spaceBefore=6, letterSpacing=2),
            "meta_line": S("meta_line",
                fontName=mono, fontSize=8, textColor=PDF_COLORS["text_muted"],
                spaceAfter=4),
            "body": S("body",
                fontName=sans, fontSize=9, textColor=PDF_COLORS["text_muted"],
                spaceAfter=4, leading=14),
            "verdict_cell": S("verdict_cell",
                fontName=mono, fontSize=12, textColor=PDF_COLORS["text_primary"],
                leading=18),
            "metric_cell": S("metric_cell",
                fontName=mono, fontSize=11, textColor=PDF_COLORS["text_primary"],
                leading=16),
            "kv_label": S("kv_label",
                fontName=mono, fontSize=7, textColor=PDF_COLORS["text_muted"],
                spaceAfter=1, letterSpacing=1),
            "kv_value": S("kv_value",
                fontName=mono, fontSize=8, textColor=PDF_COLORS["text_primary"]),
            "th": S("th", fontName=mono, fontSize=7, textColor=PDF_COLORS["text_muted"],
                    letterSpacing=1),
            "td": S("td", fontName=sans, fontSize=8, textColor=PDF_COLORS["text_primary"]),
            "td_mono": S("td_mono", fontName=mono, fontSize=7,
                          textColor=PDF_COLORS["text_primary"]),
            "td_num": S("td_num", fontName=mono, fontSize=9,
                         textColor=PDF_COLORS["text_primary"]),
            "td_small": S("td_small", fontName=sans, fontSize=7,
                           textColor=PDF_COLORS["text_muted"]),
            "sig_title": S("sig_title", fontName=mono, fontSize=8,
                            textColor=PDF_COLORS["cyan"], letterSpacing=1),
            "evidence_item": S("evidence_item", fontName=mono, fontSize=7.5,
                                textColor=PDF_COLORS["text_muted"],
                                leftIndent=10, spaceAfter=2),
            "warning_header": S("warning_header", fontName=mono, fontSize=9,
                                  textColor=PDF_COLORS["red"], letterSpacing=1,
                                  spaceAfter=4),
            "ev_high": S("ev_high", fontName=mono, fontSize=7.5,
                          textColor=PDF_COLORS["red"], spaceAfter=2),
            "ev_med": S("ev_med", fontName=mono, fontSize=7.5,
                         textColor=PDF_COLORS["amber"], spaceAfter=2),
            "ev_ok": S("ev_ok", fontName=mono, fontSize=7.5,
                        textColor=PDF_COLORS["green"], spaceAfter=2),
            "ev_sub": S("ev_sub", fontName=mono, fontSize=7,
                         textColor=PDF_COLORS["text_muted"],
                         leftIndent=16, spaceAfter=1),
        }

    # ── Plain-text fallback ───────────────────────────────────────

    def _plain_text_fallback(self) -> str:
        r = self.report
        lines = [
            "╔══════════════════════════════════════════════════════════╗",
            f"║  TRUTHLAYER FORENSIC REPORT",
            f"║  {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "╚══════════════════════════════════════════════════════════╝",
            "",
            f"FILE:                 {r.filename}",
            f"VERDICT:              {r.verdict}",
            f"TRUST SCORE:          {r.trust_score:.1f} / 100",
            f"SYNTHETIC PROBABILITY:{r.synthetic_probability:.1f}%",
            f"RISK LEVEL:           {r.risk_level}",
            f"CONFIDENCE:           {r.confidence_overall*100:.0f}%",
            "",
            "── SUMMARY ─────────────────────────────────────────────────",
            r.summary,
            "",
            "── SIGNALS ─────────────────────────────────────────────────",
        ]
        for s in r.signals:
            lines.append(f"  [{s.severity:8s}] {s.name:25s} {s.score:5.1f}%")
        lines += ["", "── EVIDENCE ────────────────────────────────────────────────"]
        lines += r.evidence_chain
        lines += ["", "══════════════════════════════════════════════════════════",
                  f"  {PLATFORM_NAME} {PLATFORM_VERSION}", ""]
        return "\n".join(lines)


# ── Streamlit integration helper ──────────────────────────────────

def generate_pdf_download(report, metadata: dict,
                           heatmap_bytes: Optional[bytes] = None) -> tuple[bytes, str]:
    """
    Convenience function for Streamlit download button.
    Returns (pdf_bytes, filename).
    """
    gen      = PDFReportGenerator(report, metadata, heatmap_bytes)
    pdf_data = gen.generate()
    ext      = "pdf" if REPORTLAB_AVAILABLE else "txt"
    fname    = f"truthlayer_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
    return pdf_data, fname
