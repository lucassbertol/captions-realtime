"""Where the app keeps its files, following each system's convention.

Linux:   ~/.config, ~/.local/share and ~/.cache (or the XDG_* variables)
Windows: %APPDATA% for settings, %LOCALAPPDATA% for models and cache
Read at call time, so tests can point them elsewhere with environment variables.
"""
import os
import sys
from pathlib import Path

APP = "legenda-ao-vivo"
WINDOWS = sys.platform == "win32"


def _env(name: str, fallback: Path) -> Path:
    return Path(os.environ.get(name) or fallback)


def config_dir() -> Path:
    if WINDOWS:
        return _env("APPDATA", Path.home() / "AppData/Roaming") / APP
    return _env("XDG_CONFIG_HOME", Path.home() / ".config") / APP


def data_dir() -> Path:
    if WINDOWS:
        return _env("LOCALAPPDATA", Path.home() / "AppData/Local") / APP
    return _env("XDG_DATA_HOME", Path.home() / ".local/share") / APP


def cache_dir() -> Path:
    if WINDOWS:
        return _env("LOCALAPPDATA", Path.home() / "AppData/Local") / APP / "cache"
    return _env("XDG_CACHE_HOME", Path.home() / ".cache") / APP
