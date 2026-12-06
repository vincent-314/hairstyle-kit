"""Configuration loader and local browser auto-detection."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(dotenv_path: Path) -> None:
    """Minimal zero-dependency .env parser.

    Non-empty values explicitly written in project `.env` take priority over
    global OS environment variables; blank lines or empty values fall back to
    existing OS environment variables.
    """
    if not dotenv_path.is_file():
        return
    for raw_line in dotenv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and val:
            os.environ[key] = val


@dataclass(frozen=True)
class Config:
    ark_api_key: str
    ark_base_url: str
    ark_image_model: str
    ark_vision_model: str
    openai_api_key: str
    openai_base_url: str
    openai_image_model: str
    openai_vision_model: str
    browser_path: str | None


def detect_browser(override: str | None = None) -> str | None:
    """Find a local Chromium-based browser executable for headless HTML-to-PNG rendering."""
    if override and Path(override).is_file():
        return str(Path(override))

    candidates = [
        # Windows
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        # macOS
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        # Linux
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for path in candidates:
        if Path(path).is_file():
            return path

    for exe in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(exe)
        if found:
            return found
    return None


def load_config(cwd: Path | None = None) -> Config:
    base = cwd or Path.cwd()
    _load_dotenv(base / ".env")
    return Config(
        ark_api_key=os.getenv("ARK_API_KEY", "").strip(),
        ark_base_url=os.getenv("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/"),
        ark_image_model=os.getenv("ARK_IMAGE_MODEL", "doubao-seedream-5-5-261028").strip(),
        ark_vision_model=os.getenv("ARK_VISION_MODEL", "doubao-seed-2-1-pro-260915").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        openai_image_model=os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1").strip(),
        openai_vision_model=os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini").strip(),
        browser_path=detect_browser(os.getenv("HKIT_BROWSER_PATH", "").strip() or None),
    )
