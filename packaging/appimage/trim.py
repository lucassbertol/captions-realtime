"""Remove what the app never uses from the AppDir, to keep the AppImage small.

Usage: python trim.py <site-packages dir>
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

site = Path(sys.argv[1])


def rm(*paths):
    for p in paths:
        for q in site.glob(p):
            shutil.rmtree(q) if q.is_dir() else q.unlink()


# 1) PyAV (video decoding, ~105 MB): faster-whisper imports it at load time but
#    only uses it to decode audio files; the app always passes ready-made audio.
rm("av", "av.libs", "av-*.dist-info")
(site / "av").mkdir()
(site / "av" / "__init__.py").write_text(
    '"""Stub: the app never decodes media files (see packaging/appimage/trim.py)."""\n')

# 2) Optional/unused extras
rm("hf_xet", "hf_xet-*", "onnxruntime/transformers", "onnxruntime/quantization",
   "onnxruntime/tools", "onnxruntime/datasets")

# 3) Qt: keep only the modules the app uses, then drop unused Qt libraries/plugins
qt = site / "PyQt5"
KEEP_MODULES = {"QtCore", "QtGui", "QtWidgets", "QtNetwork", "QtDBus", "sip"}
for so in qt.glob("*.so"):
    if so.name.split(".")[0] not in KEEP_MODULES:
        so.unlink()
for pyi in qt.glob("*.pyi"):
    pyi.unlink()
rm("PyQt5/Qt5/qml", "PyQt5/Qt5/translations", "PyQt5/Qt5/bin", "PyQt5/bindings",
   "PyQt5/uic", "PyQt5/Qt5/qsci")
plugins = qt / "Qt5" / "plugins"
KEEP_PLUGINS = {"platforms", "platformthemes", "xcbglintegrations", "imageformats",
                "iconengines", "platforminputcontexts"}
for d in plugins.iterdir():
    if d.name not in KEEP_PLUGINS:
        shutil.rmtree(d)
for p in (plugins / "platforms").iterdir():  # X11 only (the hotkey/overlay need it)
    if "xcb" not in p.name:
        p.unlink()

libdir = qt / "Qt5" / "lib"


def needed(path: Path) -> set[str]:
    out = subprocess.run(["readelf", "-d", str(path)], capture_output=True, text=True).stdout
    return set(re.findall(r"\(NEEDED\).*\[(.+?)\]", out))


roots = list(qt.glob("*.so")) + list(plugins.rglob("*.so"))
keep, todo = set(), [n for r in roots for n in needed(r)]
while todo:
    name = todo.pop()
    if name in keep or not (libdir / name).exists():
        continue
    keep.add(name)
    todo.extend(needed(libdir / name))
for lib in libdir.iterdir():
    if lib.name not in keep:
        lib.unlink()
print("Qt libs mantidas:", ", ".join(sorted(keep)))
