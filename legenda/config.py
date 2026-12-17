"""User settings, saved as JSON in ~/.config/legenda-ao-vivo/config.json."""
import json
import os
from pathlib import Path

PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) \
    / "legenda-ao-vivo" / "config.json"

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
}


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
        if isinstance(v, type(default)) or (isinstance(default, float) and isinstance(v, int)
                                            and not isinstance(v, bool)):
            cfg[k] = type(default)(v)
    return cfg


def save(cfg: dict, path: Path = PATH) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({k: cfg[k] for k in DEFAULTS if k in cfg}, indent=2))
