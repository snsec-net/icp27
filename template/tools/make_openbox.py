#!/usr/bin/env python3
"""띄어쓰기 표시 ␣ (U+2423) 한 글자만 든 글꼴을 만든다.

JetBrains Mono에는 ␣ 글리프가 없다. 폭과 굵기를 JetBrains Mono에 맞춘 글리프를 그려
styles/fonts/OpenBox-Medium.ttf, OpenBox-Bold.ttf로 저장하고, styles/index.css에서
unicode-range로 코드 글꼴과 본문 글꼴에 끼워 쓴다.

사용법: python3 tools/make_openbox.py   (fontTools 필요)
"""
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

OUT = Path(__file__).resolve().parent.parent / "styles" / "fonts"
ADVANCE = 600  # JetBrains Mono의 글자 폭 (1000 단위 기준)


def tray(stroke):
    """아래가 막히고 위가 열린 받침 모양. 바닥은 기준선보다 조금 아래에 둔다."""
    left, right, bottom, top = 70, ADVANCE - 70, -140, 110
    pen = TTGlyphPen(None)
    pen.moveTo((left, top))
    pen.lineTo((left + stroke, top))
    pen.lineTo((left + stroke, bottom + stroke))
    pen.lineTo((right - stroke, bottom + stroke))
    pen.lineTo((right - stroke, top))
    pen.lineTo((right, top))
    pen.lineTo((right, bottom))
    pen.lineTo((left, bottom))
    pen.closePath()
    return pen.glyph()


def build(style, weight, stroke):
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder([".notdef", "uni2423"])
    fb.setupCharacterMap({0x2423: "uni2423"})
    fb.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "uni2423": tray(stroke)})
    fb.setupHorizontalMetrics({".notdef": (ADVANCE, 0), "uni2423": (ADVANCE, 70)})
    fb.setupHorizontalHeader(ascent=1020, descent=-300)
    fb.setupNameTable({"familyName": "OpenBox", "styleName": style})
    fb.setupOS2(sTypoAscender=1020, sTypoDescender=-300, usWinAscent=1020, usWinDescent=300, usWeightClass=weight)
    fb.setupPost()
    path = OUT / f"OpenBox-{style}.ttf"
    fb.save(str(path))
    print(path.name, path.stat().st_size, "bytes")


build("Medium", 500, 78)
build("Bold", 700, 112)
