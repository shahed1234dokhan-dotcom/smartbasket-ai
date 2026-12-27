"""תובנות לפי כללים קבועים (לא מודל שפה).

כל משפט נגזר ישירות מתוצאות המנוע. הסף של אחוז הרווח והסף של עמלת האשראי
הם הנחות עבודה בלבד, לא נתוני שוק.
"""
from __future__ import annotations

from .engine import BasketResult

MIN_MARGIN_PCT = 10.0     # הנחת עבודה: מתחת לזה הרווח התרומתי נחשב נמוך
CARD_FEE_SHARE = 0.02     # הנחת עבודה: עמלה שמעל 2% מההכנסות כדאי להזכיר
MAX_INSIGHTS = 3


def rule_insights(result: BasketResult) -> list[str]:
    """עד שלוש תובנות בעברית, לפי הכללים הבאים:
    1. הסל מפסיד.
    2. מוצר אחד אחראי לרוב הפחת.
    3. אחוז הרווח התרומתי נמוך.
    4. עמלת האשראי גבוהה ביחס להכנסות.
    """
    msgs: list[str] = []

    if result.contribution < 0:
        msgs.append(
            f"הסל מפסיד כרגע: הרווח התרומתי הוא ₪{result.contribution:.2f}. "
            f"נקודת האיזון היא ₪{result.breakeven_revenue:.2f}, ולכן כדאי להעלות מחירים או להקטין פחת."
        )

    if result.spoilage_loss > 0 and result.items:
        # הפחת של פריט = עלות מתואמת פחות עלות קנייה בפועל
        losses = [(r.name, r.adjusted_cost - r.buy_price * r.quantity) for r in result.items]
        name, loss = max(losses, key=lambda x: x[1])
        if loss > 0:
            msgs.append(
                f"{name} אחראי לרוב ההפסד על פחת: ₪{loss:.2f} מתוך ₪{result.spoilage_loss:.2f}."
            )

    if result.margin_pct is not None and result.margin_pct < MIN_MARGIN_PCT:
        msgs.append(
            f"אחוז הרווח התרומתי נמוך ({result.margin_pct:.1f}%). "
            "כדאי לבדוק אם אפשר להעלות את מחיר המכירה או להקטין את הפחת."
        )

    if result.total_revenue > 0 and result.card_fee / result.total_revenue >= CARD_FEE_SHARE:
        share = result.card_fee / result.total_revenue * 100
        msgs.append(f"עמלת האשראי לוקחת {share:.1f}% מההכנסות. שווה להשוות מסלולי סליקה.")

    return msgs[:MAX_INSIGHTS]
