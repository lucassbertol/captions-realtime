"""Confere, com rede, que cada modelo do catálogo ainda está no endereço certo.

Não roda por padrão. Para rodar:  LEGENDA_ONLINE=1 python -m pytest tests/test_urls_online.py -q
"""
import os

import pytest

from legenda import models

pytestmark = pytest.mark.skipif(not os.environ.get("LEGENDA_ONLINE"), reason="rede")

_TOLERANCE = 0.05
_TRANSLATORS = [(it.key, it.url, it.size_mb) for it in models.OPUS]
_TRANSLATORS.append((models.TRANSLATOR.key, models.OPUS_ZIP, models.TRANSLATOR.size_mb))
_READERS = [(f"{it.key}/{name}", url) for it in models.OCR for name, url, _sha in it.files]


def _head(url: str):
    with models._open(url, 30, method="HEAD") as r:
        return r.status, int(r.headers.get("Content-Length") or 0)


@pytest.mark.parametrize("key,url,size_mb", _TRANSLATORS, ids=[t[0] for t in _TRANSLATORS])
def test_translator_url_and_size(key, url, size_mb):
    status, length = _head(url)
    assert status == 200
    mb = length / 1_000_000
    assert abs(mb - size_mb) <= size_mb * _TOLERANCE, f"{key}: {mb:.0f} MB no servidor, {size_mb} no catálogo"


@pytest.mark.parametrize("name,url", _READERS, ids=[r[0] for r in _READERS])
def test_reader_url(name, url):
    status, _length = _head(url)
    assert status == 200
