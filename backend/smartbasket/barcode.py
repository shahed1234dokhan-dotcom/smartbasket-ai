"""ברקוד EAN-13: ספרת ביקורת, בדיקת תקינות וציור כתמונת SVG.

הברקודים במאגר מדומים. הקידומת 20 שמורה לשימוש פנימי בחנות,
ולכן הם לא מתנגשים עם ברקוד של מוצר אמיתי.
"""
from __future__ import annotations

# כל ספרה מצוירת כ-7 פסים דקים: 1 = שחור, 0 = לבן
_L = ("0001101", "0011001", "0010011", "0111101", "0100011",
      "0110001", "0101111", "0111011", "0110111", "0001011")
_R = tuple("".join("1" if b == "0" else "0" for b in code) for code in _L)
_G = tuple(code[::-1] for code in _R)
# הספרה הראשונה לא מצוירת: היא קובעת את תבנית L/G של שש הספרות הבאות
_PARITY = ("LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG",
           "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL")


def check_digit(first12: str) -> int:
    """ספרת הביקורת: משקל 1 ו-3 לסירוגין, והשלמה לכפולה של 10."""
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return (10 - total % 10) % 10


def is_valid_ean13(code: str) -> bool:
    return (len(code) == 13 and code.isascii() and code.isdigit()
            and check_digit(code[:12]) == int(code[12]))


def ean13_modules(code: str) -> str:
    """95 הפסים של הברקוד כמחרוזת של 0 ו-1."""
    if not is_valid_ean13(code):
        raise ValueError(f"ברקוד לא תקין: '{code}'")
    left = "".join(
        (_L if parity == "L" else _G)[int(d)] for parity, d in zip(_PARITY[int(code[0])], code[1:7])
    )
    right = "".join(_R[int(d)] for d in code[7:])
    return "101" + left + "01010" + right + "101"


def ean13_svg(code: str) -> str:
    """תמונת הברקוד עם שוליים לבנים (נדרשים לסורק) והמספר מתחת."""
    bars = "".join(
        f'<rect x="{11 + i}" y="4" width="1" height="50"/>'
        for i, bit in enumerate(ean13_modules(code)) if bit == "1"
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="234" height="136" viewBox="0 0 117 68" '
        'shape-rendering="crispEdges">'
        f'<rect width="117" height="68" fill="#fff"/>{bars}'
        f'<text x="58.5" y="64" font-size="9" font-family="monospace" text-anchor="middle">{code}</text></svg>'
    )
