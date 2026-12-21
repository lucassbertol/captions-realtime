"""Find the NVIDIA runtime libraries (cuBLAS/cuDNN) CTranslate2 needs for the GPU.

They come either from pip packages in the Python environment (development
install) or from the optional GPU pack the app downloads (models.GPU).
Linux: the dynamic loader reads LD_LIBRARY_PATH only at process start, so the
app re-executes itself once with it set (see ensure_library_path).
Windows: DLLs are looked up in PATH when they are loaded, so setting it in
this process before CTranslate2 is imported is enough.
"""
import os
import sys
from pathlib import Path

WINDOWS = sys.platform == "win32"
NEEDED = ("cublas64_12.dll", "cudnn_ops64_9.dll") if WINDOWS \
    else ("libcublas.so.12", "libcudnn.so.9")


def lib_dirs() -> list[str]:
    dirs = []
    try:
        import nvidia  # pip packages nvidia-cublas-cu12 / nvidia-cudnn-cu12

        for base in nvidia.__path__:
            for sub in ("cublas", "cudnn"):
                d = Path(base) / sub / ("bin" if WINDOWS else "lib")
                if d.is_dir():
                    dirs.append(str(d))
    except ImportError:
        pass
    from .models import CUDA_DIR

    d = CUDA_DIR / "lib"
    if (CUDA_DIR / ".ok").exists() and d.is_dir():
        dirs.append(str(d))
    return dirs


def libs_available() -> bool:
    found = {f.name for d in lib_dirs() for f in Path(d).iterdir()}
    return all(n in found for n in NEEDED)


def ensure_library_path() -> None:
    """Make the GPU libraries loadable (Linux: re-exec once with LD_LIBRARY_PATH)."""
    dirs = lib_dirs()
    if WINDOWS:
        current = os.environ.get("PATH", "").split(os.pathsep)
        missing = [d for d in dirs if d not in current]
        if missing:
            os.environ["PATH"] = os.pathsep.join(missing + current)
        return
    current = os.environ.get("LD_LIBRARY_PATH", "").split(":")
    missing = [d for d in dirs if d not in current]
    if not missing or os.environ.get("LEGENDA_REEXEC"):
        return
    os.environ["LD_LIBRARY_PATH"] = ":".join(missing + [p for p in current if p])
    os.environ["LEGENDA_REEXEC"] = "1"
    flags = ["-I"] if sys.flags.isolated else []  # AppImage runs Python isolated
    os.execv(sys.executable, [sys.executable, *flags, "-m", "legenda", *sys.argv[1:]])
