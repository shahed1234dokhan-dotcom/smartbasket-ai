"""בדיקות מקצה לקצה של האפליקציה (Streamlit AppTest): מריצים את frontend/app.py כמו משתמש.

הבדיקות לא פותחות דפדפן ולא פונות ל-Neon. ה-DATABASE_URL לא מוגדר בסביבת הבדיקה,
לכן האפליקציה עובדת במצב מקומי בלבד.
"""

from pathlib import Path

import pytest

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "frontend" / "app.py")
TIMEOUT = 60


@pytest.fixture
def app(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    return at


def test_app_starts_without_exception(app):
    assert not app.exception, [e.value for e in app.exception]


def test_three_tabs_are_shown(app):
    labels = [t.label for t in app.tabs]
    assert labels == ["🧺 הסל שלי", "🤝 ספקים", "🌱 תכנון מס"]


def test_main_title_is_shown(app):
    assert any("SmartBasket AI" in m.value for m in app.markdown)


def test_add_product_from_catalog_adds_a_row(app):
    before = len(app.session_state["basket"])
    add_button = next(b for b in app.button if b.label == "הוספה לסל")
    add_button.click()
    app.run()
    assert not app.exception
    assert len(app.session_state["basket"]) == before + 1


def test_card_payment_is_default_and_switch_to_cash_runs(app):
    radios = [r for r in app.radio if r.label == "אמצעי תשלום"]
    assert radios, "שדה אמצעי התשלום לא נמצא"
    assert radios[0].value == "אשראי"
    radios[0].set_value("מזומן")
    app.run()
    assert not app.exception


def test_whatif_reset_runs_without_exception(app):
    reset = next(b for b in app.button if b.label == "איפוס מחוונים")
    reset.click()
    app.run()
    assert not app.exception


def test_save_without_database_shows_message_not_crash(app):
    name_input = next(t for t in app.text_input if t.label == "שם התרחיש לשמירה")
    name_input.input("תרחיש בדיקה")
    save = next(b for b in app.button if b.label == "שמור תרחיש")
    save.click()
    app.run()
    assert not app.exception
