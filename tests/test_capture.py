import numpy as np

from legenda.capture import Stabilizer, XAreaGrabber, changed


def frame(v, w=200, h=40):
    """Dark frame whose white "subtitle" block width depends on v (pixel [0,0] keeps v)."""
    img = np.full((h, w, 4), min(v, 100), np.uint8)
    img[0, 0, 0] = v
    img[10:30, 20:20 + v % (w - 20)] = 255
    return img


def test_changed_threshold():
    a = np.zeros((20, 100), np.float32)
    assert not changed(a, a + 2)
    assert changed(a, a + 20)
    assert changed(None, a)


def test_stabilizer_needs_two_equal_frames():
    s = Stabilizer()
    f1, f2 = frame(0), frame(200)
    assert s.feed(f1) is None           # first frame: not stable yet
    assert s.feed(f1) is not None       # equal to previous and new -> read
    assert s.feed(f1) is None           # already read
    assert s.feed(f2) is None           # changed (fading)
    assert s.feed(f2) is not None


class _Img:
    def __init__(self, v, w, h):
        self.data = bytes([v]) * (w * h * 4)


class _Pix:
    def __init__(self, fail=False):
        self.fail, self.freed = fail, False

    def get_image(self, x, y, w, h, fmt, mask):
        if self.fail:
            raise RuntimeError("BadMatch")
        self.at = (x, y)
        return _Img(255, w, h)

    def free(self):
        self.freed = True


class _Win:
    def __init__(self, pix):
        self.pix = pix

    def composite_name_window_pixmap(self):
        return self.pix


class _Root:
    def __init__(self):
        self.calls = 0

    def get_image(self, x, y, w, h, fmt, mask):
        self.calls += 1
        return _Img(7, w, h)


def grabber(find):
    root = _Root()
    return XAreaGrabber((100, 500, 300, 50), exclude=1, root=root, find_window=find), root


def test_grabber_composite_when_available():
    pix = _Pix()
    g, root = grabber(lambda: (_Win(pix), 40, 60))
    img = g.grab()
    assert g.covered and img.shape == (50, 300, 4) and img[0, 0, 0] == 255
    assert pix.at == (60, 440) and pix.freed and root.calls == 0


def test_grabber_falls_back_when_pixmap_fails():
    g, root = grabber(lambda: (_Win(_Pix(fail=True)), 0, 0))
    img = g.grab()
    assert not g.covered and img[0, 0, 0] == 7 and root.calls == 1


def test_grabber_without_window_uses_root():
    g, root = grabber(lambda: None)
    img = g.grab()
    assert not g.covered and img.shape == (50, 300, 4) and root.calls == 1


def test_grabber_looks_again_when_pixmap_fails():
    # the player window was closed: look for the window below again right away
    wins = [(_Win(_Pix(fail=True)), 0, 0), (_Win(_Pix()), 0, 0)]
    g, root = grabber(lambda: wins.pop(0) if wins else None)
    img = g.grab()
    assert g.covered and img[0, 0, 0] == 255 and root.calls == 0


def test_grabber_refinds_window_often():
    # a player opened over the area should be picked up within half a second
    assert XAreaGrabber.REFIND_S <= 0.5


def _moving(seed, text=True, w=1280, h=110):
    """Colorful moving background (new every frame) with a fixed white subtitle."""
    rng = np.random.default_rng(seed)
    img = rng.integers(0, 190, (h, w, 4), dtype=np.uint8)
    if text:
        img[40:70, 300:900, :3] = 255
    return img


def test_stabilizer_reads_text_over_moving_video():
    s = Stabilizer()
    got = [s.feed(_moving(i)) is not None for i in range(4)]
    assert got.count(True) == 1 and got[1]          # read once, on the 2nd frame


def test_stabilizer_notices_subtitle_gone_over_moving_video():
    s = Stabilizer()
    for i in range(3):
        s.feed(_moving(i))
    got = [s.feed(_moving(10 + i, text=False)) is not None for i in range(3)]
    assert got.count(True) == 1                     # read once more (to clear)


def _strip(text, w=1920, h=160):
    from tests.test_ocr import subtitle_image
    return subtitle_image(text, "en", w, h)


def test_short_subtitle_on_wide_strip_is_read_and_cleared():
    s = Stabilizer()
    blank, short = _strip(""), _strip("No!")
    got = [s.feed(f) is not None for f in (blank, blank, short, short, short, blank, blank, blank)]
    assert got[2:5].count(True) == 1 and got[5:].count(True) == 1   # appears, then clears


def test_short_line_after_long_line_is_read():
    s = Stabilizer()
    long_, short = _strip("I was looking for you everywhere."), _strip("What?")
    got = [s.feed(f) is not None for f in (long_, long_, short, short)]
    assert got == [False, True, False, True]
