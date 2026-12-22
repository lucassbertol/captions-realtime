"""Model catalog, storage and downloads.

Everything is downloaded once, for free, from public servers (no account,
key or token) into the data folder (see paths.py) and then used offline:

- speech models: faster-whisper conversions on Hugging Face (MIT license):
  English-only (.en, distil) and multilingual ones
- translator: the original Helsinki-NLP Opus-MT en->pt model (CC-BY 4.0),
  converted on this PC with CTranslate2 (numpy only, no torch)
- GPU pack (optional): NVIDIA cuBLAS + cuDNN runtime wheels from PyPI
- subtitle readers (OCR): PaddleOCR models in ONNX from the RapidOCR project
  (Apache-2.0), checked by SHA256
- translators between other languages: Opus-MT pairs (CC-BY 4.0), converted
  on this PC like the en->pt one
"""
import hashlib
import json
import os
import shutil
import ssl
import threading
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from .paths import WINDOWS, data_dir

DATA_DIR = data_dir()
MODELS_DIR = DATA_DIR / "models"
CUDA_DIR = DATA_DIR / "cuda"

Progress = Callable[[int, int, str], None]  # bytes done, bytes total, message


class Cancelled(Exception):
    pass


class ModelMissing(Exception):
    pass


@dataclass(frozen=True)
class Item:
    key: str          # folder name / config value
    title: str
    note: str
    size_mb: int      # download size
    kind: str         # "speech" | "translator" | "gpu" | "ocr" | "opus"
    repo: str = ""
    url: str = ""     # zip of an Opus-MT model
    files: tuple = ()  # ocr: ((file name, url, sha256), ...)


SPEECH = [
    Item("tiny.en", "tiny.en", "Muito rápido · menos preciso", 78, "speech",
         "Systran/faster-whisper-tiny.en"),
    Item("base.en", "base.en", "Rápido · bom para PC sem placa de vídeo", 148, "speech",
         "Systran/faster-whisper-base.en"),
    Item("small.en", "small.en", "Equilibrado · recomendado", 486, "speech",
         "Systran/faster-whisper-small.en"),
    Item("distil-large-v3", "distil-large-v3", "Mais preciso · só p/ placas fortes (RTX 3060+)", 1516,
         "speech", "Systran/faster-distil-whisper-large-v3"),
    Item("medium.en", "medium.en", "Preciso · lento (~1 s por atualização numa GTX 1650)", 1530, "speech",
         "Systran/faster-whisper-medium.en"),
]
# multilingual: the only ones that understand speech other than English
SPEECH_MULTI = [
    Item("tiny", "tiny", "Muito rápido · menos preciso", 78, "speech",
         "Systran/faster-whisper-tiny"),
    Item("base", "base", "Rápido · bom para PC sem placa de vídeo", 147, "speech",
         "Systran/faster-whisper-base"),
    Item("small", "small", "Equilibrado · recomendado", 486, "speech",
         "Systran/faster-whisper-small"),
    Item("medium", "medium", "Preciso · lento", 1530, "speech",
         "Systran/faster-whisper-medium"),
    Item("large-v3-turbo", "large-v3-turbo", "Mais preciso · só p/ placas fortes (RTX 3060+)", 1621,
         "speech", "deepdml/faster-whisper-large-v3-turbo-ct2"),
]
TRANSLATOR = Item("opus-en-pt", "Tradutor Inglês → Português (BR)",
                  "Opus-MT da Helsinki-NLP · usado no modo áudio e para traduzir para português",
                  863, "translator")
GPU = Item("cuda", "Aceleração por placa NVIDIA",
           "cuBLAS + cuDNN · deixa tudo bem mais rápido", 1245 if WINDOWS else 1303, "gpu")

_OCR = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/"
OCR = [
    Item("main", "Leitor de legendas", "chinês, japonês, inglês e 40+ línguas latinas", 31, "ocr",
         files=(("det.onnx", _OCR + "PP-OCRv6/det/PP-OCRv6_det_small.onnx",
                 "090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f"),
                ("rec.onnx", _OCR + "PP-OCRv6/rec/PP-OCRv6_rec_small.onnx",
                 "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884"))),
    Item("korean", "Leitor de coreano", "precisa do Leitor de legendas", 13, "ocr",
         files=(("rec.onnx", _OCR + "PP-OCRv5/rec/korean_PP-OCRv5_rec_mobile.onnx",
                 "cd6e2ea50f6943ca7271eb8c56a877a5a90720b7047fe9c41a2e541a25773c9b"),)),
    Item("cyrillic", "Leitor de russo (cirílico)", "precisa do Leitor de legendas", 7, "ocr",
         files=(("rec.onnx", _OCR + "PP-OCRv5/rec/eslav_PP-OCRv5_rec_mobile.onnx",
                 "08705d6721849b1347d26187f15a5e362c431963a2a62bfff4feac578c489aab"),)),
]

_POUTA = "https://object.pouta.csc.fi/"
_NAMES = {"en": "Inglês", "es": "Espanhol", "fr": "Francês", "de": "Alemão", "it": "Italiano",
          "ru": "Russo", "ja": "Japonês", "zh": "Chinês", "ko": "Coreano"}
_PAIRS = [  # (from, to, zip path, download MB)
    ("es", "en", "Tatoeba-MT-models/spa-eng/opus-2021-02-19.zip", 289),
    ("fr", "en", "OPUS-MT-models/fr-en/opus-2020-02-26.zip", 278),
    ("de", "en", "OPUS-MT-models/de-en/opus-2020-02-26.zip", 275),
    ("it", "en", "OPUS-MT-models/it-en/opus-2019-12-18.zip", 318),
    ("ru", "en", "OPUS-MT-models/ru-en/opus-2020-02-26.zip", 284),
    ("ja", "en", "OPUS-MT-models/ja-en/opus-2019-12-18.zip", 281),
    ("zh", "en", "Tatoeba-MT-models/zho-eng/opus-2020-07-17.zip", 289),
    ("ko", "en", "Tatoeba-MT-models/kor-eng/opus-2020-06-17.zip", 289),
    ("en", "es", "Tatoeba-MT-models/eng-spa/opus-2021-02-19.zip", 290),
    ("en", "fr", "OPUS-MT-models/en-fr/opus-2020-02-26.zip", 278),
    ("en", "de", "OPUS-MT-models/en-de/opus-2020-02-26.zip", 275),
    ("en", "it", "OPUS-MT-models/en-it/opus-2019-12-04.zip", 318),
    ("en", "ru", "OPUS-MT-models/en-ru/opus-2020-02-11.zip", 284),
]
OPUS = [Item(f"opus-{a}-{b}", f"Tradutor {_NAMES[a]} → {_NAMES[b]}",
             "Opus-MT da Helsinki-NLP", mb, "opus", url=_POUTA + path)
        for a, b, path, mb in _PAIRS]

OPUS_ZIP = ("https://object.pouta.csc.fi/Tatoeba-MT-models/eng-por/"
            "opusTCv20210807+bt_transformer-big_2022-03-13.zip")
if WINDOWS:
    # cuBLAS 12.9.3 has no Windows wheel; cuDNN must match the cudnn64_9.dll
    # that the CTranslate2 wheel for Windows ships and loads (9.10)
    CUDA_WHEELS = [("nvidia-cublas-cu12", "12.9.1.4"), ("nvidia-cudnn-cu12", "9.10.2.21")]
    WHEEL_TAG, LIB_DIR, LIB_EXT = "win_amd64", "/bin/", ".dll"
else:
    CUDA_WHEELS = [("nvidia-cublas-cu12", "12.9.3.13"), ("nvidia-cudnn-cu12", "9.29.0.40")]
    WHEEL_TAG, LIB_DIR, LIB_EXT = "manylinux", "/lib/", ".so"
HF = "https://huggingface.co"
UA = {"User-Agent": "legenda-ao-vivo"}


def speech_item(key: str) -> Item:
    for it in SPEECH + SPEECH_MULTI:
        if it.key == key:
            return it
    raise KeyError(key)


def opus_item(src: str, tgt: str) -> Item:
    if (src, tgt) == ("en", "pt"):
        return TRANSLATOR
    for it in OPUS:
        if it.key == f"opus-{src}-{tgt}":
            return it
    raise KeyError((src, tgt))


def path_of(item: Item) -> Path:
    if item.kind == "gpu":
        return CUDA_DIR
    if item.kind in ("translator", "opus"):
        return MODELS_DIR / item.key
    if item.kind == "ocr":
        return MODELS_DIR / f"ocr-{item.key}"
    return MODELS_DIR / f"whisper-{item.key}"


def installed(item: Item) -> bool:
    return (path_of(item) / ".ok").exists()


def remove(item: Item) -> None:
    shutil.rmtree(path_of(item), ignore_errors=True)


def disk_mb(item: Item) -> int:
    p = path_of(item)
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) // 1_000_000 if p.exists() else 0


def has_nvidia_gpu() -> bool:
    if WINDOWS:  # the NVIDIA driver installs nvcuda.dll in System32
        system32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
        return (system32 / "nvcuda.dll").exists() or shutil.which("nvidia-smi") is not None
    return Path("/proc/driver/nvidia/version").exists() or shutil.which("nvidia-smi") is not None


def require(item: Item) -> Path:
    if not installed(item):
        raise ModelMissing(f"O modelo \"{item.title}\" não está baixado. "
                           "Abra \"Modelos\" na janela e baixe ele.")
    return path_of(item)


# ---------- downloads ----------

def _ssl_context() -> ssl.SSLContext:
    """Trust the system certificates *and* certifi's: the Python bundled in the
    AppImage does not know where this distro keeps its certificates."""
    ctx = ssl.create_default_context()
    for f in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt",
              "/etc/ssl/ca-bundle.pem", "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem"):
        if os.path.exists(f):
            ctx.load_verify_locations(f)
    try:
        import certifi

        ctx.load_verify_locations(certifi.where())
    except ImportError:
        pass
    return ctx


_CTX = None


def _open(url: str, timeout: int):
    global _CTX
    _CTX = _CTX or _ssl_context()
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout,
                                  context=_CTX)


def _get_json(url: str):
    with _open(url, 30) as r:
        return json.load(r)


def _fetch(url: str, dest: Path, progress: Progress, done: int, total: int, msg: str,
           cancel: threading.Event) -> int:
    """Stream url into dest (via a .part file). Returns the new `done` count."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    with _open(url, 60) as r, open(part, "wb") as f:
        while True:
            if cancel.is_set():
                raise Cancelled
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)
            done += len(block)
            progress(done, total, msg)
    part.replace(dest)
    return done


def _install_speech(item: Item, tmp: Path, progress: Progress, cancel):
    files = [f for f in _get_json(f"{HF}/api/models/{item.repo}/tree/main")
             if f["type"] == "file" and not f["path"].startswith(".") and f["path"] != "README.md"]
    total, done = sum(f.get("size", 0) for f in files), 0
    for f in files:
        done = _fetch(f"{HF}/{item.repo}/resolve/main/{f['path']}", tmp / f["path"],
                      progress, done, total, f"Baixando {f['path']}", cancel)


def _install_translator(item: Item, tmp: Path, progress: Progress, cancel):
    z = tmp / "modelo.zip"
    _fetch(item.url or OPUS_ZIP, z, progress, 0, item.size_mb * 1_000_000, "Baixando tradutor",
           cancel)
    progress(0, 0, "Convertendo tradutor (1 a 2 minutos)…")
    src = tmp / "src"
    with zipfile.ZipFile(z) as zf:
        for name in zf.namelist():
            if name.endswith((".npz", ".vocab.yml", "decoder.yml", ".spm")) and "/" not in name:
                zf.extract(name, src)
    z.unlink()
    if cancel.is_set():
        raise Cancelled
    import ctranslate2

    out = tmp / "ct2"
    ctranslate2.converters.OpusMTConverter(str(src)).convert(
        str(out), quantization="int8_float16", force=True)
    for spm in ("source.spm", "target.spm"):
        shutil.copy(src / spm, out / spm)
    shutil.rmtree(src)
    for f in out.iterdir():
        f.replace(tmp / f.name)
    out.rmdir()


def _install_ocr(item: Item, tmp: Path, progress: Progress, cancel):
    total, done = item.size_mb * 1_000_000, 0
    for name, url, sha in item.files:
        dest = tmp / name
        done = _fetch(url, dest, progress, done, total, f"Baixando {item.title}", cancel)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != sha:
            raise RuntimeError(f"{name}: arquivo corrompido no download, tente de novo")


def _install_gpu(item: Item, tmp: Path, progress: Progress, cancel):
    wheels = []
    for name, version in CUDA_WHEELS:
        info = _get_json(f"https://pypi.org/pypi/{name}/{version}/json")
        url = next(u for u in info["urls"] if WHEEL_TAG in u["filename"]
                   and ("x86_64" in u["filename"] or WINDOWS))
        wheels.append((url["url"], url["size"], url["filename"]))
    total, done = sum(w[1] for w in wheels), 0
    for url, _, fname in wheels:
        whl = tmp / fname
        done = _fetch(url, whl, progress, done, total, f"Baixando {fname.split('-')[0]}", cancel)
        progress(done, total, "Extraindo…")
        libdir = tmp / "lib"
        libdir.mkdir(exist_ok=True)
        with zipfile.ZipFile(whl) as zf:
            for name in zf.namelist():
                # keep only the shared libraries: nvidia/<pkg>/lib/lib*.so* (Linux)
                # or nvidia/<pkg>/bin/*.dll (Windows)
                if LIB_DIR in name and LIB_EXT in name:
                    with zf.open(name) as s, open(libdir / Path(name).name, "wb") as d:
                        shutil.copyfileobj(s, d)
        whl.unlink()


def install(item: Item, progress: Progress, cancel: Optional[threading.Event] = None) -> None:
    """Download (and convert) an item. Safe to cancel: nothing half-done is kept."""
    cancel = cancel or threading.Event()
    final = path_of(item)
    tmp = final.with_name(final.name + ".baixando")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        {"speech": _install_speech, "translator": _install_translator,
         "gpu": _install_gpu, "ocr": _install_ocr, "opus": _install_translator}[item.kind](item, tmp, progress, cancel)
        (tmp / ".ok").write_text("ok")
        shutil.rmtree(final, ignore_errors=True)
        tmp.replace(final)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def migrate_legacy(project_models: Path) -> None:
    """Move models from the old project-local models/ folder to DATA_DIR."""
    if not project_models.is_dir():
        return
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    for d in project_models.iterdir():
        if d.is_dir() and (d / "model.bin").exists() and not (MODELS_DIR / d.name).exists():
            (d / ".ok").write_text("ok")
            shutil.move(str(d), MODELS_DIR / d.name)
