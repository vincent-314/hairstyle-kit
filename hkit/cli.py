"""Command-line interface for hairstyle-kit (`hkit`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from hkit import __version__
from hkit.config import load_config
from hkit.dedup import deduplicate_folder
from hkit.grid import build_comparison_grid
from hkit.prompts import build_tryon_prompt
from hkit.providers import get_image_provider, run_vision_diagnosis
from hkit.report import render_diagnosis_report


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _resolve_portrait(portrait_arg: str) -> Path:
    """Accept either a single image file path or a folder containing a portrait image."""
    p = Path(portrait_arg)
    if p.is_dir():
        imgs = sorted(
            f for f in p.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS
        )
        if not imgs:
            raise FileNotFoundError(
                f"No portrait image (.jpg/.png/.webp) found inside folder: {p.resolve()}\n"
                "Tip: Put 1 clear front-facing selfie inside this folder (or pass the image file path directly)."
            )
        return imgs[0].resolve()
    if not p.is_file():
        raise FileNotFoundError(
            f"Portrait image not found: {p.resolve()}\n"
            "Tip: Run `hkit init` and place your front-facing selfie into `work/portrait/`."
        )
    return p.resolve()


def _load_manifest(manifest_path: Path) -> list[dict[str, Any]]:
    """Load hairstyle styles from EITHER a `manifest.json` file OR a raw image directory."""
    if manifest_path.is_dir():
        imgs = sorted(
            f
            for f in manifest_path.iterdir()
            if f.is_file()
            and f.suffix.lower() in IMAGE_EXTS
            and not f.stem.lower().startswith("sample_portrait")
        )
        if not imgs:
            raise FileNotFoundError(
                f"No hairstyle reference images found inside folder: {manifest_path.resolve()}\n"
                "Tip: Put 5–30 hairstyle reference images (.jpg/.png) into `work/raw_styles/`."
            )
        return [
            {
                "code": f"S{seq:02d}",
                "title": img.stem,
                "description": "",
                "reference_image": str(img.resolve()),
            }
            for seq, img in enumerate(imgs, start=1)
        ]

    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Styles manifest or folder not found: {manifest_path.resolve()}\n"
            "Tip: Pass a folder of hairstyle images OR run `hkit dedup --input work/raw_styles --out work/cleaned` first."
        )

    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    styles = data["styles"] if isinstance(data, dict) else data
    base = manifest_path.parent
    resolved: list[dict[str, Any]] = []
    for item in styles:
        ref = Path(item["reference_image"])
        if not ref.is_absolute():
            candidate = (base / ref).resolve()
            if candidate.is_file():
                ref = candidate
            elif ref.resolve().is_file():
                ref = ref.resolve()
            else:
                ref = candidate
        if not ref.is_file():
            raise FileNotFoundError(
                f"Reference image missing for style {item.get('code', '?')}: {ref}"
            )
        resolved.append({**item, "reference_image": str(ref)})
    return resolved


def cmd_init(args: argparse.Namespace) -> int:
    """Scaffold a clean gitignored local workspace (`work/portrait`, `work/raw_styles`, `work/output`)."""
    root = Path(args.dir)
    portrait_dir = root / "portrait"
    raw_styles_dir = root / "raw_styles"
    output_dir = root / "output"
    for d in (portrait_dir, raw_styles_dir, output_dir):
        d.mkdir(parents=True, exist_ok=True)

    (portrait_dir / "PUT_YOUR_SELFIE_HERE.txt").write_text(
        "Put 1 clear, front-facing, natural-light portrait photo here (e.g., me.jpg).\n"
        "请在这里放入 1 张自然光、正面平视、五官清晰的个人自拍（例如 me.jpg）。\n",
        encoding="utf-8",
    )
    (raw_styles_dir / "PUT_HAIRSTYLE_REFS_HERE.txt").write_text(
        "Put 5-30 hairstyle reference images (.jpg/.png) here.\n"
        "Tip: At least 5 styles are recommended so Tier B reports have 3 TOP picks + 2 Avoid picks.\n"
        "请在这里放入 5–30 张你想试戴的发型参考图（建议至少 5 张，方便完整生成 TOP 3 推荐 + 2 款避雷）。\n",
        encoding="utf-8",
    )

    info = {
        "ok": True,
        "workspace": str(root.resolve()),
        "put_selfie_in": str(portrait_dir.resolve()),
        "put_hairstyle_refs_in": str(raw_styles_dir.resolve()),
        "next_commands": [
            f"hkit dedup --input {raw_styles_dir} --out {root / 'cleaned'}",
            f"hkit pipeline --portrait {portrait_dir} --styles {root / 'cleaned' / 'manifest.json'} --out {output_dir} --provider ark",
        ],
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    cfg = load_config()
    info = {
        "version": __version__,
        "python": sys.version.split()[0],
        "browser": {"available": bool(cfg.browser_path), "path": cfg.browser_path},
        "providers": {
            "ark_seedream": {
                "configured": bool(cfg.ark_api_key),
                "image_model": cfg.ark_image_model,
                "vision_model": cfg.ark_vision_model,
            },
            "openai_compat": {
                "configured": bool(cfg.openai_api_key),
                "image_model": cfg.openai_image_model,
                "vision_model": cfg.openai_vision_model,
            },
            "dry_run": {"configured": True},
        },
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def cmd_dedup(args: argparse.Namespace) -> int:
    res = deduplicate_folder(
        input_dir=Path(args.input),
        output_dir=Path(args.out),
        hamming_threshold=args.hamming,
        cosine_threshold=args.cosine,
        min_side=args.min_side,
        copy_kept=not args.no_copy,
    )
    print(
        json.dumps(
            {
                "total_scanned": res["total_scanned"],
                "kept_count": res["kept_count"],
                "dropped_count": res["dropped_count"],
                "manifest_path": res["manifest_path"],
                "audit_sheet_path": res["audit_sheet_path"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_tryon(args: argparse.Namespace) -> int:
    cfg = load_config()
    provider = get_image_provider(args.provider, cfg, model=args.model)
    portrait = _resolve_portrait(args.portrait)
    styles = _load_manifest(Path(args.styles))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    total = len(styles)
    for idx, style in enumerate(styles, start=1):
        code = style["code"]
        title = style.get("title", code)
        desc = style.get("description", "")
        ref_path = Path(style["reference_image"])
        out_path = out_dir / f"{code}_{title}.png"
        if out_path.is_file() and not args.overwrite:
            print(f"[{idx}/{total}] {code} {title}: skipped (already exists)", file=sys.stderr)
            results.append({"code": code, "title": title, "output": str(out_path), "status": "skipped_existing"})
            continue

        print(f"[{idx}/{total}] Generating {code} {title} via {provider.name} ...", file=sys.stderr)
        prompt = build_tryon_prompt(title=title, description=desc, gender=args.gender, lang=args.lang)
        provider.generate(
            portrait_path=portrait,
            reference_path=ref_path,
            prompt=prompt,
            out_path=out_path,
            ratio=args.ratio,
            quality=args.quality,
        )
        results.append({"code": code, "title": title, "output": str(out_path), "status": "generated"})

    index_path = out_dir / "tryon_results.json"
    index_path.write_text(json.dumps({"provider": provider.name, "items": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"provider": provider.name, "count": len(results), "index": str(index_path)}, ensure_ascii=False, indent=2))
    return 0


def cmd_diagnose(args: argparse.Namespace) -> int:
    cfg = load_config()
    portrait = _resolve_portrait(args.portrait)
    styles = _load_manifest(Path(args.styles))
    diag = run_vision_diagnosis(
        portrait_path=portrait,
        styles=styles,
        cfg=cfg,
        provider=args.provider,
        client_label=args.client,
        model=args.model,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(diag, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "diagnosis_path": str(out_path), "face_shape": diag.get("face_shape")}, ensure_ascii=False, indent=2))
    return 0


def cmd_grid(args: argparse.Namespace) -> int:
    in_dir = Path(args.images)
    index_file = in_dir / "tryon_results.json"
    items: list[tuple[str, Path]] = []
    if index_file.is_file():
        data = json.loads(index_file.read_text(encoding="utf-8"))
        for it in data.get("items", []):
            p = Path(it["output"])
            if p.is_file():
                items.append((f"{it['code']} {it['title']}", p))
    else:
        for p in sorted(in_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                items.append((p.stem, p))

    out_path = build_comparison_grid(items=items, out_path=Path(args.out), cols=args.cols, title=args.title)
    print(json.dumps({"ok": True, "count": len(items), "grid_path": str(out_path)}, ensure_ascii=False, indent=2))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    cfg = load_config()
    diagnosis = json.loads(Path(args.diagnosis).read_text(encoding="utf-8"))
    tryon_dir = Path(args.tryon_dir)
    index_file = tryon_dir / "tryon_results.json"

    tryon_map: dict[str, Path] = {}
    if index_file.is_file():
        data = json.loads(index_file.read_text(encoding="utf-8"))
        for it in data.get("items", []):
            p = Path(it["output"])
            if p.is_file():
                tryon_map[it["code"]] = p
    else:
        for p in sorted(tryon_dir.iterdir()):
            if (
                p.is_file()
                and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
                and not p.stem.lower().startswith("sample_portrait")
            ):
                code = p.stem.split("_")[0]
                tryon_map[code] = p

    out_png = render_diagnosis_report(
        portrait_path=_resolve_portrait(args.portrait),
        diagnosis=diagnosis,
        tryon_images=tryon_map,
        out_png_path=Path(args.out),
        browser_override=cfg.browser_path,
        scale=args.scale,
    )
    print(json.dumps({"ok": True, "report_png": str(out_png)}, ensure_ascii=False, indent=2))
    return 0


def cmd_pipeline(args: argparse.Namespace) -> int:
    """Run full Tier A (try-on + comparison grid) + Tier B (diagnosis + consultation report) in one command."""
    out_root = Path(args.out)
    tryon_dir = out_root / "tryon"
    diag_path = out_root / "diagnosis.json"
    grid_path = out_root / "tier_a_comparison_grid.jpg"
    report_path = out_root / "tier_b_consultation_report.png"

    cmd_tryon(
        argparse.Namespace(
            portrait=args.portrait,
            styles=args.styles,
            out=str(tryon_dir),
            provider=args.provider,
            model=args.image_model,
            gender=args.gender,
            lang=args.lang,
            ratio=args.ratio,
            quality=args.quality,
            overwrite=args.overwrite,
        )
    )
    cmd_grid(
        argparse.Namespace(
            images=str(tryon_dir),
            out=str(grid_path),
            cols=args.cols,
            title=args.title,
        )
    )
    diag_provider = args.vision_provider
    if diag_provider == "auto":
        diag_provider = "dry-run" if args.provider == "dry-run" else args.provider
    cmd_diagnose(
        argparse.Namespace(
            portrait=args.portrait,
            styles=args.styles,
            out=str(diag_path),
            provider=diag_provider,
            client=args.client,
            model=args.vision_model,
        )
    )
    cmd_report(
        argparse.Namespace(
            portrait=args.portrait,
            diagnosis=str(diag_path),
            tryon_dir=str(tryon_dir),
            out=str(report_path),
            scale=args.scale,
        )
    )
    print(
        json.dumps(
            {
                "ok": True,
                "tier_a_grid": str(grid_path),
                "tier_b_report": str(report_path),
                "diagnosis_json": str(diag_path),
                "tryon_dir": str(tryon_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="hkit",
        description="hairstyle-kit: Open-Core AI hairstyle try-on & face-proportion consultation report CLI",
    )
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("doctor", help="Check Python, Chrome/Edge, and API provider readiness")
    sp.set_defaults(func=cmd_doctor)

    sp = sub.add_parser("init", help="Create local gitignored work/portrait, work/raw_styles, and work/output folders")
    sp.add_argument("dir", nargs="?", default="work", help="Workspace directory to initialize (default: ./work)")
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser("dedup", help="Deduplicate a local hairstyle reference folder (SHA256 + dHash + cosine)")
    sp.add_argument("--input", required=True, help="Raw reference image directory")
    sp.add_argument("--out", required=True, help="Output directory for cleaned set, audit sheet, and manifest.json")
    sp.add_argument("--hamming", type=int, default=24, help="Max dHash Hamming distance for near-duplicates")
    sp.add_argument("--cosine", type=float, default=0.94, help="Min grayscale cosine similarity for near-duplicates")
    sp.add_argument("--min-side", type=int, default=320, help="Drop images shorter than this pixel size")
    sp.add_argument("--no-copy", action="store_true", help="Audit only without copying kept images")
    sp.set_defaults(func=cmd_dedup)

    sp = sub.add_parser("tryon", help="Batch generate identity-locked hairstyle try-on images (Tier A core)")
    sp.add_argument("--portrait", required=True, help="User front-facing portrait image path")
    sp.add_argument("--styles", required=True, help="Path to styles manifest.json")
    sp.add_argument("--out", required=True, help="Output directory for generated images")
    sp.add_argument("--provider", default="dry-run", choices=["ark", "openai", "dry-run"])
    sp.add_argument("--model", default=None, help="Optional override for image generation model")
    sp.add_argument("--gender", default="female", choices=["female", "male"])
    sp.add_argument("--lang", default="zh", choices=["zh", "en"])
    sp.add_argument("--ratio", default="3:4")
    sp.add_argument("--quality", default="2K")
    sp.add_argument("--overwrite", action="store_true")
    sp.set_defaults(func=cmd_tryon)

    sp = sub.add_parser("diagnose", help="Run Vision LLM face-proportion diagnosis & salon spec extraction (Tier B)")
    sp.add_argument("--portrait", required=True)
    sp.add_argument("--styles", required=True)
    sp.add_argument("--out", required=True, help="Output diagnosis.json path")
    sp.add_argument("--provider", default="dry-run", choices=["ark", "openai", "dry-run"])
    sp.add_argument("--client", default="Client-001")
    sp.add_argument("--model", default=None)
    sp.set_defaults(func=cmd_diagnose)

    sp = sub.add_parser("grid", help="Build a high-res labeled comparison grid (Tier A deliverable)")
    sp.add_argument("--images", required=True, help="Directory of try-on output images")
    sp.add_argument("--out", required=True, help="Output JPG/PNG path")
    sp.add_argument("--cols", type=int, default=3)
    sp.add_argument("--title", default="真脸试发对比总览 · HairStyle-Kit")
    sp.set_defaults(func=cmd_grid)

    sp = sub.add_parser("report", help="Render 2x Retina Bespoke Hairstyle Consultation Report PNG (Tier B)")
    sp.add_argument("--portrait", required=True)
    sp.add_argument("--diagnosis", required=True, help="Path to diagnosis.json")
    sp.add_argument("--tryon-dir", required=True, help="Directory containing try-on outputs")
    sp.add_argument("--out", required=True, help="Output report PNG path")
    sp.add_argument("--scale", type=int, default=2)
    sp.set_defaults(func=cmd_report)

    sp = sub.add_parser("pipeline", help="End-to-end Tier A + Tier B runner (tryon -> grid -> diagnose -> report)")
    sp.add_argument("--portrait", required=True)
    sp.add_argument("--styles", required=True)
    sp.add_argument("--out", required=True)
    sp.add_argument("--provider", default="dry-run", choices=["ark", "openai", "dry-run"])
    sp.add_argument("--vision-provider", default="auto", choices=["auto", "ark", "openai", "dry-run"])
    sp.add_argument("--image-model", default=None)
    sp.add_argument("--vision-model", default=None)
    sp.add_argument("--gender", default="female", choices=["female", "male"])
    sp.add_argument("--lang", default="zh", choices=["zh", "en"])
    sp.add_argument("--ratio", default="3:4")
    sp.add_argument("--quality", default="2K")
    sp.add_argument("--cols", type=int, default=3)
    sp.add_argument("--scale", type=int, default=2)
    sp.add_argument("--client", default="DEMO-001")
    sp.add_argument("--title", default="真脸试发对比总览 · HairStyle-Kit")
    sp.add_argument("--overwrite", action="store_true")
    sp.set_defaults(func=cmd_pipeline)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
