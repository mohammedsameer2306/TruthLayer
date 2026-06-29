"""
TruthLayer — Heatmap Visualization Engine
==========================================
Generates forensic heatmaps that visually expose manipulation artifacts:
  - Error Level Analysis (ELA)
  - Noise Inconsistency Maps
  - DCT Frequency Anomalies
  - Face Landmark Heatmaps
  - Composite Forensic Overlay
"""

from __future__ import annotations
import io
import math
import numpy as np
from pathlib import Path
from typing import Optional, Tuple

import cv2
from PIL import Image, ImageFilter, ImageChops, ImageEnhance
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.figure import Figure
from scipy.ndimage import gaussian_filter
from config import COLORS, ELA_SCALE, HEATMAP_ALPHA


# ─────────────────────────────────────────────────────────────────
#  Core Heatmap Engine
# ─────────────────────────────────────────────────────────────────

class HeatmapEngine:
    """
    Orchestrates all heatmap generation methods.
    All methods return: (heatmap_array, overlay_image, matplotlib_figure)
    """

    def __init__(self, image_path: str | Path):
        self.path  = Path(image_path)
        self.pil   = Image.open(self.path).convert("RGB")
        self.arr   = np.array(self.pil)
        self.gray  = cv2.cvtColor(self.arr, cv2.COLOR_RGB2GRAY)
        self.h, self.w = self.gray.shape

    # ── 1. Error Level Analysis ───────────────────────────────────

    def ela_heatmap(self, quality: int = 90) -> Tuple[np.ndarray, Image.Image, Figure]:
        """
        ELA: Re-save at lower quality and measure pixel-level differences.
        Manipulated regions show higher error levels than authentic areas.
        """
        buf = io.BytesIO()
        self.pil.save(buf, format="JPEG", quality=quality)
        buf.seek(0)
        recompressed = Image.open(buf).convert("RGB")

        diff = ImageChops.difference(self.pil, recompressed)
        diff_arr = np.array(diff).astype(np.float32)

        # Amplify subtle differences
        ela_map = np.max(diff_arr, axis=2) * ELA_SCALE
        ela_map = np.clip(ela_map, 0, 255)

        # Smooth for visualization
        ela_smooth = gaussian_filter(ela_map, sigma=2.0)
        ela_norm   = ela_smooth / (ela_smooth.max() + 1e-8)

        overlay = self._apply_colormap_overlay(ela_norm, alpha=HEATMAP_ALPHA)
        fig     = self._render_figure(ela_norm, "ELA — Error Level Analysis",
                                       "Higher values = more likely manipulated")
        return ela_norm, overlay, fig

    # ── 2. Noise Inconsistency Map ────────────────────────────────

    def noise_heatmap(self) -> Tuple[np.ndarray, Image.Image, Figure]:
        """
        Analyzes local noise variance across image blocks.
        Synthetic/pasted regions have abnormally low noise variance.
        """
        gray_float = self.gray.astype(np.float32)

        # Median filter residual = noise estimate
        median = cv2.medianBlur(self.gray, 5).astype(np.float32)
        noise  = np.abs(gray_float - median)

        # Block-wise variance
        block_size = 16
        variance_map = np.zeros((self.h, self.w), dtype=np.float32)
        for y in range(0, self.h, block_size):
            for x in range(0, self.w, block_size):
                block = noise[y:y+block_size, x:x+block_size]
                var   = np.var(block)
                variance_map[y:y+block_size, x:x+block_size] = var

        # Invert: low variance = high suspicion
        noise_norm = 1.0 - (variance_map / (variance_map.max() + 1e-8))
        noise_norm = gaussian_filter(noise_norm, sigma=3.0)

        overlay = self._apply_colormap_overlay(noise_norm, alpha=HEATMAP_ALPHA)
        fig     = self._render_figure(noise_norm, "Noise Inconsistency Map",
                                       "Uniform noise = artificial / copy-paste regions")
        return noise_norm, overlay, fig

    # ── 3. DCT Frequency Analysis ─────────────────────────────────

    def dct_heatmap(self) -> Tuple[np.ndarray, Image.Image, Figure]:
        """
        DCT block analysis for double-compression artifacts.
        Double-JPEG compression leaves distinctive frequency signatures.
        """
        block_size = 8
        dct_map    = np.zeros((self.h, self.w), dtype=np.float32)

        for y in range(0, self.h - block_size, block_size):
            for x in range(0, self.w - block_size, block_size):
                block    = self.gray[y:y+block_size, x:x+block_size].astype(np.float32)
                dct_block = cv2.dct(block)
                # High-frequency energy outside top-left = anomaly
                hf_energy = np.sum(np.abs(dct_block[4:, 4:]))
                lf_energy = np.sum(np.abs(dct_block[:4, :4])) + 1e-8
                ratio     = hf_energy / lf_energy
                dct_map[y:y+block_size, x:x+block_size] = ratio

        dct_norm = dct_map / (dct_map.max() + 1e-8)
        dct_norm = gaussian_filter(dct_norm, sigma=1.5)

        overlay = self._apply_colormap_overlay(dct_norm, alpha=HEATMAP_ALPHA)
        fig     = self._render_figure(dct_norm, "DCT Frequency Anomaly Map",
                                       "High values = double-compression or re-encoding")
        return dct_norm, overlay, fig

    # ── 4. Gradient Inconsistency Map ────────────────────────────

    def gradient_heatmap(self) -> Tuple[np.ndarray, Image.Image, Figure]:
        """
        Sobel edge gradient analysis.
        Copy-paste regions show boundary inconsistencies in gradient flow.
        """
        sobelx = cv2.Sobel(self.gray, cv2.CV_64F, 1, 0, ksize=5)
        sobely = cv2.Sobel(self.gray, cv2.CV_64F, 0, 1, ksize=5)
        magnitude = np.sqrt(sobelx**2 + sobely**2)

        # Find regions with inconsistent gradient statistics
        block_size  = 32
        anomaly_map = np.zeros((self.h, self.w), dtype=np.float32)
        global_mean = magnitude.mean()
        global_std  = magnitude.std() + 1e-8

        for y in range(0, self.h, block_size):
            for x in range(0, self.w, block_size):
                block = magnitude[y:y+block_size, x:x+block_size]
                local_mean = block.mean()
                # Blocks deviating from global statistics = suspicious
                deviation  = abs(local_mean - global_mean) / global_std
                anomaly_map[y:y+block_size, x:x+block_size] = deviation

        grad_norm = anomaly_map / (anomaly_map.max() + 1e-8)
        grad_norm = gaussian_filter(grad_norm, sigma=2.5)

        overlay = self._apply_colormap_overlay(grad_norm, alpha=HEATMAP_ALPHA)
        fig     = self._render_figure(grad_norm, "Gradient Inconsistency Map",
                                       "Boundary anomalies indicating splicing")
        return grad_norm, overlay, fig

    # ── 5. Composite Forensic Overlay ─────────────────────────────

    def composite_heatmap(self) -> Tuple[np.ndarray, Image.Image, Figure]:
        """
        Weighted combination of all forensic signals into one master heatmap.
        This is the primary visualization shown in the dashboard.
        """
        ela, _, _   = self.ela_heatmap()
        noise, _, _ = self.noise_heatmap()
        dct, _, _   = self.dct_heatmap()
        grad, _, _  = self.gradient_heatmap()

        # Resize all to same shape
        target = (self.h, self.w)
        maps   = [ela, noise, dct, grad]
        maps   = [cv2.resize(m, (self.w, self.h)) for m in maps]

        # Weighted fusion
        weights   = [0.40, 0.25, 0.20, 0.15]
        composite = sum(w * m for w, m in zip(weights, maps))
        composite = composite / (composite.max() + 1e-8)
        composite = gaussian_filter(composite, sigma=2.0)

        overlay = self._apply_colormap_overlay(composite, alpha=0.65)
        fig     = self._render_composite_figure(composite)
        return composite, overlay, fig

    # ── Rendering Helpers ──────────────────────────────────────────

    def _apply_colormap_overlay(
        self, heatmap: np.ndarray, alpha: float = 0.6
    ) -> Image.Image:
        """Apply a colormap heatmap as overlay on the original image."""
        # Colormap: green (authentic) → yellow → red (suspicious)
        cmap = plt.cm.get_cmap("RdYlGn_r")
        colored  = (cmap(heatmap)[:, :, :3] * 255).astype(np.uint8)
        heat_img = Image.fromarray(colored).convert("RGBA")

        # Resize to match original
        if heat_img.size != self.pil.size:
            heat_img = heat_img.resize(self.pil.size, Image.LANCZOS)

        base_rgba = self.pil.convert("RGBA")
        heat_img.putalpha(int(alpha * 255))
        composite = Image.alpha_composite(base_rgba, heat_img)
        return composite.convert("RGB")

    def _render_figure(
        self, heatmap: np.ndarray, title: str, subtitle: str = ""
    ) -> Figure:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        fig.patch.set_facecolor("#04060F")

        # Original
        axes[0].imshow(self.arr)
        axes[0].set_title("Original", color="#5A7A9A",
                           fontsize=9, fontfamily="monospace", pad=6)
        axes[0].axis("off")

        # Heatmap
        im = axes[1].imshow(heatmap, cmap="RdYlGn_r", vmin=0, vmax=1)
        axes[1].set_title(title, color="#00D4FF",
                           fontsize=9, fontfamily="monospace", pad=6)
        if subtitle:
            axes[1].set_xlabel(subtitle, color="#5A7A9A",
                                fontsize=7, fontfamily="monospace")
        axes[1].axis("off")

        cbar = fig.colorbar(im, ax=axes[1], fraction=0.035, pad=0.04)
        cbar.ax.yaxis.set_tick_params(color="#5A7A9A", labelsize=7)
        cbar.set_label("Suspicion Level", color="#5A7A9A",
                        fontsize=7, fontfamily="monospace")
        plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#5A7A9A")

        fig.tight_layout(pad=1.5)
        return fig

    def _render_composite_figure(self, composite: np.ndarray) -> Figure:
        """Side-by-side: original | overlay | heatmap pure."""
        overlay_arr = np.array(
            self._apply_colormap_overlay(composite, alpha=0.65)
        )

        fig, axes = plt.subplots(1, 3, figsize=(16, 5))
        fig.patch.set_facecolor("#04060F")
        fig.suptitle(
            "COMPOSITE FORENSIC ANALYSIS",
            color="#00D4FF", fontsize=10, fontfamily="monospace",
            fontweight="bold", y=1.01
        )

        labels = ["ORIGINAL MEDIA", "FORENSIC OVERLAY", "ANOMALY MAP"]
        images = [self.arr, overlay_arr, composite]
        cmaps  = [None, None, "RdYlGn_r"]

        for ax, label, img, cmap in zip(axes, labels, images, cmaps):
            if cmap:
                im = ax.imshow(img, cmap=cmap, vmin=0, vmax=1)
                cbar = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.04)
                cbar.set_label("Risk", color="#5A7A9A", fontsize=7)
                plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#5A7A9A")
                cbar.ax.yaxis.set_tick_params(labelsize=7)
            else:
                ax.imshow(img)
            ax.set_title(label, color="#5A7A9A",
                          fontsize=8, fontfamily="monospace", pad=6)
            ax.axis("off")

        # Add risk annotations
        self._annotate_hotspots(axes[2], composite)
        fig.tight_layout(pad=2.0)
        return fig

    def _annotate_hotspots(self, ax: plt.Axes, heatmap: np.ndarray):
        """Mark top suspicious regions with forensic markers."""
        threshold = np.percentile(heatmap, 90)
        # Find connected high-risk regions (simplified bounding boxes)
        binary = (heatmap > threshold).astype(np.uint8)
        binary_8u = (binary * 255).astype(np.uint8)
        contours, _ = cv2.findContours(
            binary_8u, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        contours_sorted = sorted(contours, key=cv2.contourArea, reverse=True)[:3]

        for i, cnt in enumerate(contours_sorted):
            if cv2.contourArea(cnt) < 100:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            # Scale to heatmap coordinates
            rect = plt.Rectangle(
                (x, y), w, h,
                linewidth=1.5, edgecolor="#FF2D55",
                facecolor="rgba(255,45,85,0.05)" if False else "none",
                linestyle="--",
            )
            ax.add_patch(rect)
            ax.text(x, y - 4, f"ZONE {i+1}", color="#FF2D55",
                    fontsize=6, fontfamily="monospace", fontweight="bold")

    # ── Utility ───────────────────────────────────────────────────

    def fig_to_bytes(self, fig: Figure) -> bytes:
        """Convert matplotlib figure to PNG bytes for Streamlit."""
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        return buf.read()

    def compute_suspicion_score(self, composite: np.ndarray) -> float:
        """Convert composite heatmap to a 0–100 suspicion score."""
        top_10_pct = np.percentile(composite, 90)
        mean_val   = composite.mean()
        score      = (0.6 * top_10_pct + 0.4 * mean_val) * 100
        return round(float(np.clip(score, 0, 100)), 1)
