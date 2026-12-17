from legenda.winsize import initial_geometry, restore_geometry


def test_initial_geometry_small_screen():
    # 1366x768 at 125% -> about 1093x614 logical, minus a panel
    x, y, w, h = initial_geometry(460, 760, (0, 0, 1093, 614))
    assert h <= int(614 * 0.85) and w == 460
    assert 0 <= x and x + w <= 1093 and 0 <= y and y + h <= 614
    assert abs((x + w / 2) - 1093 / 2) <= 1 and abs((y + h / 2) - 614 / 2) <= 1


def test_initial_geometry_big_screen_uses_hint():
    assert initial_geometry(460, 600, (1920, 0, 1920, 1050)) == (1920 + 730, 225, 460, 600)


def test_initial_geometry_narrow_screen_clamps_width():
    x, y, w, h = initial_geometry(900, 500, (0, 0, 800, 600))
    assert w <= 800 and x >= 0


def test_restore_off_screen_recenters():
    assert restore_geometry([2100, 100, 460, 600], [(0, 0, 1920, 1050)]) is None


def test_restore_on_screen_keeps():
    screens = [(0, 0, 1920, 1050), (1920, 0, 1920, 1050)]
    assert restore_geometry([2100, 100, 460, 600], screens) == (2100, 100, 460, 600)


def test_restore_shrinks_to_fit_screen():
    # saved on a tall monitor, now a short one: keep position, cut the height
    assert restore_geometry([100, 50, 460, 1000], [(0, 0, 1366, 728)]) == (100, 50, 460, 678)


def test_restore_bad_value():
    assert restore_geometry([], [(0, 0, 1920, 1050)]) is None
