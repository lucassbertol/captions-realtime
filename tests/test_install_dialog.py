from PyQt5.QtWidgets import QApplication, QDialog

_APP = QApplication.instance() or QApplication([])

from legenda import models  # noqa: E402
from legenda.install_dialog import InstallDialog  # noqa: E402

A, B = models.TRANSLATOR, models.speech_item("small.en")


class FakeInstall:
    def __init__(self, fail_on=None):
        self.calls, self.fail_on = [], fail_on

    def __call__(self, item, progress, cancel=None):
        self.calls.append(item.key)
        total = item.size_mb * 1_000_000
        progress(total // 2, total, "baixando")
        if self.fail_on == item.key:
            self.fail_on = None                  # fails once
            raise OSError("sem internet")
        progress(total, total, "baixando")


def dialog(items=(A, B), suggested=(), install=None):
    d = InstallDialog(list(items), list(suggested), install=install or FakeInstall(),
                      run=lambda f: f())
    return d


def test_confirm_lists_items_and_total():
    d = dialog()
    text = d.confirm_text()
    assert A.title in text and B.title in text and "1,3 GB" in d.total_lbl.text()
    assert d.go.text().strip() == "Baixar e iniciar"


def test_suggested_is_optional_and_checked():
    d = dialog(suggested=[models.GPU])
    box = d.suggest_boxes[0]
    assert box.isChecked() and "sugerido" in box.text()
    total = (A.size_mb + B.size_mb + models.GPU.size_mb) / 1000  # the GPU pack differs per system
    assert d.chosen() == [A, B, models.GPU] and f"{total:.1f} GB".replace(".", ",") in d.total_lbl.text()
    box.setChecked(False)
    assert d.chosen() == [A, B] and "1,3 GB" in d.total_lbl.text()


def test_downloads_all_then_accepts():
    inst = FakeInstall()
    d = dialog(install=inst, suggested=[models.GPU])
    d.start()
    assert inst.calls == [A.key, B.key, models.GPU.key]
    assert d.result() == QDialog.Accepted and d.installed_gpu


def test_retry_resumes_from_failed_item():
    inst = FakeInstall(fail_on=B.key)
    d = dialog(install=inst)
    d.start()
    assert d.pages.currentWidget() is d.error_page and "sem internet" in d.error_lbl.text()
    assert B.title in d.error_lbl.text()
    d.retry.click()
    assert inst.calls == [A.key, B.key, B.key]                  # A not downloaded again
    assert d.result() == QDialog.Accepted and not d.installed_gpu


def test_cancel_stops_and_rejects():
    d = None

    def install(item, progress, cancel=None):
        progress(1, 10, "baixando")
        d.stop.click()                                           # user presses Cancelar
        assert cancel.is_set()
        raise models.Cancelled()

    d = dialog(install=install)
    d.start()
    assert d.result() == QDialog.Rejected


def test_progress_text():
    seen = []

    def install(item, progress, cancel=None):
        progress(120_000_000, 486_000_000, "baixando")
        seen.append((d.item_lbl.text(), d.total_prog_lbl.text(), d.total_bar.value()))

    d = dialog(items=[A, B], install=install)
    d.start()
    item_txt, total_txt, overall = seen[1]
    assert "2 de 2" in item_txt and B.title in item_txt and "120 de 486 MB" in item_txt
    assert "de 1,3 GB" in total_txt
    assert 0.7 * 1000 < overall < 0.8 * 1000                    # (863 + 120) / 1349


def test_error_text_with_angle_brackets_is_shown():
    def install(item, progress, cancel=None):
        raise OSError("<urlopen error [Errno -3] Temporary failure in name resolution>")

    d = dialog(install=install)
    d.start()
    d.error_lbl.setTextFormat(d.error_lbl.textFormat())
    from PyQt5.QtGui import QTextDocument
    doc = QTextDocument()
    doc.setHtml(d.error_lbl.text())
    assert "Temporary failure" in doc.toPlainText()


def test_failed_suggestion_can_be_skipped():
    inst = FakeInstall(fail_on=models.GPU.key)
    d = dialog(install=inst, suggested=[models.GPU])
    d.start()
    assert d.pages.currentWidget() is d.error_page and d.skip.isVisibleTo(d)
    d.skip.click()
    assert d.result() == QDialog.Accepted and not d.installed_gpu


def test_required_failure_cannot_be_skipped():
    d = dialog(install=FakeInstall(fail_on=B.key))
    d.start()
    assert not d.skip.isVisibleTo(d)


def test_nothing_is_cut_with_big_fonts():
    from PyQt5.QtGui import QFont
    from PyQt5.QtWidgets import QLabel
    d = dialog(suggested=[models.GPU])
    f = QFont(d.font())
    f.setPointSizeF(f.pointSizeF() * 2)              # like a 200% zoom
    d.setFont(f)
    d.show()
    _APP.processEvents()
    for lbl in d.confirm_page.findChildren(QLabel):
        if lbl.isVisibleTo(d) and lbl.text():
            need = lbl.heightForWidth(lbl.width()) if lbl.wordWrap() else lbl.sizeHint().height()
            assert lbl.height() >= need - 1, lbl.text()
    go = d.go.mapTo(d, d.go.rect().bottomLeft()).y()
    assert go <= d.height(), (go, d.height())
    d.close()
