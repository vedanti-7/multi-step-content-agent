# logger.py
import json, time, functools
from datetime import datetime, timezone

LOG_FILE = "logs/tool_calls.jsonl"

def log_tool_call(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.time()
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool": fn.__name__,
            "input": {"args": args, "kwargs": kwargs},
        }
        try:
            result = fn(*args, **kwargs)
            entry["output"] = result
            entry["status"] = "ok"
            return result
        except Exception as e:
            entry["status"] = "error"
            entry["error"] = str(e)
            raise
        finally:
            entry["duration_s"] = round(time.time() - start, 3)
            with open(LOG_FILE, "a") as f:
                f.write(json.dumps(entry, default=str) + "\n")
    return wrapper