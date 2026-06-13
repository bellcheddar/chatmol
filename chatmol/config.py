"""
Persistent configuration for ChatMol.

Settings are stored as JSON in ~/.chatmol/config.json so they survive
PyMOL restarts. Access via get()/get_all()/set().
"""

import json
import os

DEFAULTS = {
    # Ollama connection
    "host": "http://localhost:11434",
    "model": "qwen3.6:27b",
    "temperature": 0.2,
    "timeout": 120,

    # Behaviour
    "auto": True,        # auto-translate unrecognised command-line input
    "debug": False,      # print raw LLM responses to the PyMOL console
    "echo": True,        # echo translated PyMOL commands before running them
    "max_history": 6,    # number of user/assistant exchanges kept for context
}

_CONFIG_DIR = os.path.expanduser("~/.chatmol")
_CONFIG_PATH = os.path.join(_CONFIG_DIR, "config.json")

_config = None


def _load():
    global _config
    cfg = dict(DEFAULTS)
    if os.path.exists(_CONFIG_PATH):
        try:
            with open(_CONFIG_PATH) as fh:
                stored = json.load(fh)
            if isinstance(stored, dict):
                cfg.update(stored)
        except (OSError, ValueError):
            pass
    _config = cfg
    return cfg


def _save(cfg):
    try:
        os.makedirs(_CONFIG_DIR, exist_ok=True)
        with open(_CONFIG_PATH, "w") as fh:
            json.dump(cfg, fh, indent=2, sort_keys=True)
    except OSError as exc:
        print("[ChatMol] Warning: could not save config to %s (%s)" % (_CONFIG_PATH, exc))


def get_all():
    if _config is None:
        _load()
    return _config


def get(key, default=None):
    return get_all().get(key, default)


def set(key, value):
    """Set a config value, coercing strings to the type of the default."""
    cfg = get_all()
    if key not in DEFAULTS:
        raise KeyError("Unknown ChatMol setting: %r (known: %s)" % (key, ", ".join(sorted(DEFAULTS))))
    cfg[key] = _coerce(key, value)
    _save(cfg)
    return cfg[key]


def reset():
    cfg = dict(DEFAULTS)
    global _config
    _config = cfg
    _save(cfg)
    return cfg


def _coerce(key, value):
    default = DEFAULTS[key]
    if isinstance(value, str) and not isinstance(default, str):
        if isinstance(default, bool):
            low = value.strip().lower()
            if low in ("1", "true", "on", "yes", "y"):
                return True
            if low in ("0", "false", "off", "no", "n"):
                return False
            raise ValueError("Expected on/off for %r, got %r" % (key, value))
        if isinstance(default, int):
            return int(value)
        if isinstance(default, float):
            return float(value)
    return value
