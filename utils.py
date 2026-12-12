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