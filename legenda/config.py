"""User settings, saved as JSON in the config folder (see paths.py):
~/.config/legenda-ao-vivo/config.json, or %APPDATA%/legenda-ao-vivo/config.json on Windows."""
import json
from pathlib import Path

from .paths import config_dir

PATH = config_dir() / "config.json"

DEFAULTS = {
    "source": "",          # "" = saída de som padrão
    "model": "small.en",
    "device": "auto",
    "font_size": 30,
    "margin": 90,          # distância da borda de baixo (px)
    "bg_alpha": 150,       # opacidade da faixa escura (0-255)
    "show_en": False,
    "max_words": 9,        # palavras na tela antes de limpar (0 = sem limite)
    "vad_threshold": 0.5,  # certeza mínima do detector de voz (0-1)
    "two_lines": True,     # frase anterior em cima, mais apagada
    "stable": False,       # só palavras confirmadas (+0,5 s)
    # modo "ler legenda da tela"
    "mode": "audio",       # "audio" | "screen"
    "audio_src": "en",     # língua falada no vídeo (modo áudio)
    "audio_tgt": "pt",     # língua da tradução (modo áudio)
    "model_multi": "small",  # modelo de voz para línguas que não são o inglês
    "ocr_src": "en",       # língua da legenda gravada no vídeo
    "ocr_tgt": "pt",       # língua da tradução
    "ocr_area": [],        # [x, y, largura, altura] em pixels reais da tela; [] = não marcada
    "ocr_cover": True,     # a tradução cobre a legenda original
    "window": [],          # posição e tamanho da janela (vazio = automático)
}


def _valid(k: str, v) -> bool:
    from . import langs

    if k == "mode":
        return v in ("audio", "screen")
    if k == "ocr_src":
        return v in langs.SCREEN_SOURCES
    if k == "audio_src":
        return v in langs.AUDIO_SOURCES
    if k in ("ocr_tgt", "audio_tgt"):
        return v in langs.TARGETS
    if k == "window":  # [x, y, w, h] da janela principal
        return v == [] or (len(v) == 4 and all(isinstance(n, int) and not isinstance(n, bool)
                                               for n in v) and v[2] >= 200 and v[3] >= 200)
    if k == "ocr_area":
        return v == [] or (len(v) == 4 and all(isinstance(n, int) and not isinstance(n, bool)
                                               for n in v) and v[2] > 0 and v[3] > 0)
    return True


def load(path: Path = PATH) -> dict:
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    cfg = dict(DEFAULTS)
    for k, default in DEFAULTS.items():
        v = data.get(k)
        if (isinstance(v, type(default)) or (isinstance(default, float) and isinstance(v, int)
                                             and not isinstance(v, bool))) and _valid(k, v):
            cfg[k] = type(default)(v)
    return cfg


def save(cfg: dict, path: Path = PATH) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({k: cfg[k] for k in DEFAULTS if k in cfg}, indent=2))
