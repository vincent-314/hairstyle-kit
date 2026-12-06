"""Unit and end-to-end smoke tests for hairstyle-kit (`hkit`)."""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image

from hkit.cli import main as hkit_main
from hkit.dedup import deduplicate_folder
from hkit.prompts import build_tryon_prompt

REPO_ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = REPO_ROOT / "assets" / "demo_styles"


def test_tryon_prompts_block_artifacts() -> None:
    zh_f = build_tryon_prompt("高层次锁骨发", "轻薄碎发", gender="female", lang="zh")
    assert "严禁拼图" in zh_f and "假人头材质" in zh_f and "珍珠项链" in zh_f

    zh_m = build_tryon_prompt("韩系微分碎盖", "Two Block", gender="male", lang="zh")
    assert "墨镜" in zh_m and "胡须" in zh_m

    en_f = build_tryon_prompt("Layered Lob", gender="female", lang="en")
    assert "Do NOT output a collage" in en_f


def test_dedup_drops_exact_and_blank(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    out = tmp_path / "cleaned"
    raw.mkdir()

    # Copy two distinct demo images + 1 exact duplicate + 1 pure black blank image
    img1 = Image.open(DEMO_DIR / "S01.jpg")
    img2 = Image.open(DEMO_DIR / "S06.jpg")
    img1.save(raw / "a_style.jpg", quality=95)
    img1.save(raw / "a_style_copy.jpg", quality=95)
    img2.save(raw / "b_style.jpg", quality=95)
    Image.new("RGB", (600, 800), (0, 0, 0)).save(raw / "broken_black.png")

    res = deduplicate_folder(raw, out)
    assert res["total_scanned"] == 4
    assert res["kept_count"] == 2
    assert res["dropped_count"] == 2
    assert Path(res["manifest_path"]).is_file()
    assert Path(res["audit_sheet_path"]).is_file()
    # Ensure generated manifest uses clean relative paths that resolve cleanly via _load_manifest
    from hkit.cli import _load_manifest

    loaded = _load_manifest(Path(res["manifest_path"]))
    assert len(loaded) == 2
    for st in loaded:
        assert Path(st["reference_image"]).is_file()


def test_full_pipeline_dry_run_end_to_end(tmp_path: Path) -> None:
    out_dir = tmp_path / "demo_run"
    rc = hkit_main(
        [
            "pipeline",
            "--portrait",
            str(DEMO_DIR / "sample_portrait.jpg"),
            "--styles",
            str(DEMO_DIR / "manifest.example.json"),
            "--out",
            str(out_dir),
            "--provider",
            "dry-run",
            "--scale",
            "1",
        ]
    )
    assert rc == 0

    grid = out_dir / "tier_a_comparison_grid.jpg"
    diag = out_dir / "diagnosis.json"
    report = out_dir / "tier_b_consultation_report.png"

    assert grid.is_file() and grid.stat().st_size > 10_000
    assert diag.is_file()
    parsed = json.loads(diag.read_text(encoding="utf-8"))
    assert len(parsed["top_recommendations"]) == 3
    assert len(parsed["avoid_styles"]) == 2
    assert report.is_file() and report.stat().st_size > 50_000
    with Image.open(report) as im:
        assert im.size == (1242, 1656)


def test_init_and_folder_direct_inputs(tmp_path: Path) -> None:
    ws = tmp_path / "work"
    assert hkit_main(["init", str(ws)]) == 0
    assert (ws / "portrait" / "PUT_YOUR_SELFIE_HERE.txt").is_file()
    assert (ws / "raw_styles" / "PUT_HAIRSTYLE_REFS_HERE.txt").is_file()

    # Drop 1 selfie + 5 styles directly into folders (no manifest.json required)
    Image.open(DEMO_DIR / "sample_portrait.jpg").save(ws / "portrait" / "me.jpg")
    for idx in range(1, 6):
        Image.open(DEMO_DIR / f"S0{idx}.jpg").save(ws / "raw_styles" / f"style_{idx}.jpg")

    out_dir = ws / "output"
    rc = hkit_main(
        [
            "pipeline",
            "--portrait",
            str(ws / "portrait"),
            "--styles",
            str(ws / "raw_styles"),
            "--out",
            str(out_dir),
            "--provider",
            "dry-run",
            "--scale",
            "1",
        ]
    )
    assert rc == 0
    assert (out_dir / "tier_a_comparison_grid.jpg").is_file()
    assert (out_dir / "tier_b_consultation_report.png").is_file()

