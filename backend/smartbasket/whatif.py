"""התאמות "מה-אם" לסל: שינוי מחיר מכירה, פחת ועלות ספק.

הפונקציה מחזירה רשימת פריטים חדשה ולא משנה את המקור.
אם מחיר הקנייה לא הוזן, ההתאמה נשענת על האומדן המקורי (75% ממחיר המכירה המקורי),
כדי שהעלאת מחיר המכירה לא תשנה בשקט את הנחת העלות.
"""
from __future__ import annotations

from dataclasses import replace

from . import defaults
from .engine import Item

MAX_SPOILAGE = 0.99  # כמו ב-engine: פחת חייב להיות קטן מ-100%


def apply_whatif(
    items: list[Item],
    sell_pct: float = 0.0,
    spoilage_pp: float = 0.0,
    supplier_pct: float = 0.0,
) -> list[Item]:
    """מחזירה סל חדש.

    sell_pct:     שינוי במחיר המכירה באחוזים (למשל 10 = +10%).
    spoilage_pp:  שינוי בפחת בנקודות אחוז (למשל -5 = פחת נמוך ב-5 נקודות).
    supplier_pct: שינוי במחיר הקנייה באחוזים (למשל 5 = ספק מעלה ב-5%).
    """
    if sell_pct <= -100:
        raise ValueError("שינוי מחיר המכירה חייב להיות גדול מ-100%-")
    out = []
    for it in items:
        # מחיר הקנייה המקורי (או האומדן שלו) נקבע לפני שינוי מחיר המכירה
        buy = it.buy_price if it.buy_price is not None else it.sell_price * defaults.ESTIMATED_BUY_PRICE_FACTOR
        buy = buy * (1 + supplier_pct / 100)

        base_d = it.spoilage_rate if it.spoilage_rate is not None else defaults.CATEGORY_SPOILAGE[it.category]
        d = min(max(base_d + spoilage_pp / 100, 0.0), MAX_SPOILAGE)

        out.append(
            replace(
                it,
                sell_price=it.sell_price * (1 + sell_pct / 100),
                buy_price=buy,
                spoilage_rate=d,
            )
        )
    return out
