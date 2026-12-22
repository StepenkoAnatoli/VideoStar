"""Small file helpers: read JSON, write a file whole or not at all."""
from __future__ import annotations
import hashlib, json, os


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def publish(path: str, text: str) -> None:
    """A reader never sees half of the file."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def digest(obj) -> str:
    """SHA-256 of the content, whatever its key order or layout in the file."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def seconds(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e6
