"""גרף מפל (Plotly): רווח נאיבי, פחת, עמלת אשראי ורווח תרומתי.

הגרף בא יחד עם טבלה בטקסט באותם מספרים (דרישת נגישות 1 ב-CLAUDE.md).
"""
from __future__ import annotations

import plotly.graph_objects as go

from .engine import BasketResult

WATERFALL_LABELS = ["רווח נאיבי", "פחת", "עמלת אשראי", "רווח תרומתי"]


def waterfall_steps(result: BasketResult) -> list[tuple[str, float]]:
    """השלבים של המפל כפי שמוצגים, עם הסכומים בפועל (ללא סימן כפול)."""
    return [
        (WATERFALL_LABELS[0], result.naive_profit),
        (WATERFALL_LABELS[1], -result.spoilage_loss),
        (WATERFALL_LABELS[2], -result.card_fee),
        (WATERFALL_LABELS[3], result.contribution),
    ]


def waterfall_figure(result: BasketResult) -> go.Figure:
    steps = waterfall_steps(result)
    values = [v for _, v in steps]
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["absolute", "relative", "relative", "total"],
            x=[label for label, _ in steps],
            y=values,
            text=[("−" if v < 0 else "") + f"₪{abs(v):.2f}" for v in values],
            textposition="outside",
            connector={"line": {"color": "#94A3B8"}},
            increasing={"marker": {"color": "#0F766E"}},
            decreasing={"marker": {"color": "#B45309"}},
            totals={"marker": {"color": "#1F3A5F"}},
        )
    )
    # כיוון קריאה מימין לשמאל: הצעד הראשון (רווח נאיבי) מימין, ציר הערכים מימין
    fig.update_layout(
        xaxis={"autorange": "reversed"},
        yaxis={"title": "₪", "side": "right"},
        showlegend=False,
        margin={"t": 30, "b": 30},
        font={"size": 16},
    )
    return fig
