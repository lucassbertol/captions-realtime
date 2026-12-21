import hashlib
import os
import sys

import pytest
from PyQt5.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication([])

from legenda import __version__, models, update  # noqa: E402
from legenda.update_dialog import UpdateDialog  # noqa: E402

DATA = {
    "tag_name": "v9.0.0", "body": "## Novo\n- coisa", "html_url": "https://x/rel",
    "assets": [
        {"name": "LegendaAoVivo-x86_64.AppImage", "size": 5,
         "browser_download_url": "https://x/app", "digest": "sha256:" + "a" * 64},
        {"name": "LegendaAoVivo-9.0.0-Windows-x64-Setup.exe", "size": 7,
         "browser_download_url": "https://x/exe", "digest": None},
    ],
}


def test_version_compare():
    assert update.parse("v1.10.2") == (1, 10, 2)
    assert update.newer("1.10.0", "1.9.9")
    assert update.newer("v1.4", "1.3.1")
    assert not update.newer("1.3.1", "1.3.1")
    assert not update.newer("1.3", "1.3.0")
    assert not update.newer("1.2.9", "1.3.0")
    assert not update.newer("lixo", "1.0.0")


def test_picks_the_file_for_this_install():
    app = update.from_json(DATA, "appimage")
    assert (app.version, app.asset_url, app.size, app.sha256) == ("9.0.0", "https://x/app", 5, "a" * 64)
    exe = update.from_json(DATA, "exe")
    assert (exe.asset_url, exe.size, exe.sha256) == ("https://x/exe", 7, "")
    src = update.from_json(DATA, None)
    assert src.asset_url == "" and src.page == "https://x/rel"


def test_check_returns_only_newer(monkeypatch):
    monkeypatch.setattr(models, "_get_json", lambda url: DATA)
    assert update.check().version == "9.0.0"
    monkeypatch.setattr(models, "_get_json", lambda url: {**DATA, "tag_name": "v" + __version__})
    assert update.check() is None


def test_kind(monkeypatch):
    monkeypatch.delenv("APPIMAGE", raising=False)
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert update.kind() is None
    if sys.platform.startswith("linux"):
        monkeypatch.setenv("APPIMAGE", "/x/a.AppImage")
        assert update.kind() == "appimage"
    if sys.platform == "win32":
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        assert update.kind() == "exe"


def _fake_fetch(content: bytes):
    def fetch(url, dest, progress, done, total, msg, cancel):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        progress(len(content), total, msg)
        return len(content)
    return fetch


def _rel(tmp_path, content: bytes, **kw) -> update.Release:
    return update.Release("9.0.0", "", "", asset_url="https://x/f",
                          asset_name="LegendaAoVivo-9.0.0-Windows-x64-Setup.exe", **kw)


def test_download_checks_size_and_sha(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.delenv("APPIMAGE", raising=False)
    body = b"novo!"
    monkeypatch.setattr(models, "_fetch", _fake_fetch(body))
    ok = _rel(tmp_path, body, size=len(body), sha256=hashlib.sha256(body).hexdigest())
    path = update.download(ok, lambda *a: None)
    assert path.read_bytes() == body and path.is_relative_to(tmp_path)

    bad = _rel(tmp_path, body, size=len(body), sha256="0" * 64)
    with pytest.raises(OSError, match="SHA256"):
        update.download(bad, lambda *a: None)
    assert not update.target(bad).exists()      # a bad file is not left behind

    short = _rel(tmp_path, body, size=99)
    with pytest.raises(OSError, match="incompleto"):
        update.download(short, lambda *a: None)


@pytest.mark.skipif(sys.platform == "win32", reason="AppImage é só no Linux")
def test_appimage_is_swapped_in_place(tmp_path, monkeypatch):
    cur = tmp_path / "LegendaAoVivo-x86_64.AppImage"
    cur.write_bytes(b"velho")
    monkeypatch.setenv("APPIMAGE", str(cur))
    monkeypatch.setattr(models, "_fetch", _fake_fetch(b"novo"))
    rel = update.Release("9.0.0", "", "", asset_url="https://x/app",
                         asset_name=cur.name, size=4)
    path = update.download(rel, lambda *a: None)
    assert path.parent == tmp_path               # same disk: the swap is a rename
    update.apply(path)
    assert cur.read_bytes() == b"novo" and os.access(cur, os.X_OK)
    assert not path.exists()


# ---------- dialog ----------

def dialog(check, download=None, how="exe"):
    return UpdateDialog(check=check, download=download or (lambda *a: None),
                        run=lambda f: f(), how=how)


def test_dialog_up_to_date():
    d = dialog(lambda: None)
    assert d.pages.currentWidget() is d.msg_page
    assert "mais nova" in d.msg_title.text()
    assert d.retry.isHidden()


def test_dialog_offline_can_retry():
    calls = []

    def check():
        calls.append(1)
        raise OSError("timed out")
    d = dialog(check)
    assert "internet" in d.msg_text.text() and not d.retry.isHidden()
    d.retry.click()
    assert len(calls) == 2


def test_dialog_downloads_and_hands_over_the_file(tmp_path):
    rel = update.from_json(DATA, "exe")
    got = []
    d = dialog(lambda: rel, download=lambda r, progress, cancel: tmp_path / "setup.exe")
    d.ready.connect(got.append)
    assert d.pages.currentWidget() is d.new_page
    assert "9.0.0" in d.new_title.text() and d.go.text() == "Atualizar agora"
    d.go.click()
    assert got == [tmp_path / "setup.exe"]


def test_dialog_failed_download_retries_the_download():
    rel = update.from_json(DATA, "exe")
    tries = []

    def download(r, progress, cancel):
        tries.append(1)
        if len(tries) == 1:
            raise OSError("O download veio incompleto. Tente de novo.")
        return "ok"
    d = dialog(lambda: rel, download=download)
    d.go.click()
    assert "incompleto" in d.msg_text.text()
    d.retry.click()
    assert len(tries) == 2


def test_dialog_from_source_only_offers_the_page(monkeypatch):
    opened = []
    monkeypatch.setattr("legenda.update_dialog.QDesktopServices.openUrl",
                        lambda url: opened.append(url.toString()))
    rel = update.from_json(DATA, None)
    d = dialog(lambda: rel, how=None)
    assert d.go.text() == "Abrir página" and "git" in d.new_text.text()
    d.go.click()
    assert opened == ["https://x/rel"]
