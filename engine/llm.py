"""LLM provider abstraction.

Gemini (new google-genai SDK) when GEMINI_API_KEY is set, otherwise unavailable
and callers fall back to the deterministic heuristic path. The LLM is used for
TWO things only: (1) extracting facts+quotes from text we fetched, and (2) writing
the seller brief from ALREADY-VERIFIED facts. It never decides a score and is
never asked an open question about a company from memory.
"""
from __future__ import annotations

import json
import re

from . import config


class LLM:
    def __init__(self):
        self.available = False
        self.model = config.GEMINI_MODEL
        self._client = None
        if config.GEMINI_API_KEY:
            try:
                from google import genai

                self._client = genai.Client(api_key=config.GEMINI_API_KEY)
                self.available = True
            except Exception:
                self.available = False

    def generate(self, prompt: str, temperature: float = 0.2, as_json: bool = False):
        if not self.available:
            return None
        try:
            from google.genai import types

            cfg = types.GenerateContentConfig(
                temperature=temperature,
                response_mime_type="application/json" if as_json else "text/plain",
            )
            resp = self._client.models.generate_content(model=self.model, contents=prompt, config=cfg)
            return resp.text
        except Exception:
            return None

    def json(self, prompt: str, temperature: float = 0.1):
        raw = self.generate(prompt, temperature=temperature, as_json=True)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except Exception:
            m = re.search(r"(\{.*\}|\[.*\])", raw, re.S)
            if m:
                try:
                    return json.loads(m.group(1))
                except Exception:
                    return None
            return None
