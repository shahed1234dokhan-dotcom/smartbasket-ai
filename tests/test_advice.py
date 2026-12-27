"""בדיקות להצעות הספקים ולתכנון המס: דירוג, חיסכון ומסך."""
from pathlib import Path

import pytest

from smartbasket import Item, PaymentSettings, money
from smartbasket.advice import load_suppliers, quote_saving, rank_suppliers, rank_tax_tips, supplier_score
from smartbasket.defaults import CATEGORY_SPOILAGE

CARD = PaymentSettings("card", 0.015, 0.50)
BASKET = [
    Item("לחם אחיד", "יבש", 1, 7.00, 5.00, 0.01),
    Item("חלב 3%", "חלב-מקורר", 2, 7.20, 5.40, 0.10),
    Item("עגבניות", "ירקות-פירות", 1, 9.00, 6.40, 0.20),
]
SUPPLIERS = {s["id"]: s for s in load_suppliers()["suppliers"]}


def test_default_ranking_by_fit_score():
    rows = rank_suppliers(BASKET, CARD)
    assert [(r["id"], r["score"], r["rank"]) for r in rows[:2]] == [("shufersal", 80, 1), ("rami-levy", 63, 2)]
    scores = [r["score"] for r in rows]
    assert scores == sorted(scores, reverse=True) and all(0 <= x <= 100 for x in scores)
    shared = [r for r in rows if r["score"] == 45]
    assert len(shared) == 3 and {r["rank"] for r in shared} == {3} and all(r["shared"] for r in shared)


def test_quote_saving_only_on_covered_categories():
    # ירקות: עלות מתואמת 8.00, הנחה 10% = 0.80. כל הסל: 25.05 × 10% = 2.51
    assert money(quote_saving(BASKET, CARD, SUPPLIERS["bikurey-hasade"], 10)) == 0.80
    assert money(quote_saving(BASKET, CARD, SUPPLIERS["shufersal"], 10)) == 2.51
    assert quote_saving(BASKET, CARD, SUPPLIERS["shufersal"], 0) == 0
    assert BASKET[2].buy_price == 6.40
    with pytest.raises(ValueError):
        quote_saving(BASKET, CARD, SUPPLIERS["shufersal"], 101)


def test_real_quote_beats_fit_score():
    rows = rank_suppliers(BASKET, CARD, {"bikurey-hasade": 10, "shufersal": 1})
    assert [r["id"] for r in rows[:2]] == ["bikurey-hasade", "shufersal"]


def test_supplier_data_is_sourced():
    for s in SUPPLIERS.values():
        assert set(s["categories"]) <= set(CATEGORY_SPOILAGE)
        assert s["sources"] and all(u.startswith("https://") for _, u in s["sources"])
        assert s["check"] and supplier_score(s) > 0


def test_tax_ranking():
    rows = rank_tax_tips()
    assert [r["id"] for r in rows] == ["vat", "pension", "study-fund", "stock", "advances", "micro"]
    for r in rows:
        assert r["fit"] <= 40 and r["benefit"] <= 30 and r["ease"] <= 30 and r["sources"]


def _app(monkeypatch):
    """האפליקציה בלי חיבור למסד הנתונים, כדי שהבדיקה לא תיגש לרשת."""
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr("smartbasket.storage.list_baskets", lambda *a, **k: [])
    return AppTest.from_file(str(Path(__file__).parent.parent / "frontend" / "app.py"), default_timeout=30).run()


def test_app_updates_ranking_from_quote(monkeypatch):
    at = _app(monkeypatch)
    assert not at.exception and len(at.tabs) == 3
    at.number_input(key="disc_bikurey-hasade").set_value(10.0).run()
    assert not at.exception
    cards = [m.value for m in at.tabs[1].markdown if "sb-card" in m.value]
    assert "ביכורי השדה" in cards[0] and "₪0.80" in cards[0]


def test_advice_tabs_survive_empty_basket(monkeypatch):
    at = _app(monkeypatch)
    at.session_state["basket"] = at.session_state["basket"].iloc[0:0]
    at.session_state["editor_version"] = 99
    at.run()
    assert not at.exception
    assert sum("sb-card" in m.value for m in at.tabs[1].markdown) == 7
    assert sum("sb-card" in m.value for m in at.tabs[2].markdown) == 6
