"""Gemini REST API: matn (tanlash, imlo, maqola) va rasm (Nano Banana)."""
from __future__ import annotations

import base64
import json
import re
import time

import requests

from . import config

BASE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiError(RuntimeError):
    pass


def _post(model: str, body: dict) -> dict:
    if not config.GEMINI_API_KEY:
        raise GeminiError("GEMINI_API_KEY o'rnatilmagan")
    try:
        r = requests.post(BASE.format(model=model), json=body, timeout=(10, 100),
                          headers={"x-goog-api-key": config.GEMINI_API_KEY})
    except requests.RequestException as e:
        raise TimeoutError(f"{model}: {type(e).__name__}")
    if r.status_code == 404:
        raise LookupError(model)
    if r.status_code in (429, 500, 503):
        raise TimeoutError(f"{model}: HTTP {r.status_code}")
    if r.status_code >= 400:
        raise GeminiError(f"{model}: HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


def _with_fallback(models: list[str], body: dict) -> dict:
    last = None
    for m in models:
        for attempt in range(2):
            try:
                return _post(m, body)
            except LookupError:
                print(f"[ogohlantirish] model topilmadi: {m}, keyingisi sinaladi")
                break
            except TimeoutError as e:
                # Model band (503) yoki kvota (429): biroz kutib qayta urinamiz, keyin keyingi model
                print(f"[ogohlantirish] {e}, qayta urinish {attempt + 1}/2")
                time.sleep(8 * (attempt + 1))
        last = m
    raise GeminiError(f"Hech bir model ishlamadi (oxirgisi: {last})")


def _parts(resp: dict) -> list[dict]:
    try:
        return resp["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise GeminiError(f"Bo'sh javob: {json.dumps(resp)[:300]}")


def text(prompt: str, as_json: bool = False, temperature: float = 0.4):
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature}}
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    out = "".join(p.get("text", "") for p in _parts(_with_fallback(config.TEXT_MODELS, body)))
    if not as_json:
        return out.strip()
    out = re.sub(r"^```(?:json)?|```$", "", out.strip()).strip()
    return json.loads(out)


def image(prompt: str, aspect: str = "4:5") -> bytes:
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"],
                                 "imageConfig": {"aspectRatio": aspect}}}
    for p in _parts(_with_fallback(config.IMAGE_MODELS, body)):
        data = p.get("inlineData") or p.get("inline_data")
        if data and data.get("data"):
            return base64.b64decode(data["data"])
    raise GeminiError("Javobda rasm yo'q")
