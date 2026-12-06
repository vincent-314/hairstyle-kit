"""Deterministic HTML/CSS/SVG -> Headless Chrome Bespoke Hairstyle Consultation Report renderer (Tier B)."""

from __future__ import annotations

import html
import subprocess
from pathlib import Path
from typing import Any

from hkit.config import detect_browser

TEMPLATE_PATH = Path(__file__).parent / "templates" / "diagnosis_report.html"


def _file_uri(path: Path) -> str:
    return "file:///" + str(path.resolve()).replace("\\", "/")


def _esc(val: Any) -> str:
    return html.escape(str(val or ""))


def render_diagnosis_report(
    portrait_path: Path,
    diagnosis: dict[str, Any],
    tryon_images: dict[str, Path],
    out_png_path: Path,
    out_html_path: Path | None = None,
    browser_override: str | None = None,
    scale: int = 2,
) -> Path:
    """Fill the editorial HTML/CSS/SVG diagnosis report template and render to 2x Retina PNG."""
    browser = detect_browser(browser_override)
    if not browser:
        raise RuntimeError(
            "No local Chrome/Edge/Chromium executable found. Install Chrome or set HKIT_BROWSER_PATH."
        )

    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    # Build Top 3 recommendation cards
    top_cards_html: list[str] = []
    for rank, item in enumerate(diagnosis.get("top_recommendations", [])[:3], start=1):
        code = item.get("code", "")
        img_p = tryon_images.get(code, portrait_path)
        top_cards_html.append(
            f"""
            <div class="top-card">
              <div class="top-img-wrap">
                <img src="{_file_uri(img_p)}" alt="{_esc(item.get('name'))}" />
                <div class="rank-tag">TOP {rank}</div>
              </div>
              <div class="top-meta">
                <div class="top-name">{_esc(item.get('name'))}</div>
                <div class="top-reason">{_esc(item.get('reason'))}</div>
              </div>
            </div>
            """
        )

    # Build 2 Avoid cards
    avoid_cards_html: list[str] = []
    for item in diagnosis.get("avoid_styles", [])[:2]:
        code = item.get("code", "")
        img_p = tryon_images.get(code, portrait_path)
        avoid_cards_html.append(
            f"""
            <div class="avoid-card">
              <div class="avoid-thumb">
                <img src="{_file_uri(img_p)}" alt="{_esc(item.get('name'))}" />
              </div>
              <div>
                <div class="avoid-pill">{_esc(item.get('tag', '慎选'))}</div>
                <div class="avoid-title">{_esc(item.get('name'))}</div>
                <div class="avoid-desc">{_esc(item.get('reason'))}</div>
              </div>
            </div>
            """
        )

    # Build remaining thumbnail strip
    used_codes = {
        x.get("code") for x in diagnosis.get("top_recommendations", [])[:3]
    } | {x.get("code") for x in diagnosis.get("avoid_styles", [])[:2]}
    extra_imgs = [p for c, p in tryon_images.items() if c not in used_codes]
    if not extra_imgs:
        extra_imgs = list(tryon_images.values())
    strip_thumbs = "".join(
        f'<img src="{_file_uri(p)}" alt="style" />' for p in extra_imgs[:4]
    )
    remaining_cnt = max(len(tryon_images) - 4, 0)
    if remaining_cnt > 0:
        strip_thumbs += f'<div class="strip-more">+{remaining_cnt}</div>'

    # Hair color swatches
    swatches_html = "".join(
        f'<span class="sw"><span class="sw-dot" style="background:{_esc(sw.get("hex", "#332924"))};"></span>{_esc(sw.get("name"))}</span>'
        for sw in diagnosis.get("color_swatches", [])[:3]
    )

    tony = diagnosis.get("tony_spec") or {}
    replacements = {
        "{{CLIENT_LABEL}}": _esc(diagnosis.get("client_label", "个人定制档案")),
        "{{PORTRAIT_URI}}": _file_uri(portrait_path),
        "{{FACIAL_THIRDS}}": _esc(diagnosis.get("facial_thirds", "1 : 1.04 : 0.96")),
        "{{CHEEKBONE_NOTE}}": _esc(diagnosis.get("cheekbone_note", "颧骨柔和修饰")),
        "{{JAWLINE_NOTE}}": _esc(diagnosis.get("jawline_note", "锁骨层次更显瘦")),
        "{{FACE_SHAPE}}": _esc(diagnosis.get("face_shape", "鹅蛋脸")),
        "{{CROWN_ADVICE}}": _esc(diagnosis.get("crown_advice", "垫高颅顶")),
        "{{GOLDEN_ZONE}}": _esc(diagnosis.get("golden_zone", "下颌至锁骨")),
        "{{TONY_LENGTH}}": _esc(tony.get("length", "锁骨下 2cm")),
        "{{TONY_BANGS}}": _esc(tony.get("bangs", "法式八字刘海")),
        "{{TONY_LAYERS}}": _esc(tony.get("layers", "脸周高层次羽毛收尾")),
        "{{TONY_PERM}}": _esc(tony.get("perm", "32mm 自然大卷")),
        "{{SWATCHES_HTML}}": swatches_html,
        "{{TOP3_HTML}}": "".join(top_cards_html),
        "{{AVOID_HTML}}": "".join(avoid_cards_html),
        "{{STRIP_THUMBS_HTML}}": strip_thumbs,
        "{{TOTAL_STYLES}}": str(len(tryon_images)),
    }

    rendered = template
    for k, v in replacements.items():
        rendered = rendered.replace(k, v)

    out_png_path.parent.mkdir(parents=True, exist_ok=True)
    html_file = out_html_path or out_png_path.with_suffix(".html")
    html_file.write_text(rendered, encoding="utf-8")

    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--force-device-scale-factor={scale}",
        "--window-size=1242,1656",
        f"--screenshot={out_png_path.resolve()}",
        _file_uri(html_file),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not out_png_path.is_file():
        raise RuntimeError(
            f"Headless browser render failed (exit {proc.returncode}): {proc.stderr[:400]}"
        )
    return out_png_path
