"""Window geometry that fits the screen (pure functions, rects are (x, y, w, h))."""

MAX_FRACTION = 0.85


def initial_geometry(hint_w: int, hint_h: int, avail: tuple, frac: float = MAX_FRACTION) -> tuple:
    """Centered on `avail`, at most `frac` of its height (and never wider than it)."""
    ax, ay, aw, ah = avail
    w = min(hint_w, aw)
    h = min(hint_h, int(ah * frac))
    return ax + (aw - w) // 2, ay + (ah - h) // 2, w, h


def _overlap(a: tuple, b: tuple) -> int:
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)


def restore_geometry(saved: list, screens: list) -> tuple | None:
    """Saved geometry if it still sits mostly on a connected screen (cut to fit), else None."""
    if len(saved) != 4:
        return None
    rect = tuple(saved)
    best = max(screens, key=lambda s: _overlap(rect, s), default=None)
    if best is None or _overlap(rect, best) < 0.6 * rect[2] * rect[3]:
        return None
    sx, sy, sw, sh = best
    x, y = max(rect[0], sx), max(rect[1], sy)
    w = min(rect[2], sx + sw - x)
    h = min(rect[3], sy + sh - y)
    return x, y, w, h
