import hashlib, json, os

CACHE_DIR = ".cache"

def _path(namespace: str, payload: dict) -> str:
    key = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{namespace}_{key}.json")

def get(namespace: str, payload: dict):
    if os.getenv("USE_CACHE", "1") != "1":
        return None
    path = _path(namespace, payload)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)["value"]
    return None

def put(namespace: str, payload: dict, value) -> None:
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(_path(namespace, payload), "w") as f:
        json.dump({"value": value}, f)