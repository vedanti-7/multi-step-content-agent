import os, json
from datetime import datetime, timezone
from dotenv import load_dotenv
from openai import OpenAI
from logger import log_tool_call
import cache

load_dotenv()
client = OpenAI()
MODEL = os.getenv("MODEL", "gpt-4o-mini")          # default / cheap model
MODEL_STRONG = os.getenv("MODEL_STRONG", MODEL)     # for writer + reviewer

def _log_usage(model, usage):
    os.makedirs("logs", exist_ok=True)
    with open("logs/usage.jsonl", "a") as f:
        f.write(json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
        }) + "\n")

@log_tool_call
def call_llm(system: str, user: str, max_tokens: int = 1500,
             json_mode: bool = False, model: str | None = None) -> str:
    model = model or MODEL
    payload = {"model": model, "system": system, "user": user,
               "max_tokens": max_tokens, "json_mode": json_mode}

    cached = cache.get("llm", payload)
    if cached is not None:
        return cached                                # free: no API call

    extra = {"response_format": {"type": "json_object"}} if json_mode else {}
    response = client.chat.completions.create(
        model=model,
        max_completion_tokens=max_tokens,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        **extra,
    )
    _log_usage(model, response.usage)
    text = response.choices[0].message.content
    cache.put("llm", payload, text)
    return text