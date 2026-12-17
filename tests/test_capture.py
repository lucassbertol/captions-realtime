import numpy as np

from legenda.capture import AreaGrabber, Stabilizer, changed, small_gray


def frame(v, w=200, h=40):
    return np.full((h, w, 4), v, np.uint8)


def test_small_gray_is_reduced_float():
    g = small_gray(frame(100, w=1280, h=110))
    assert g.dtype == np.float32 and max(g.shape) <= 160
    assert abs(float(g.mean()) - 100) < 1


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
    return AreaGrabber((100, 500, 300, 50), exclude=1, root=root, find_window=find), root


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
