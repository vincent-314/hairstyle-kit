"""Pluggable image generation & vision diagnosis providers (Volcengine Ark Seedream, OpenAI-compatible, Dry-Run)."""

from __future__ import annotations

import base64
import json
import mimetypes
import shutil
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from hkit.config import Config
from hkit.prompts import DIAGNOSIS_SYSTEM_PROMPT


def _to_data_uri(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _http_json(url: str, payload: dict[str, Any], api_key: str, timeout: int = 120) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {err_body[:400]}") from exc


def _save_image_from_response(data_item: dict[str, Any], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if data_item.get("b64_json"):
        out_path.write_bytes(base64.b64decode(data_item["b64_json"]))
        return out_path
    if data_item.get("url"):
        req = urllib.request.Request(data_item["url"], headers={"User-Agent": "hairstyle-kit/0.1"})
        with urllib.request.urlopen(req, timeout=120) as r:
            out_path.write_bytes(r.read())
        return out_path
    raise RuntimeError(f"Provider returned neither url nor b64_json: {data_item}")


def _ratio_to_size(ratio: str, quality: str = "2K") -> str:
    scale = 1.0 if quality.upper() == "2K" else (0.75 if quality.upper() == "1.5K" else 1.25)
    base_map = {
        "3:4": (1728, 2304),
        "4:3": (2304, 1728),
        "1:1": (2048, 2048),
        "9:16": (1440, 2560),
        "2:3": (1664, 2496),
    }
    w, h = base_map.get(ratio, (1728, 2304))
    w = int(round((w * scale) / 64) * 64)
    h = int(round((h * scale) / 64) * 64)
    return f"{w}x{h}"


class ArkSeedreamProvider:
    """Volcengine Ark Seedream multi-image reference generation provider."""

    name = "ark"

    def __init__(self, cfg: Config, model: str | None = None) -> None:
        if not cfg.ark_api_key:
            raise ValueError("Missing ARK_API_KEY in environment or .env (or use --provider dry-run).")
        self.api_key = cfg.ark_api_key
        self.base_url = cfg.ark_base_url
        self.model = model or cfg.ark_image_model

    def generate(
        self,
        portrait_path: Path,
        reference_path: Path,
        prompt: str,
        out_path: Path,
        ratio: str = "3:4",
        quality: str = "2K",
    ) -> Path:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "image": [_to_data_uri(portrait_path), _to_data_uri(reference_path)],
            "size": _ratio_to_size(ratio, quality),
            "response_format": "url",
            "watermark": False,
        }
        resp = _http_json(f"{self.base_url}/images/generations", payload, self.api_key)
        items = resp.get("data") or []
        if not items:
            raise RuntimeError(f"Empty image response from Ark: {resp}")
        return _save_image_from_response(items[0], out_path)


class OpenAIImageProvider:
    """OpenAI-compatible image generation endpoint accepting multi-image references."""

    name = "openai"

    def __init__(self, cfg: Config, model: str | None = None) -> None:
        if not cfg.openai_api_key:
            raise ValueError("Missing OPENAI_API_KEY in environment or .env (or use --provider dry-run).")
        self.api_key = cfg.openai_api_key
        self.base_url = cfg.openai_base_url
        self.model = model or cfg.openai_image_model

    def generate(
        self,
        portrait_path: Path,
        reference_path: Path,
        prompt: str,
        out_path: Path,
        ratio: str = "3:4",
        quality: str = "2K",
    ) -> Path:
        size = "1024x1536" if ratio in ("3:4", "2:3", "9:16") else "1024x1024"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "image": [_to_data_uri(portrait_path), _to_data_uri(reference_path)],
            "size": size,
            "n": 1,
        }
        resp = _http_json(f"{self.base_url}/images/generations", payload, self.api_key)
        items = resp.get("data") or []
        if not items:
            raise RuntimeError(f"Empty image response from OpenAI-compatible gateway: {resp}")
        return _save_image_from_response(items[0], out_path)


class DryRunImageProvider:
    """Zero-cost local provider for testing & demos without calling paid APIs."""

    name = "dry-run"

    def generate(
        self,
        portrait_path: Path,
        reference_path: Path,
        prompt: str,
        out_path: Path,
        ratio: str = "3:4",
        quality: str = "2K",
    ) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # In dry-run mode, use the reference demo preview if available so downstream
        # grid/report builders show visually distinct cards cleanly.
        src = reference_path if reference_path.is_file() else portrait_path
        shutil.copy2(src, out_path)
        return out_path


def get_image_provider(provider_name: str, cfg: Config, model: str | None = None):
    key = provider_name.lower().strip()
    if key == "dry-run":
        return DryRunImageProvider()
    if key in ("ark", "seedream"):
        return ArkSeedreamProvider(cfg, model=model)
    if key == "openai":
        return OpenAIImageProvider(cfg, model=model)
    raise ValueError(f"Unsupported image provider: {provider_name!r} (expected: ark, openai, dry-run)")


def run_vision_diagnosis(
    portrait_path: Path,
    styles: list[dict[str, Any]],
    cfg: Config,
    provider: str = "dry-run",
    client_label: str = "Demo Client",
    model: str | None = None,
) -> dict[str, Any]:
    """Produce structured facial-proportion diagnosis JSON via Vision LLM or dry-run."""
    if provider == "dry-run":
        top = styles[:3] if len(styles) >= 3 else styles
        avoid = styles[-2:] if len(styles) >= 5 else styles[:2]
        return {
            "client_label": client_label,
            "face_shape": "柔润鹅蛋微圆脸",
            "facial_thirds": "1 : 1.04 : 0.96",
            "crown_advice": "建议垫高 1.5cm 增强头包脸",
            "golden_zone": "下颌至锁骨下 3cm",
            "cheekbone_note": "颧骨轻度外扩 → 八字侧修饰",
            "jawline_note": "下颌柔顺 · 锁骨层次更显瘦",
            "top_recommendations": [
                {
                    "code": s["code"],
                    "name": s["title"],
                    "reason": s.get("fit_note") or "修饰颧骨与下颌线条",
                }
                for s in top
            ],
            "avoid_styles": [
                {
                    "code": s["code"],
                    "name": s["title"],
                    "tag": "慎选 · 易显轮廓厚重",
                    "reason": "横向膨胀或重心偏低，容易削弱脸周轻盈感",
                }
                for s in avoid
            ],
            "tony_spec": {
                "length": "锁骨下 2–3cm 轻层次",
                "bangs": "法式八字刘海 · 颧骨处自然转折",
                "layers": "脸周高层次羽毛收尾，避免一刀切厚重感",
                "perm": "32mm 大杠自然外翻 + 发根摩根烫垫顶",
            },
            "color_swatches": [
                {"name": "冷黑茶", "hex": "#2A221E"},
                {"name": "摩卡棕", "hex": "#593C2C"},
                {"name": "蜂蜜栗", "hex": "#7A5438"},
            ],
        }

    if provider in ("ark", "doubao"):
        api_key = cfg.ark_api_key
        base_url = cfg.ark_base_url
        vlm_model = model or cfg.ark_vision_model
        if not api_key:
            raise ValueError("Missing ARK_API_KEY for Ark vision diagnosis.")
    else:
        api_key = cfg.openai_api_key or cfg.ark_api_key
        base_url = cfg.openai_base_url if cfg.openai_api_key else cfg.ark_base_url
        vlm_model = model or (cfg.openai_vision_model if cfg.openai_api_key else cfg.ark_vision_model)
        if not api_key:
            raise ValueError("Missing OPENAI_API_KEY (or ARK_API_KEY) for vision diagnosis.")

    catalog_text = "\n".join(
        f"- {s['code']}: {s['title']} ({s.get('description', '')})" for s in styles
    )
    payload = {
        "model": vlm_model,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": DIAGNOSIS_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"客户标识：{client_label}\n候选发型列表：\n{catalog_text}\n请输出严格 JSON 诊断结果。",
                    },
                    {"type": "image_url", "image_url": {"url": _to_data_uri(portrait_path)}},
                ],
            },
        ],
    }
    resp = _http_json(f"{base_url}/chat/completions", payload, api_key)
    content = resp["choices"][0]["message"]["content"].strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.startswith("json"):
            content = content[4:].strip()
    return json.loads(content)
