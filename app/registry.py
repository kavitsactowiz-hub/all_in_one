"""Finds every platform file in backend/platforms. No list to maintain."""
import colorsys
import hashlib
import importlib.util
import logging
import re
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

PLATFORM_DIR = Path(__file__).resolve().parent.parent / "platforms"
DEFAULT_TIMEOUT = 45
log = logging.getLogger("allinone")

_cache = {}  # file path -> (modified time, Platform)
_lock = threading.Lock()


@dataclass
class Platform:
    id: str
    name: str
    color: str
    demo: bool = False
    timeout: float = DEFAULT_TIMEOUT
    search: Optional[Callable] = None
    error: Optional[str] = None
    version: int = 0

    def public(self):
        return {"id": self.id, "name": self.name, "color": self.color,
                "demo": self.demo, "error": self.error}


def _auto_color(key):
    hue = int(hashlib.md5(key.encode()).hexdigest()[:4], 16) / 0xFFFF
    r, g, b = colorsys.hls_to_rgb(hue, 0.38, 0.42)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


def _load(path, version):
    platform_id = path.stem
    fallback = Platform(platform_id, platform_id.replace("_", " ").title(),
                        _auto_color(platform_id), version=version)
    try:
        spec = importlib.util.spec_from_file_location(f"platform_{platform_id}", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        search = getattr(module, "search", None)
        if not callable(search):
            raise TypeError("the file has no search(query) function")
        color = str(getattr(module, "COLOR", fallback.color))
        return Platform(
            id=platform_id,
            name=str(getattr(module, "NAME", fallback.name)),
            color=color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else fallback.color,
            demo=bool(getattr(module, "DEMO", False)),
            timeout=float(getattr(module, "TIMEOUT", DEFAULT_TIMEOUT)),
            search=search,
            version=version,
        )
    except (Exception, SystemExit):
        log.exception("Could not load platform file %s", path.name)
        fallback.error = "This platform file failed to load. See the backend terminal."
        return fallback


def get_platforms():
    """Scan the folder; (re)load only files that are new or changed."""
    if str(PLATFORM_DIR) not in sys.path:
        sys.path.append(str(PLATFORM_DIR))  # lets a script import its own _helpers.py
    with _lock:
        found = {}
        for path in sorted(PLATFORM_DIR.glob("*.py")):
            if path.name.startswith("_"):
                continue
            version = path.stat().st_mtime_ns
            cached = _cache.get(path)
            if not cached or cached[0] != version:
                _cache[path] = (version, _load(path, version))
            found[path.stem] = _cache[path][1]
        return found
