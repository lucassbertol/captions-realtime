"""Interface symbols as SVG (no emojis or symbol characters in the UI).

Rendered with Qt's SVG image plugin, so no extra Python module is needed."""
from PyQt5.QtCore import QBuffer, QByteArray, QSize
from PyQt5.QtGui import QIcon, QImageReader, QPixmap

_STROKE = ('fill="none" stroke="currentColor" stroke-width="2" '
           'stroke-linecap="round" stroke-linejoin="round"')

_PATHS = {
    "play": '<path d="M7 4.5v15l12-7.5z" fill="currentColor" stroke="currentColor" '
            'stroke-width="1.5" stroke-linejoin="round"/>',
    "stop": '<rect x="5.5" y="5.5" width="13" height="13" rx="2.5" fill="currentColor"/>',
    "gear": f'<g {_STROKE}><circle cx="12" cy="12" r="3"/>'
            '<path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0'
            '-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0'
            '-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0'
            ' 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1'
            'a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5'
            ' 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7'
            ' 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></g>',
    "back": f'<path {_STROKE} d="M15 5l-7 7 7 7"/>',
    "refresh": f'<g {_STROKE}><path d="M20 11a8 8 0 0 0-14.7-4.3L4 8"/><path d="M4 3v5h5"/>'
               '<path d="M4 13a8 8 0 0 0 14.7 4.3L20 16"/><path d="M20 21v-5h-5"/></g>',
    "speaker": f'<g {_STROKE}><path d="M11 5L6 9H3v6h3l5 4z" fill="currentColor"/>'
               '<path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.5 5.5a9 9 0 0 1 0 13"/></g>',
    "screen": f'<g {_STROKE}><rect x="2.5" y="4" width="19" height="13" rx="2"/>'
              '<path d="M8 21h8M12 17v4"/><path d="M6.5 13.5h5M13.5 13.5h4"/></g>',
    "chevron-down": f'<path {_STROKE} d="M6 9l6 6 6-6"/>',
    "chevron-up": f'<path {_STROKE} d="M6 15l6-6 6 6"/>',
    "keyboard": f'<g {_STROKE}><rect x="2.5" y="6" width="19" height="12" rx="2"/>'
                '<path d="M6.5 10h.01M10 10h.01M14 10h.01M17.5 10h.01M7.5 14h9"/></g>',
    "check": '<path fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" '
             'stroke-linejoin="round" d="M5 12.5l4.5 4.5L19 7.5"/>',
    "area": f'<g {_STROKE}><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3'
            'M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/>'
            '<path d="M7.5 13.5h9"/></g>',
    "copy": f'<g {_STROKE}><rect x="9" y="9" width="11" height="11" rx="2"/>'
            '<path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/></g>',
    "trash": f'<g {_STROKE}><path d="M4 7h16M10 11v6M14 11v6"/>'
             '<path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/></g>',
    "models": f'<g {_STROKE}><path d="M12 3v12M7 10l5 5 5-5"/><path d="M4 17v2a2 2 0 0 0 2 2h12'
              'a2 2 0 0 0 2-2v-2"/></g>',
    "history": f'<g {_STROKE}><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>'
               '<path d="M12 7v5l3 2"/></g>',
}
NAMES = tuple(_PATHS)


def svg(name: str, color: str) -> bytes:
    body = _PATHS[name].replace("currentColor", color)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'
            ).encode()


def pixmap(name: str, color: str = "#e8e8ea", size: int = 20, dpr: float = 1.0) -> QPixmap:
    data = QByteArray(svg(name, color))
    buf = QBuffer(data)
    buf.open(QBuffer.ReadOnly)
    reader = QImageReader(buf, b"svg")
    px = max(1, round(size * dpr))
    reader.setScaledSize(QSize(px, px))
    pm = QPixmap.fromImage(reader.read())
    pm.setDevicePixelRatio(dpr)
    return pm


def icon(name: str, color: str = "#e8e8ea", size: int = 20) -> QIcon:
    """Sharp at 1x and 2x (HiDPI); grey version for disabled buttons."""
    ic = QIcon()
    for dpr in (1.0, 2.0):
        ic.addPixmap(pixmap(name, color, size, dpr), QIcon.Normal)
        ic.addPixmap(pixmap(name, "#6b6f78", size, dpr), QIcon.Disabled)
    return ic
