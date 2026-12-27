"""הצעות לספקים ולתכנון מס, מדורגות מהמתאימה ביותר לפחות.

ספקים: אין מחירים פומביים, ולכן הדירוג ההתחלתי הוא ציון התאמה לפי מה שפורסם (supplier_score).
כשבעל העסק מזין הנחה מהצעת מחיר אמיתית, הדירוג עובר לחיסכון בפועל בסל, והמנוע מחשב אותו.
מס: הציונים הם הערכה של הצוות (data/tax_tips.json), לא חישוב מס אישי.
"""
from __future__ import annotations

import json
from pathlib import Path

from .defaults import CATEGORY_SPOILAGE
from .engine import Item, PaymentSettings, calculate_basket
from .whatif import apply_whatif

DATA = Path(__file__).resolve().parent.parent / "data"

CATEGORY_POINTS = 15                                  # לכל קטגוריה שפורסמה (עד 45)
AUDIENCE_POINTS = {"groceries": 25, "business": 15}
AREA_POINTS = {"national": 15, "regional": 8, "unknown": 0}
ONLINE_POINTS = 10
NO_MINIMUM_POINTS = 5                                 # סך הכול עד 100


def load_suppliers() -> dict:
    return json.loads((DATA / "suppliers.json").read_text(encoding="utf-8"))


def load_tax_tips() -> dict:
    return json.loads((DATA / "tax_tips.json").read_text(encoding="utf-8"))


def supplier_score(s: dict) -> int:
    """ציון התאמה 0-100. מידע שלא פורסם לא מקבל נקודות."""
    return (
        CATEGORY_POINTS * (len(s["categories"]) or int(s["general"]))
        + AUDIENCE_POINTS[s["audience"]]
        + AREA_POINTS[s["area"]]
        + ONLINE_POINTS * s["online"]
        + NO_MINIMUM_POINTS * s["no_minimum"]
    )


def covered_categories(s: dict) -> list[str]:
    """הקטגוריות שההנחה חלה עליהן. מגוון כללי בלי פירוט: מניחים את כל הסל."""
    return s["categories"] or list(CATEGORY_SPOILAGE)


def quote_saving(items: list[Item], payment: PaymentSettings, supplier: dict, discount_pct: float) -> float:
    """כמה ₪ נוספים לרווח התרומתי של הסל אם הספק נותן הנחה כזו על מחיר הקנייה הנוכחי."""
    if not 0 <= discount_pct <= 100:
        raise ValueError("ההנחה חייבת להיות בין 0% ל-100%")
    if not items or discount_pct == 0:
        return 0.0
    covered = covered_categories(supplier)
    alt = [
        apply_whatif([it], supplier_pct=-discount_pct)[0] if it.category in covered else it
        for it in items
    ]
    return calculate_basket(alt, payment).contribution - calculate_basket(items, payment).contribution


def _ranked(rows: list[dict], key) -> list[dict]:
    """ממיינת מהגבוה לנמוך. ערכים שווים מקבלים מקום משותף."""
    rows = sorted(rows, key=key, reverse=True)
    for i, row in enumerate(rows):
        same = i > 0 and key(row) == key(rows[i - 1])
        row["rank"] = rows[i - 1]["rank"] if same else i + 1
    ranks = [r["rank"] for r in rows]
    for row in rows:
        row["shared"] = ranks.count(row["rank"]) > 1
    return rows


def rank_suppliers(
    items: list[Item], payment: PaymentSettings, discounts: dict[str, float] | None = None
) -> list[dict]:
    """לפי חיסכון בסל אם הוזנה הצעת מחיר, ואחר כך לפי ציון ההתאמה."""
    discounts = discounts or {}
    rows = [
        {**s, "score": supplier_score(s),
         "saving": round(quote_saving(items, payment, s, discounts.get(s["id"], 0)), 6)}
        for s in load_suppliers()["suppliers"]
    ]
    return _ranked(rows, lambda r: (r["saving"], r["score"]))


def rank_tax_tips() -> list[dict]:
    rows = [{**t, "score": t["fit"] + t["benefit"] + t["ease"]} for t in load_tax_tips()["tips"]]
    return _ranked(rows, lambda r: r["score"])
