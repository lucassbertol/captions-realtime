"""Legenda ao vivo: áudio do PC -> legenda traduzida na tela.

Sem opções abre a janela de controle; com opções roda direto pelo terminal.
"""
import argparse
import signal
import sys


def cli(argv):
    ap = argparse.ArgumentParser(prog="legenda", description=__doc__)
    ap.add_argument("--source", help="fonte de áudio .monitor (padrão: saída atual)")
    ap.add_argument("--model", default=None,
                    help="inglês: tiny.en | base.en | small.en (padrão) | medium.en | "
                         "distil-large-v3; outras línguas: tiny | base | small (padrão) | "
                         "medium | large-v3-turbo")
    from . import langs

    ap.add_argument("--lang", default="en",
                    help=f"língua falada: {' '.join(langs.AUDIO_SOURCES)} (padrão en)")
    ap.add_argument("--to", default="pt",
                    help=f"língua da legenda: {' '.join(langs.TARGETS)} (padrão pt)")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--font-size", type=int, default=30)
    ap.add_argument("--show-en", action="store_true", help="mostra o original embaixo")
    ap.add_argument("--max-words", type=int, default=9,
                    help="palavras na tela antes de limpar e começar outra (0 = sem limite)")
    ap.add_argument("--vad", type=float, default=0.5,
                    help="certeza mínima do detector de voz, 0-1 (padrão 0.5)")
    ap.add_argument("--stable", action="store_true",
                    help="mostra só palavras confirmadas (treme menos, +0,5 s)")
    ap.add_argument("--debug", action="store_true", help="mostra tempos no terminal")
    ap.add_argument("--list-sources", action="store_true")
    ap.add_argument("--cli", action="store_true", help="roda sem janela, com as opções padrão")
    args = ap.parse_args(argv)

    if args.lang not in langs.AUDIO_SOURCES:
        ap.error(f"--lang: use uma de {' '.join(langs.AUDIO_SOURCES)}")
    if args.to not in langs.TARGETS:
        ap.error(f"--to: use uma de {' '.join(langs.TARGETS)}")
    if args.model is None:
        args.model = "small.en" if args.lang == "en" else "small"
    if args.model not in {it.key for it in langs.speech_models(args.lang)}:
        ap.error(f"--model {args.model} não entende {langs.AUDIO_SOURCES[args.lang]}")

    if args.list_sources:
        from .audio import list_monitors
        print("\n".join(list_monitors()))
        return

    from PyQt5.QtCore import QTimer
    from PyQt5.QtWidgets import QApplication

    from .engine import Engine
    from .overlay import Overlay

    app = QApplication(sys.argv)
    from .theme import setup_fonts
    setup_fonts(app)
    ov = Overlay(font_size=args.font_size, show_en=args.show_en, max_words=args.max_words)
    ov.set_original_spaced(args.lang not in langs.NO_SPACES)
    eng = Engine()
    timing = [0, 0]
    eng.timing.connect(lambda a, t: timing.__setitem__(slice(None), [a, t]))

    def on_text(kind, pt, en):
        ov.show_text(pt, en, kind=kind)
        if args.debug:
            print(f"{kind:7} [asr {timing[0]} ms · trad {timing[1]} ms] {en}  ->  {pt}",
                  file=sys.stderr)

    def on_status(state, msg):
        print(f"[legenda] {msg}", file=sys.stderr)
        if state in ("stopped", "error"):
            app.quit()

    eng.text.connect(on_text)
    eng.status.connect(on_status)
    eng.start(args.source, args.model, args.device, args.vad, args.stable, args.lang, args.to)
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    tick = QTimer()
    tick.start(200)
    tick.timeout.connect(lambda: None)  # lets Python see Ctrl+C
    app.exec()
    eng.stop()
    eng.wait()


def _windows_setup():
    """The .exe has no console: messages go to the terminal it was started from
    (if any) or to a log file. Also turns on scaling for 125%/150% screens."""
    import ctypes

    if sys.stderr is None or sys.stdout is None:
        if len(sys.argv) > 1 and ctypes.windll.kernel32.AttachConsole(-1):  # parent's console
            out = open("CONOUT$", "w", encoding="utf-8", buffering=1)
        else:
            from .paths import cache_dir

            cache_dir().mkdir(parents=True, exist_ok=True)
            out = open(cache_dir() / "legenda.log", "w", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = out
    # our own taskbar icon and group, not Python's
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("legenda-ao-vivo")

    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QGuiApplication

    QGuiApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling)
    QGuiApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps)
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)


def main():
    from .gpu import ensure_library_path
    from .models import migrate_legacy
    from pathlib import Path

    if sys.platform == "win32":
        _windows_setup()
    ensure_library_path()
    migrate_legacy(Path(__file__).resolve().parent.parent / "models")
    if len(sys.argv) > 1:
        cli(sys.argv[1:])
    else:
        from .gui import main as gui_main
        gui_main()


if __name__ == "__main__":
    main()
