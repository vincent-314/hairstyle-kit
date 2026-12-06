# ✂️ hairstyle-kit (`hkit`)

**English** | [简体中文](./README_ZH.md)

> **Stop gambling at the hair salon.**  
> An Open-Core CLI pipeline that turns **1 front-facing selfie** into **identity-locked 2K hairstyle try-ons**, **multi-style comparison grids**, and a **magazine-grade facial-proportion consultation report** — powered by **Volcengine Ark Seedream / OpenAI-compatible APIs** and **deterministic HTML/CSS/SVG → Headless Chrome 2x Retina rendering**.

<p align="center">
  <img src="./assets/demo_9grid.jpg" width="47%" alt="Same-face 9 hairstyle comparison grid" />
  &nbsp;&nbsp;
  <img src="./assets/demo_report_sample.png" width="47%" alt="Deterministic 2x Retina Bespoke Consultation Report" />
</p>

*(Left: 100% original copyright-free demo showing 9 everyday wearable Asian hairstyles on the exact same face. Right: Real 2x Retina consultation dossier rendered directly by `hkit report`.)*

---

## Why `hairstyle-kit`?

Most consumer "AI hairstyle filter" apps distort your real bone structure into a generic beauty-filter face, paste flat plastic hair stickers, and never tell you **which cut actually flatters your face shape** or **what to tell your stylist**.

`hairstyle-kit` solves this with a **hybrid engineering architecture**:

1. **Perceptual Reference Library Deduplicator (`hkit dedup`)**: Cleans raw hairstyle reference folders via exact `SHA-256` + `dHash` + normalized grayscale cosine similarity (mirror-invariant) and auto-detects blank/low-res images, exporting a visual audit sheet + `manifest.json`.
2. **Identity-Locked Multi-View Transfer (`hkit tryon`)**: Battle-tested prompt engineering for **Volcengine Ark Seedream (5.5 / 5.0)** and **OpenAI-compatible** image endpoints. Extracts ONLY hair geometry, parting, curl diameter, and color — even from 2×2 / 3-view white mannequin sheets — while blocking grid bleed, mannequin texture, sunglasses, necklaces, beards, and watermarks.
3. **Structured Face-Proportion Diagnosis (`hkit diagnose`)**: Calls any OpenAI-compatible Vision LLM to output strict JSON: facial thirds (`三庭`), cheekbone/jawline notes, Top 3 flattering styles, 2 styles to avoid (with reasons), hair color swatches, and an actionable stylist spec sheet.
4. **Zero-Garbled-Text Consultation Report (`hkit report`)**: Never ask a diffusion model to draw Chinese/English typography! `hkit` injects your diagnosis JSON + try-on images into an editorial HTML/CSS/SVG template and renders a crisp **2484 × 3312 (2x Retina)** dossier using your local Chrome or Edge browser — zero Playwright download required.

```mermaid
flowchart LR
  A["Raw Hair Reference Folder"] -->|"hkit dedup"| B["Clean manifest.json + Audit Sheet"]
  C["User Front Selfie (1-3 photos)"] --> D["hkit tryon\n(Seedream / OpenAI-Compat)"]
  B --> D
  D --> E["Tier A: 2K Try-On Photos\n+ Labeled 3x3 / 4x4 Grid (hkit grid)"]
  C --> F["hkit diagnose\n(Vision LLM JSON)"]
  B --> F
  E --> G["hkit report\n(HTML/CSS/SVG -> Chrome 2x Retina)"]
  F --> G
  G --> H["Tier B: Bespoke Consultation Dossier PNG"]
```

---

## Quickstart (60-Second Dry-Run Pipeline Verification — No API Key Needed)

> **What is `--provider dry-run`?** It does **not** call any image/vision model or generate new AI faces locally. Instead, it uses the 9 built-in copyright-free demo images in `assets/demo_styles/` so you can verify your local Python environment, Pillow grid builder, and Chrome 2x Retina report renderer in 5 seconds before plugging in an API key. To try hairstyles on your **own selfie**, configure Volcengine Ark (`--provider ark`) or an OpenAI-compatible API key below.

### 1. Requirements
- **Python 3.10+**
- **Pillow** (`pip install Pillow`) — the **only** runtime dependency!
- **Chrome, Edge, or Chromium** installed locally (auto-detected for `hkit report`).

### 2. Install

```bash
git clone https://github.com/vincent-314/hairstyle-kit.git
cd hairstyle-kit
pip install -e .
# Or with uv:
# uv sync
```

Check your local environment:

```bash
hkit doctor
```

### 3. Run the Full End-to-End Dry-Run Verification (5 Seconds)

```bash
hkit pipeline \
  --portrait assets/demo_styles/sample_portrait.jpg \
  --styles assets/demo_styles/manifest.example.json \
  --out ./output/demo_run \
  --provider dry-run
```

This immediately produces:
- `./output/demo_run/tier_a_comparison_grid.jpg` — Labeled 3×3 comparison sheet
- `./output/demo_run/diagnosis.json` — Structured facial proportion & stylist spec JSON
- `./output/demo_run/tier_b_consultation_report.png` — 2484×3312 Retina consultation report

---

## Running with Real Models (Where to Put Your Photos & API Keys)

### 1. Configure Your API Key (`.env` or System Env Vars)

`hairstyle-kit` reads non-empty keys from a local `.env` file first, then falls back to your OS global environment variables (`.env` is gitignored so your key is never committed):

```bash
cp .env.example .env
```

```env
# Volcengine Ark (single ARK_API_KEY powers BOTH Seedream 5.5 try-on & Doubao Vision diagnosis!)
ARK_API_KEY=your_ark_api_key
ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
ARK_IMAGE_MODEL=doubao-seedream-5-5-261028
ARK_VISION_MODEL=doubao-seed-2-1-pro-260915

# Optional: OpenAI-Compatible Vision / Image Provider
OPENAI_API_KEY=your_openai_compat_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_VISION_MODEL=gpt-4o-mini
```

Run `hkit doctor` to verify that `ark_seedream.configured` (or `openai_compat.configured`) is `true`.

### 2. Initialize Local Workspace & Place Your Files

Run `hkit init` to create a clean, **gitignored** `work/` directory (safe for personal selfies & private hairstyle libraries — never pushed to GitHub):

```bash
hkit init
```

This creates the exact folder layout below:

```text
hairstyle-kit/
├── .env                    # Optional local API keys (gitignored)
└── work/                   # Entire folder is gitignored!
    ├── portrait/           # 👈 Drop 1 clear, front-facing natural-light selfie here (e.g., me.jpg)
    ├── raw_styles/         # 👈 Drop 5–30 hairstyle reference images (.jpg/.png) here
    ├── cleaned/            # Auto-generated by `hkit dedup` (manifest.json + visual audit sheet)
    └── output/             # Final try-on photos, comparison grid, diagnosis.json & 2x report PNG
```

> **Portrait tips**: Use a front-facing, eye-level photo in even natural daylight with minimal beauty-filter distortion; tie hair back or tuck behind ears if possible so your true jawline & cheekbones are visible.  
> **Reference tips**: Provide at least **5 reference images** so the Tier B consultation report can select **3 TOP recommendations + 2 Avoid styles**.

### 3. Run the Full Real Pipeline

**Fastest way (pass folders directly — no manual `manifest.json` needed):**

```bash
hkit pipeline \
  --portrait work/portrait \
  --styles work/raw_styles \
  --out work/output \
  --provider ark \
  --gender female \
  --quality 2K \
  --ratio 3:4
```

**Recommended production workflow (deduplicate + label Chinese/English style titles first):**

```bash
# 1. Deduplicate your raw reference folder & generate manifest.json + visual audit sheet
hkit dedup --input work/raw_styles --out work/cleaned

# (Optional) Edit `title` fields in `work/cleaned/manifest.json` to readable hairstyle names

# 2. Run the full end-to-end Tier A + Tier B pipeline in one command
hkit pipeline \
  --portrait work/portrait \
  --styles work/cleaned/manifest.json \
  --out work/output \
  --provider ark \
  --gender female \
  --quality 2K \
  --ratio 3:4 \
  --client "CLIENT-001"
```

> Use `--gender male` for men's hairstyles. If you use a custom Volcengine Ark endpoint ID (`ep-...`), pass `--image-model ep-xxxx` or set `ARK_IMAGE_MODEL` in `.env`. All step commands (`hkit tryon`, `hkit grid`, `hkit diagnose`, `hkit report`) can also be run individually — run `hkit <cmd> --help` for full options.

---

## Open-Core Boundary & Services

To respect image copyright and keep this repository 100% clean, `hairstyle-kit` follows an **Open-Core** model:

| Component | Availability | What's Included |
|---|---|---|
| **Core Engine (`hairstyle-kit`)** | **100% Open Source (MIT)** | Deduplicator, anti-drift prompt templates, Ark Seedream & OpenAI-compat providers, comparison grid builder, HTML/CSS/SVG → Chrome 2x Retina report renderer, and 9 original copyright-free demo assets. |
| **Don't want to configure Python / API keys?** | **Managed Service (C-End)** | Send 1–3 clear front selfies to receive curated Asian wearable try-on packs (16–30 styles) or a human-reviewed 1v1 Bespoke Hairstyle Consultation Report. Scan WeChat QR below or add **`vincevincevinceJ`** (note: `Hair Try-On`). |
| **Hair Salons & Wig E-Commerce** | **B2B Custom / White-Label** | Custom in-store iPad/Web fitting station loaded with your salon's signature cuts or wig SKUs to lift perm/color conversion rates. Scan WeChat QR below or add **`vincevincevinceJ`** (note: `Salon B2B`). |

<p align="center">
  <img src="./assets/wechat_qr.jpg" width="180" alt="WeChat QR Code - Vince J" /><br/>
  <sub><b>WeChat:</b> <code>vincevincevinceJ</code> (Note: <code>Hair Try-On</code> or <code>Salon B2B</code>)</sub>
</p>

---

## Privacy & Ethical Notice

- Do **not** upload third-party celebrity portraits or copyrighted salon photographs into public repositories.
- When running this pipeline for clients, obtain explicit consent and delete client selfies after delivery (recommended retention window: ≤ 7 days).

## License

MIT License — see [LICENSE](./LICENSE).
