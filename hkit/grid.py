"""High-resolution labeled comparison grid builder (Tier A deliverable)."""

from __future__ import annotations

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_comparison_grid(
    items: list[tuple[str, Path]],
    out_path: Path,
    cols: int = 3,
    title: str | None = None,
    cell_width: int = 420,
    cell_height: int = 520,
    padding: int = 18,
) -> Path:
    """Compose labeled try-on results into a clean editorial comparison sheet."""
    if not items:
        raise ValueError("No images provided to build_comparison_grid.")

    rows = (len(items) + cols - 1) // cols
    header_h = 84 if title else 0
    total_w = cols * cell_width + (cols + 1) * padding
    total_h = header_h + rows * cell_height + (rows + 1) * padding

    canvas = Image.new("RGB", (total_w, total_h), (249, 245, 238))
    draw = ImageDraw.Draw(canvas)

    if title:
        f_title = _load_font(34)
        draw.text((padding + 4, 24), title, fill=(31, 27, 24), font=f_title)

    f_pill = _load_font(22)

    for idx, (label, img_path) in enumerate(items):
        r, c = divmod(idx, cols)
        x0 = padding + c * (cell_width + padding)
        y0 = header_h + padding + r * (cell_height + padding)

        with Image.open(img_path) as raw:
            im = raw.convert("RGB")
            # Cover-crop to cell_width x cell_height anchored near top (preserve hair crown)
            target_ratio = cell_width / cell_height
            src_ratio = im.width / im.height
            if src_ratio > target_ratio:
                new_w = int(im.height * target_ratio)
                left = (im.width - new_w) // 2
                im = im.crop((left, 0, left + new_w, im.height))
            else:
                new_h = int(im.width / target_ratio)
                top = int((im.height - new_h) * 0.1)
                im = im.crop((0, top, im.width, top + new_h))
            im = im.resize((cell_width, cell_height), Image.Resampling.LANCZOS)

        canvas.paste(im, (x0, y0))

        # Crisp dark label pill at bottom-left
        bbox = draw.textbbox((0, 0), label, font=f_pill)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pill_x0 = x0 + 12
        pill_y1 = y0 + cell_height - 12
        pill_y0 = pill_y1 - th - 14
        pill_x1 = pill_x0 + tw + 24
        draw.rounded_rectangle([pill_x0, pill_y0, pill_x1, pill_y1], radius=10, fill=(28, 24, 21))
        draw.text((pill_x0 + 12, pill_y0 + 6), label, fill=(255, 255, 255), font=f_pill)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return out_path
