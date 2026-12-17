import base64
import io
from enum import IntEnum
from functools import cache
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT_FILE = Path(__file__).resolve().parent / "fonts" / "geist-latin.woff2"
FAMILY = "G"
DIGITS = "0123456789"


class Weight(IntEnum):
    REGULAR = 400
    MEDIUM = 500
    BOLD = 600


@cache
def font_at(weight: Weight) -> TTFont:
    return instancer.instantiateVariableFont(TTFont(FONT_FILE), {"wght": weight})


def text_width(text: str, size: float, weight: Weight = Weight.REGULAR) -> float:
    font = font_at(weight)
    cmap, advances, em = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
    total = 0
    for ch in text:
        glyph = cmap.get(ord("0") if ch.isdigit() else ord(ch))
        total += advances[glyph][0] if glyph else em / 2
    return total / em * size


def font_face(texts: list[str]) -> str:
    font = TTFont(FONT_FILE, recalcTimestamp=False)
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["tnum", "kern", "liga"]
    subsetter = subset.Subsetter(options)
    subsetter.populate(text="".join(sorted(set("".join(texts)) | set(DIGITS))))
    subsetter.subset(font)
    buffer = io.BytesIO()
    font.save(buffer)
    data = base64.b64encode(buffer.getvalue()).decode()
    return (f"@font-face{{font-family:{FAMILY};font-weight:100 900;"
            f'src:url(data:font/woff2;base64,{data}) format("woff2")}}')


def wrap(text: str, size: float, weight: Weight, width: float) -> list[str]:
    rows: list[str] = []
    for word in text.split():
        if rows and text_width(f"{rows[-1]} {word}", size, weight) <= width:
            rows[-1] += f" {word}"
        else:
            rows.append(word)
    return rows
