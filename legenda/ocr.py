"""Read a burned-in subtitle from an image, with RapidOCR (PaddleOCR models, ONNX).

The models are downloaded by the "Modelos" window (models.OCR); RapidOCR's own
bundled/auto-downloaded models are never used.
"""
import unicodedata

import numpy as np

from . import langs, models

NO_SPACE = langs.NO_SPACES  # scripts written without spaces between words
ONE_CHAR_OK = {"ja", "zh", "ko", "th"}  # one character/syllable can be a whole line (嗯, 응)
RTL = {"ar", "fa"}  # written right to left

# rec model of each extra reader: (ocr_version, lang_type, model_type)
_REC = {
    "korean": ("PP-OCRv5", "korean", "mobile"),
    "cyrillic": ("PP-OCRv5", "eslav", "mobile"),
    "cyrillic-all": ("PP-OCRv5", "cyrillic", "mobile"),
    "arabic": ("PP-OCRv5", "arabic", "mobile"),
    "devanagari": ("PP-OCRv5", "devanagari", "mobile"),
    "greek": ("PP-OCRv5", "el", "mobile"),
    "thai": ("PP-OCRv5", "th", "mobile"),
}


def join_lines(boxes: list[tuple[float, str, float]], src: str, min_score: float = 0.5) -> str:
    """(y center, text, score) of each box -> one line of text, top to bottom."""
    kept = [(y, t.strip()) for y, t, s in boxes if s >= min_score and t.strip()]
    kept.sort(key=lambda b: b[0])
    text = ("" if src in NO_SPACE else " ").join(t for _, t in kept)
    # a lone letter is almost always the video behind the subtitle, not speech
    # marks (M) count too: Devanagari vowel signs are not isalnum(), and "जी" is a word
    if src not in ONE_CHAR_OK and sum(unicodedata.category(c)[0] in "LMN" for c in text) < 2:
        return ""
    return text


class SubtitleReader:
    def __init__(self, src: str):
        from rapidocr import RapidOCR

        self.src = src
        items = langs.ocr_items(src)
        main = models.require(items[0])
        rec_item = items[-1]
        params = {
            "Global.use_cls": False,
            "Global.log_level": "error",
            "Det.model_path": str(main / "det.onnx"),
            # the default scales the *short* side up to 736 px, which turns a
            # 1280x110 strip into ~8500x736 (~0.9 s); capping the long side
            # at 960 px reads the same text in ~0.1 s
            "Det.limit_type": "max",
            "Det.limit_side_len": 960,
            "Rec.model_path": str(models.require(rec_item) / "rec.onnx"),
        }
        if rec_item.key in _REC:
            from rapidocr import LangRec, ModelType, OCRVersion

            version, lang, size = _REC[rec_item.key]
            params.update({"Rec.ocr_version": OCRVersion(version),
                           "Rec.lang_type": LangRec(lang), "Rec.model_type": ModelType(size)})
        self.engine = RapidOCR(params=params)

    def read(self, img_bgra: np.ndarray) -> str:
        out = self.engine(np.ascontiguousarray(img_bgra[..., :3]), use_cls=False)
        if out.boxes is None or out.txts is None:
            return ""
        found = []
        for box, text, score in zip(out.boxes, out.txts, out.scores):
            ys, xs = box[:, 1], box[:, 0]
            found.append([float(ys.mean()), float(xs.min()), float(ys.max() - ys.min()), text,
                          float(score)])
        # boxes on the same line share the line's y, so the stable sort in
        # join_lines keeps them in reading order
        found.sort(key=lambda b: (b[0], b[1]))
        lines: list[list] = []
        for b in found:
            if lines and abs(b[0] - lines[-1][0][0]) < 0.5 * max(b[2], lines[-1][0][2]):
                lines[-1].append(b)
            else:
                lines.append([b])
        boxes = []
        for line in lines:
            for b in sorted(line, key=lambda b: b[1], reverse=self.src in RTL):
                boxes.append((line[0][0], b[3], b[4]))
        return join_lines(boxes, self.src)
