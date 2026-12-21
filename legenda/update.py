"""Check GitHub for a newer release and install it (same code on Linux and Windows).

- Windows (.exe installed by Setup): downloads the new Setup.exe and runs it
  silently. The installer closes this copy, replaces the files and opens the
  app again (see /UPDATE=1 in installer.iss).
- Linux (AppImage): downloads the new AppImage next to the current one and
  swaps the file. The running copy keeps working; the app then restarts.
- Run from source: there is nothing to replace, so only the release page
  is offered.

Each file is checked against the size and SHA256 that GitHub publishes.
"""
import hashlib
import os
import re
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import __version__, models
from .paths import cache_dir

REPO = "lucassbertol/captions-realtime"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
WIN_SUFFIX = "-Windows-x64-Setup.exe"
LINUX_SUFFIX = ".AppImage"


@dataclass
class Release:
    version: str        # "1.4.0"
    notes: str          # markdown
    page: str           # release page in the browser
    asset_url: str = ""  # "" when this kind of install has nothing to download
    asset_name: str = ""
    size: int = 0
    sha256: str = ""


def parse(v: str) -> tuple:
    """"v1.10.2" -> (1, 10, 2). Anything after the numbers is ignored."""
    m = re.match(r"v?(\d+(?:\.\d+)*)", v.strip())
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def newer(remote: str, local: str = __version__) -> bool:
    r, l = parse(remote), parse(local)
    n = max(len(r), len(l))
    return r + (0,) * (n - len(r)) > l + (0,) * (n - len(l))


def kind() -> Optional[str]:
    """How this copy was installed: "exe", "appimage" or None (from source)."""
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        return "exe"
    if sys.platform.startswith("linux") and os.environ.get("APPIMAGE"):
        return "appimage"
    return None


def from_json(data: dict, how: Optional[str]) -> Release:
    rel = Release(version=data.get("tag_name", "").lstrip("v"),
                  notes=data.get("body") or "", page=data.get("html_url", ""))
    suffix = {"exe": WIN_SUFFIX, "appimage": LINUX_SUFFIX}.get(how or "")
    for a in data.get("assets", []) if suffix else []:
        if a.get("name", "").endswith(suffix):
            rel.asset_url = a["browser_download_url"]
            rel.asset_name = a["name"]
            rel.size = int(a.get("size") or 0)
            digest = a.get("digest") or ""
            rel.sha256 = digest[7:] if digest.startswith("sha256:") else ""
            break
    return rel


def check() -> Optional[Release]:
    """The latest release if it is newer than this copy, else None. Raises OSError."""
    rel = from_json(models._get_json(API), kind())
    return rel if newer(rel.version) else None


def target(rel: Release) -> Path:
    """Where the download goes. The AppImage is downloaded beside the current one
    so the final swap is a rename on the same disk."""
    if kind() == "appimage":
        cur = Path(os.environ["APPIMAGE"])
        return cur.with_name("." + cur.name + ".novo")
    return cache_dir() / "update" / rel.asset_name


def download(rel: Release, progress: models.Progress,
             cancel: Optional[threading.Event] = None) -> Path:
    if not rel.asset_url:
        raise OSError("Esta release não tem arquivo para este sistema.")
    cancel = cancel or threading.Event()
    dest = target(rel)
    try:
        models._fetch(rel.asset_url, dest, progress, 0, rel.size,
                      f"Baixando a versão {rel.version}", cancel)
        verify(dest, rel)
    except BaseException:
        for p in (dest, dest.with_name(dest.name + ".part")):
            p.unlink(missing_ok=True)
        raise
    return dest


def verify(path: Path, rel: Release) -> None:
    if rel.size and path.stat().st_size != rel.size:
        raise OSError("O download veio incompleto. Tente de novo.")
    if rel.sha256:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        if h.hexdigest() != rel.sha256.lower():
            raise OSError("O arquivo baixado não confere (SHA256). Tente de novo.")


def apply(path: Path) -> None:
    """Put the downloaded version in place. The caller then quits (Windows: the
    installer reopens the app) or restarts (Linux)."""
    if kind() == "appimage":
        cur = Path(os.environ["APPIMAGE"])
        path.chmod(0o755)
        os.replace(path, cur)
    elif kind() == "exe":
        flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        subprocess.Popen([str(path), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                          "/UPDATE=1"], creationflags=flags, close_fds=True)
    else:
        raise OSError("Instalado a partir do código: atualize pelo git.")


def cleanup() -> None:
    """Remove the Setup.exe left by a finished update."""
    d = cache_dir() / "update"
    if d.is_dir():
        for p in d.iterdir():
            try:
                p.unlink()
            except OSError:
                pass  # the installer may still be running
