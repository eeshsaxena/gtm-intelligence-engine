"""Configuration + environment loading."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

try:  # optional: load a local .env if present
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
OUTPUT_DIR = ROOT / "output"
CACHE_DIR = ROOT / "raw_cache"

USER_AGENT = "GTM-Intelligence-Engine/0.1 (+research prototype; contact via repo)"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip() or "gemini-2.0-flash"
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()


def _load_yaml(name: str) -> dict:
    with open(CONFIG_DIR / name, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def seeds() -> dict:
    return _load_yaml("seeds.yaml")


def scoring() -> dict:
    return _load_yaml("scoring.yaml")


def get_seed(company: str) -> dict | None:
    """Find a seed record by name, alias, or domain stem (case-insensitive)."""
    key = company.strip().lower()
    for c in seeds().get("companies", []):
        names = [c["name"].lower()] + [a.lower() for a in c.get("aliases", [])]
        stem = c.get("domain", "").split(".")[0].lower()
        if key == stem or key in names or any(key == n for n in names):
            return c
    return None
