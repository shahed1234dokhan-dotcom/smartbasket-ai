"""איורים מקוריים (SVG) לעיצוב האפליקציה. בלי קבצים חיצוניים ובלי זכויות של אחרים."""
from __future__ import annotations

import base64

NAVY, TEAL, DARK_TEAL, SUN, SOFT = "#1F3A5F", "#0D9488", "#0F766E", "#F59E0B", "#CCFBF1"


def _svg(w: int, h: int, body: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{body}</svg>'


def _awning(x: int, y: int, n: int, w: int = 24) -> str:
    return "".join(
        f'<path d="M{x + i * w} {y}h{w}v22a{w / 2} {w / 2} 0 0 1-{w} 0z" fill="{TEAL if i % 2 else "#fff"}"/>'
        for i in range(n)
    )


def _coin(x: int, y: int, r: int = 15) -> str:
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{SUN}"/><circle cx="{x}" cy="{y}" r="{r - 4}" fill="#FCD34D"/>'
            f'<text x="{x}" y="{y + 5}" font-size="{r}" font-weight="700" text-anchor="middle" fill="#92400E" '
            f'font-family="sans-serif">₪</text>')


def shop() -> str:
    """חנות משגשגת: חלון מלא, סל קניות וגרף עולה."""
    produce = "".join(
        f'<circle cx="{124 + i * 17}" cy="{143 - (i % 2) * 5}" r="9" fill="{c}"/>'
        for i, c in enumerate(["#EF4444", "#F59E0B", "#22C55E", "#EF4444", "#A3E635", "#F59E0B"])
    )
    return _svg(420, 220, (
        f'<circle cx="352" cy="50" r="28" fill="#FCD34D"/><rect y="196" width="420" height="24" rx="12" fill="{SOFT}"/>'
        f'<rect x="60" y="62" width="192" height="134" rx="8" fill="#F1F5F9"/>'
        f'<rect x="60" y="34" width="192" height="30" rx="8" fill="{SUN}"/>'
        f'<path d="M156 39l3 7 7 .6-5.400 4.600 1.700 7-6.300-3.800-6.300 3.800 1.700-7-5.400-4.600 7-.6z" fill="#fff"/>'
        f'{_awning(60, 64, 8)}'
        f'<rect x="112" y="104" width="104" height="50" rx="5" fill="#BAE6FD"/>{produce}'
        f'<rect x="108" y="152" width="112" height="12" rx="3" fill="#B45309"/>'
        f'<rect x="72" y="108" width="30" height="88" rx="4" fill="{DARK_TEAL}"/><circle cx="96" cy="154" r="3" fill="#FCD34D"/>'
        f'<g><rect x="280" y="158" width="22" height="38" rx="4" fill="#5EEAD4"/><rect x="310" y="136" width="22" height="60" rx="4" fill="#2DD4BF"/>'
        f'<rect x="340" y="110" width="22" height="86" rx="4" fill="{TEAL}"/>'
        f'<path d="M278 142l36-26 22-10 40-32" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M382 66l-3 21-15-17z" fill="#fff"/></g>{_coin(390, 178)}'
    ))


def truck() -> str:
    """משאית אספקה עם תוצרת טרייה."""
    return _svg(300, 170, (
        f'<rect y="142" width="300" height="20" rx="10" fill="{SOFT}"/>'
        f'<circle cx="62" cy="42" r="14" fill="#EF4444"/><circle cx="90" cy="38" r="15" fill="#F59E0B"/>'
        f'<circle cx="118" cy="42" r="14" fill="#22C55E"/><circle cx="146" cy="38" r="15" fill="#A3E635"/>'
        f'<rect x="38" y="48" width="138" height="82" rx="8" fill="{TEAL}"/>'
        f'<path d="M78 88l18 18 36-38" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M180 72h44l30 30v28h-74z" fill="{NAVY}"/><path d="M192 82h28l18 20h-46z" fill="#BAE6FD"/>'
        f'<circle cx="80" cy="134" r="16" fill="#334155"/><circle cx="80" cy="134" r="7" fill="#E2E8F0"/>'
        f'<circle cx="218" cy="134" r="16" fill="#334155"/><circle cx="218" cy="134" r="7" fill="#E2E8F0"/>'
    ))


def savings() -> str:
    """צמח שצומח ממטבעות ומסמך מאושר: תכנון מסודר."""
    return _svg(300, 170, (
        f'<rect y="142" width="300" height="20" rx="10" fill="{SOFT}"/>'
        f'<rect x="46" y="28" width="92" height="116" rx="8" fill="#fff" stroke="{NAVY}" stroke-width="4"/>'
        f'<path d="M62 54h60M62 72h60M62 90h36" stroke="#94A3B8" stroke-width="6" stroke-linecap="round"/>'
        f'<circle cx="122" cy="120" r="20" fill="{DARK_TEAL}"/><path d="M112 120l7 8 13-15" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M218 100V54" stroke="{DARK_TEAL}" stroke-width="6" stroke-linecap="round"/>'
        f'<path d="M218 66c-30 2-36-18-36-30 24 0 36 10 36 30z" fill="#22C55E"/><path d="M218 58c0-24 14-34 38-34 0 22-12 34-38 34z" fill="#4ADE80"/>'
        f'{_coin(196, 128)}{_coin(240, 128)}{_coin(218, 112)}'
    ))


def img(svg: str, alt: str, css_class: str = "sb-art") -> str:
    """תג תמונה עם תיאור לקורא מסך."""
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{css_class}" alt="{alt}" src="data:image/svg+xml;base64,{data}">'
