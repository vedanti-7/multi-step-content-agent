import json

def parse_json(text: str) -> dict:
    """Parse JSON from model output, tolerating ```json fences."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text.strip())

def require_keys(data: dict, keys: list[str], stage: str) -> None:
    missing = [k for k in keys if k not in data]
    if missing:
        raise ValueError(f"{stage} output missing keys: {missing}")

import re

def strip_citations(text: str) -> str:
    """Remove [S3]-style tags for publishable copy."""
    return re.sub(r"\s*\[S\d+\]", "", text)


MAX_FIELD_CHARS = 300
MAX_LIST_ITEMS = 15

def _clip(v):
    if isinstance(v, str):
        return v[:MAX_FIELD_CHARS]
    if isinstance(v, list):
        return [_clip(x) for x in v[:MAX_LIST_ITEMS]]
    if isinstance(v, dict):
        return {k: _clip(x) for k, x in v.items()}
    return v

def clean_brand(brand: dict) -> dict:
    """Cap field sizes so a huge brief can't blow up prompts or cost."""
    return _clip(brand)