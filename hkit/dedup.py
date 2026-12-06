"""Exact (SHA256) and perceptual (dHash + grayscale cosine) hairstyle library deduplicator."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


@dataclass
class ImageRecord:
    index: int
    file: str
    path: str
    width: int
    height: int
    size_bytes: int
    sha256: str
    is_blank: bool


def _gray_pixels(img: Image.Image) -> list[int]:
    fn = getattr(img, "get_flattened_data", None)
    return list(fn() if fn is not None else img.getdata())


def _dhash_bits(img: Image.Image, hash_size: int = 16) -> list[int]:
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    px = _gray_pixels(gray)
    bits: list[int] = []
    stride = hash_size + 1
    for r in range(hash_size):
        row = px[r * stride : (r + 1) * stride]
        for c in range(hash_size):
            bits.append(1 if row[c + 1] > row[c] else 0)
    return bits


def _hamming(a: list[int], b: list[int]) -> int:
    return sum(x != y for x, y in zip(a, b))


def _gray_unit_vec(img: Image.Image, size: int = 32) -> list[float]:
    gray = img.convert("L").resize((size, size), Image.Resampling.LANCZOS)
    vals = [float(p) for p in _gray_pixels(gray)]
    mean = sum(vals) / len(vals)
    centered = [v - mean for v in vals]
    norm = math.sqrt(sum(v * v for v in centered))
    if norm < 1e-6:
        return [0.0] * len(vals)
    return [v / norm for v in centered]


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _is_nearly_blank(img: Image.Image) -> bool:
    gray = img.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    vals = _gray_pixels(gray)
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    return var < 4.0  # pure black/white/solid placeholder image


def deduplicate_folder(
    input_dir: Path,
    output_dir: Path,
    hamming_threshold: int = 24,
    cosine_threshold: float = 0.94,
    min_side: int = 320,
    copy_kept: bool = True,
) -> dict:
    """Scan a reference hairstyle folder, drop blank/low-res/exact/near-duplicates,
    and write a visual audit contact sheet plus JSON report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(
        p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    )

    records: list[ImageRecord] = []
    sigs: list[tuple[list[int], list[int], list[float], list[float]]] = []
    dropped: list[dict] = []

    for p in files:
        raw = p.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        try:
            with Image.open(p) as im:
                im.load()
                w, h = im.size
                blank = _is_nearly_blank(im)
                if blank:
                    dropped.append({"file": p.name, "reason": "blank_or_solid_image"})
                    continue
                if min(w, h) < min_side:
                    dropped.append({"file": p.name, "reason": f"low_res_{w}x{h}"})
                    continue
                dh = _dhash_bits(im, 16)
                dh_f = _dhash_bits(ImageOps.mirror(im), 16)
                vec = _gray_unit_vec(im, 32)
                vec_f = _gray_unit_vec(ImageOps.mirror(im), 32)
        except Exception as exc:
            dropped.append({"file": p.name, "reason": f"unreadable:{exc}"})
            continue

        rec = ImageRecord(
            index=len(records),
            file=p.name,
            path=str(p),
            width=w,
            height=h,
            size_bytes=len(raw),
            sha256=sha,
            is_blank=False,
        )
        records.append(rec)
        sigs.append((dh, dh_f, vec, vec_f))

    # Sort highest-resolution first so we keep the cleanest copy in every duplicate cluster
    order = sorted(range(len(records)), key=lambda i: -(records[i].width * records[i].height))
    kept_indices: list[int] = []

    for i in order:
        rec = records[i]
        dh_i, _, vec_i, _ = sigs[i]
        dup_of: int | None = None
        dup_reason = ""
        for k in kept_indices:
            if rec.sha256 == records[k].sha256:
                dup_of = k
                dup_reason = "exact_sha256"
                break
            dh_k, dh_kf, vec_k, vec_kf = sigs[k]
            ham = min(_hamming(dh_i, dh_k), _hamming(dh_i, dh_kf))
            cos = max(_dot(vec_i, vec_k), _dot(vec_i, vec_kf))
            if ham <= hamming_threshold or cos >= cosine_threshold:
                dup_of = k
                dup_reason = f"perceptual_dup(ham={ham},cos={cos:.3f})"
                break
        if dup_of is not None:
            dropped.append(
                {"file": rec.file, "reason": dup_reason, "duplicate_of": records[dup_of].file}
            )
        else:
            kept_indices.append(i)

    kept_indices.sort()
    kept_records = [records[i] for i in kept_indices]

    kept_dir = output_dir / "kept"
    if copy_kept:
        kept_dir.mkdir(parents=True, exist_ok=True)
        for seq, rec in enumerate(kept_records, start=1):
            dst = kept_dir / f"S{seq:02d}_{rec.file}"
            shutil.copy2(rec.path, dst)

    # Generate visual audit contact sheet for fast human review
    sheet_path = output_dir / "dedup_audit_sheet.jpg"
    if kept_records:
        _build_audit_sheet(kept_records, sheet_path)

    # Emit starter manifest.json ready for `hkit tryon`
    manifest = {
        "styles": [
            {
                "code": f"S{seq:02d}",
                "title": Path(rec.file).stem,
                "description": "",
                "reference_image": (
                    f"kept/S{seq:02d}_{rec.file}"
                    if copy_kept
                    else str(Path(rec.path).resolve())
                ),
            }
            for seq, rec in enumerate(kept_records, start=1)
        ]
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "input_dir": str(input_dir),
        "total_scanned": len(files),
        "kept_count": len(kept_records),
        "dropped_count": len(dropped),
        "manifest_path": str(manifest_path),
        "audit_sheet_path": str(sheet_path) if kept_records else None,
        "kept": [asdict(r) for r in kept_records],
        "dropped": dropped,
    }
    (output_dir / "dedup_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def _build_audit_sheet(records: list[ImageRecord], out_path: Path, cols: int = 5) -> None:
    cell_w, cell_h = 240, 300
    rows = (len(records) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (244, 242, 238))
    draw = ImageDraw.Draw(canvas)
    for seq, rec in enumerate(records):
        r, c = divmod(seq, cols)
        x0, y0 = c * cell_w, r * cell_h
        with Image.open(rec.path) as im:
            rgb = im.convert("RGB")
            rgb.thumbnail((cell_w - 12, cell_h - 40), Image.Resampling.LANCZOS)
            px = x0 + (cell_w - rgb.width) // 2
            py = y0 + 32 + (cell_h - 40 - rgb.height) // 2
            canvas.paste(rgb, (px, py))
        draw.rectangle([x0 + 4, y0 + 4, x0 + cell_w - 4, y0 + 28], fill=(28, 25, 22))
        draw.text((x0 + 10, y0 + 10), f"S{seq + 1:02d} {rec.width}x{rec.height}", fill=(255, 255, 255))
    canvas.save(out_path, quality=88)
