"""SmartBasket AI: מסך אחד בעברית (מימין לשמאל).

הרצה (מתיקיית הפרויקט):  streamlit run frontend/app.py
כל הנתונים מדומים. החישובים נעשים במנוע (backend/smartbasket/engine.py), לא כאן.
שמירת תרחישים נעשית ב-Neon (backend/smartbasket/storage.py), והחיבור נלקח מ-.streamlit/secrets.toml.
"""
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

# הלוגיקה נמצאת ב-backend/. מוסיפים אותה לנתיב החיפוש של פייתון לפני הייבוא.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from smartbasket import PaymentSettings, art, defaults, money, storage
from smartbasket.catalog import load_products
from smartbasket.charts import waterfall_figure
from smartbasket.engine import Item, calculate_basket, compare_scenarios, validate_item
from smartbasket.insights import rule_insights
from smartbasket.presets import card_plan_change, dairy_increase, supplier_increase
from smartbasket.whatif import apply_whatif
from ui_advice import CSS, hero, render_suppliers, render_tax

CATALOG = load_products()
CATALOG_BY_NAME = {p.name: p for p in CATALOG}
CONTRIBUTION_LABEL = "רווח תרומתי לסל — לא כולל שכירות, שכר והוצאות קבועות"

# סל הדוגמה מה-PRD (§6): לחם ×1, חלב ×2, עגבניות ×1
DEMO_BASKET = [("לחם אחיד כהה", 1), ("חלב 3% קרטון", 2), ('עגבניות חממה 1 ק"ג', 1)]

BASKET_COLUMNS = ["מוצר", "קטגוריה", "כמות", "מחיר מכירה", "מחיר קנייה", "פחת %"]

SCENARIOS = ["ללא", "התייקרות ספקים 5%", "התייקרות מוצרי חלב", "מסלול אשראי אחר (דוגמה)"]

# מחווני "מה-אם": מפתח -> (תווית, מינימום, מקסימום)
SLIDERS = {
    "sell": ("שינוי במחיר המכירה (%)", -20, 30),
    "spoil": ("שינוי בפחת (נקודות אחוז)", -10, 10),
    "supplier": ("שינוי במחיר הקנייה מהספק (%)", -10, 20),
}

st.set_page_config(page_title="SmartBasket AI", page_icon="🧺", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;600;700&display=swap');
    html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {
        font-family: 'Rubik', sans-serif;
    }
    [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {direction: rtl; text-align: right;}
    [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {direction: rtl; text-align: right;}
    /* פס הגלילה של העמוד בצד ימין (התוכן עצמו נשאר מימין לשמאל) */
    [data-testid="stMain"] {direction: ltr;}
    [data-testid="stMain"] > div:first-child {direction: rtl;}
    html, body, [data-testid="stAppViewContainer"] {font-size: 16px;}
    h1, h2, h3 {color: #1F3A5F;}
    .sb-badge {
        display: inline-block; padding: 0.15rem 0.7rem; border-radius: 999px;
        background: #E5EEFF; color: #1F3A5F; font-weight: 600; font-size: 1rem;
    }
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
        font-size: 1rem; color: #475569 !important;
    }
    [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
    [data-testid="stMetricLabel"] p, [data-testid="stRadio"] label p,
    [data-testid="stTable"] td, [data-testid="stTable"] th, button p {
        font-size: 1rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def ils(x: float) -> str:
    v = money(x)
    sign = "-" if v < 0 else ""
    return f"{sign}₪{abs(v):,.2f}"


def _is_missing(v) -> bool:
    return v is None or bool(pd.isna(v))


def _product_row(p, qty: float) -> dict:
    return {
        "מוצר": p.name,
        "קטגוריה": p.category,
        "כמות": float(qty),
        "מחיר מכירה": p.sell_price,
        "מחיר קנייה": p.buy_price,  # None = אומדן 75% ממחיר המכירה
        "פחת %": defaults.CATEGORY_SPOILAGE[p.category] * 100,
    }


def _initial_basket() -> pd.DataFrame:
    rows = [_product_row(CATALOG_BY_NAME[name], qty) for name, qty in DEMO_BASKET]
    return pd.DataFrame(rows, columns=BASKET_COLUMNS)


def _add_from_catalog():
    p = CATALOG_BY_NAME[st.session_state["add_name"]]
    new = pd.DataFrame([_product_row(p, 1)], columns=BASKET_COLUMNS)
    st.session_state["basket"] = pd.concat([st.session_state["basket"], new], ignore_index=True)


def table_to_items(df: pd.DataFrame) -> list[Item]:
    """ממירה את טבלת הסל לפריטים של המנוע.

    שורה ריקה או בכמות 0 מדולגת. שגיאה מציינת את מספר השורה בטבלה.
    """
    items = []
    for n, (_, r) in enumerate(df.iterrows(), start=1):
        name = "" if _is_missing(r["מוצר"]) else str(r["מוצר"]).strip()
        qty_missing = _is_missing(r["כמות"])
        qty = float("nan") if qty_missing else float(r["כמות"])
        if qty == 0 or (not name and qty_missing):
            continue
        try:
            item = Item(
                name=name,
                category=None if _is_missing(r["קטגוריה"]) else r["קטגוריה"],
                quantity=qty,
                sell_price=float("nan") if _is_missing(r["מחיר מכירה"]) else float(r["מחיר מכירה"]),
                buy_price=None if _is_missing(r["מחיר קנייה"]) else float(r["מחיר קנייה"]),
                spoilage_rate=None if _is_missing(r["פחת %"]) else float(r["פחת %"]) / 100,
            )
            validate_item(item)
        except (ValueError, TypeError) as e:
            raise ValueError(f"שורה {n}: {e}") from None
        items.append(item)
    return items


# ---------- מחווני "מה-אם" עם שדה הקלדה ----------
def _sync_from_slider(key: str):
    st.session_state[key + "_num"] = st.session_state[key + "_sl"]


def _sync_from_number(key: str):
    st.session_state[key + "_sl"] = st.session_state[key + "_num"]


def _reset_sliders():
    for key in SLIDERS:
        st.session_state[key + "_sl"] = 0
        st.session_state[key + "_num"] = 0


def slider_with_box(key: str):
    label, lo, hi = SLIDERS[key]
    st.slider(label, lo, hi, key=key + "_sl", on_change=_sync_from_slider, args=(key,))
    st.number_input(
        f"{label}: הקלדת מספר", min_value=lo, max_value=hi, step=1,
        key=key + "_num", on_change=_sync_from_number, args=(key,),
    )
    return st.session_state[key + "_sl"]


def _direction(change: float) -> str:
    c = money(change)
    if c == 0:
        return "ללא שינוי"
    return "עלייה" if c > 0 else "ירידה"


def _signed(change: float) -> str:
    c = money(change)
    if c == 0:
        return ils(0)
    return ("+" if c > 0 else "−") + ils(abs(c))


# ---------- שמירה וטעינה (Neon) ----------
def _database_url() -> str | None:
    """מחזיר את כתובת החיבור מ-secrets, או None אם לא הוגדרה."""
    try:
        return st.secrets.get("DATABASE_URL") or None
    except Exception:
        return None


DB_URL = _database_url()


def _plain(v):
    """ממיר ערך של פנדס/נאמפיי לערך פשוט שאפשר לשמור כ-JSON."""
    if _is_missing(v):
        return None
    return v.item() if hasattr(v, "item") else v


@st.cache_data(ttl=30, show_spinner=False)
def _saved_baskets(url: str):
    return storage.list_baskets(url)


def _save_scenario(method: str, variable_rate: float, fixed_fee: float):
    try:
        rows = [
            {k: _plain(v) for k, v in r.items()}
            for r in st.session_state["basket"].to_dict("records")
        ]
        new_id = storage.save_basket(
            DB_URL, st.session_state.get("save_name", ""), method, fixed_fee, variable_rate, rows
        )
        st.session_state["flash"] = ("success", f"התרחיש נשמר במסד הנתונים (מספר {new_id}).")
        _saved_baskets.clear()
    except (ValueError, storage.StorageError) as e:
        st.session_state["flash"] = ("error", f"השמירה לא הצליחה: {e}")


def _load_scenario():
    try:
        basket_id = st.session_state["saved_ids"][st.session_state["load_choice"]]
        data = storage.load_basket(DB_URL, basket_id)
        st.session_state["basket"] = pd.DataFrame(data["rows"], columns=BASKET_COLUMNS)
        st.session_state["editor_version"] = st.session_state.get("editor_version", 0) + 1
        st.session_state["method"] = "מזומן" if data["payment_method"] == "cash" else "אשראי"
        st.session_state["rate_pct"] = round(data["variable_rate"] * 100, 2)
        st.session_state["fixed_fee"] = data["fixed_fee"]
        st.session_state["flash"] = ("success", f"נטען התרחיש: {data['name']}")
    except (ValueError, KeyError, storage.StorageError) as e:
        st.session_state["flash"] = ("error", f"הטעינה לא הצליחה: {e}")


# ---------- סרגל צד: הגדרות אשראי ותרחיש ----------
st.session_state.setdefault("method", "אשראי")
st.session_state.setdefault("rate_pct", 1.5)
st.session_state.setdefault("fixed_fee", 0.50)

with st.sidebar:
    st.header("💳 הגדרות תשלום")
    method = st.radio("אמצעי תשלום", ["אשראי", "מזומן"], horizontal=True, key="method")
    rate_pct = st.number_input("עמלה משתנה (%)", min_value=0.0, max_value=9.99, step=0.1, key="rate_pct")
    fixed_fee = st.number_input("עמלה קבועה לעסקה (₪)", min_value=0.0, max_value=10.0, step=0.05, key="fixed_fee")
    payment = PaymentSettings(
        "card" if method == "אשראי" else "cash", rate_pct / 100, fixed_fee
    )

    st.header("⚡ תרחיש מוכן")
    scenario = st.radio("בחירת תרחיש", SCENARIOS)
    dairy_pct = 10
    if scenario == "התייקרות מוצרי חלב":
        dairy_pct = st.slider("התייקרות מוצרי חלב (%)", 0, 30, 10, help="הצעה בלבד: ה-PRD לא קובע אחוז.")

    st.header("🥬 ברירות מחדל לפחת")
    st.caption("אחוז הפחת לכל קטגוריה. אפשר לשנות אותו לכל שורה בטבלת הסל.")
    st.table(
        pd.DataFrame(
            {"קטגוריה": list(defaults.CATEGORY_SPOILAGE), "פחת": [f"{v:.0%}" for v in defaults.CATEGORY_SPOILAGE.values()]}
        )
    )

# ---------- כותרת ----------
hero("🧺 SmartBasket AI", "רואים כמה באמת נשאר מכל סל, ומחליטים איך לצמוח.",
     art.shop(), "איור: חנות שכונתית מלאה בתוצרת, עם גרף עולה", heading="h1")
st.markdown('<span class="sb-badge">נתונים מדומים</span> סימולטור רווחיות לסל קנייה', unsafe_allow_html=True)
st.caption(f"{CONTRIBUTION_LABEL}.")

# ---------- סל ----------
def basket_tab():
    """הסל, מה-אם והתוצאות. מחזירה את פריטי הסל, או None אם הסל ריק או שגוי."""
    st.subheader("🛒 1. הסל")
    if "basket" not in st.session_state:
        st.session_state["basket"] = _initial_basket()
    st.session_state.setdefault("editor_version", 0)

    c_add1, c_add2 = st.columns([3, 1])
    c_add1.selectbox("הוספה מהמאגר", list(CATALOG_BY_NAME), key="add_name", placeholder="בחרו מוצר מהמאגר")
    c_add2.button("הוספה לסל", on_click=_add_from_catalog)

    edited = st.data_editor(
        st.session_state["basket"],
        num_rows="dynamic",
        hide_index=True,
        # העמודות מוצגות מימין לשמאל: "מוצר" בצד ימין
        column_order=BASKET_COLUMNS[::-1],
        key=f"basket_editor_{st.session_state['editor_version']}",
        column_config={
            "מוצר": st.column_config.TextColumn("מוצר", required=True, max_chars=defaults.MAX_NAME_LENGTH),
            "קטגוריה": st.column_config.SelectboxColumn(
                "קטגוריה", options=list(defaults.CATEGORY_SPOILAGE), required=True
            ),
            "כמות": st.column_config.NumberColumn("כמות (אריזות)", min_value=0.0, step=1.0, format="%.0f"),
            "מחיר מכירה": st.column_config.NumberColumn("מחיר מכירה (₪)", min_value=0.0, format="%.2f"),
            "מחיר קנייה": st.column_config.NumberColumn(
                "מחיר קנייה (₪)", min_value=0.0, format="%.2f",
                help="ריק = אומדן: 75% ממחיר המכירה",
            ),
            "פחת %": st.column_config.NumberColumn("פחת %", min_value=0.0, max_value=99.0, format="%.0f"),
        },
    )
    st.session_state["basket"] = edited
    st.caption("מחיר קנייה ריק = אומדן (75% ממחיר המכירה). מוצר שאין לו מחיר קנייה מסומן באומדן בתוצאות.")

    # ---------- שמירת תרחיש וטעינה ----------
    st.markdown("**💾 שמירת תרחיש וטעינה**")
    flash = st.session_state.pop("flash", None)
    if flash:
        getattr(st, flash[0])(flash[1])

    if DB_URL is None:
        st.caption(
            "לא מחובר למסד הנתונים. הסל נשמר רק בזמן הסשן הנוכחי. "
            "לחיבור Neon יש להוסיף DATABASE_URL לקובץ .streamlit/secrets.toml."
        )
    else:
        try:
            saved = _saved_baskets(DB_URL)
        except storage.StorageError as e:
            saved = []
            st.warning(f"לא ניתן לקרוא את התרחישים השמורים: {e}")

        s1, s2 = st.columns([3, 1])
        s1.text_input("שם התרחיש לשמירה", key="save_name", max_chars=storage.MAX_BASKET_NAME)
        s2.button(
            "שמור תרחיש",
            on_click=_save_scenario,
            args=(payment.method, payment.variable_rate, payment.fixed_fee),
        )
        if saved:
            saved_ids = {
                (f"{name} ({created:%d.%m.%Y %H:%M}, מס' {sid})" if isinstance(created, datetime) else f"{name} (מס' {sid})"): sid
                for sid, name, created in saved
            }
            st.session_state["saved_ids"] = saved_ids
            l1, l2 = st.columns([3, 1])
            l1.selectbox("טעינת תרחיש שמור", list(saved_ids), key="load_choice")
            l2.button("טען תרחיש", on_click=_load_scenario)
        else:
            st.caption("עדיין אין תרחישים שמורים.")

    # ---------- מה-אם ----------
    st.subheader("🎯 2. מה-אם")
    for key in SLIDERS:
        st.session_state.setdefault(key + "_sl", 0)
        st.session_state.setdefault(key + "_num", 0)
    st.button("איפוס מחוונים", on_click=_reset_sliders)
    w1, w2, w3 = st.columns(3)
    with w1:
        sell_pct = slider_with_box("sell")
    with w2:
        spoil_pp = slider_with_box("spoil")
    with w3:
        supplier_pct = slider_with_box("supplier")

    # ---------- חישוב ----------
    st.subheader("📈 3. תוצאות")
    try:
        base_items = table_to_items(edited)
        if not base_items:
            st.info("הסל ריק. הוסיפו מוצר מהמאגר כדי לראות תוצאות.")
            return None
        base = calculate_basket(base_items, payment)

        alt_items = base_items
        alt_payment = payment
        if scenario == "התייקרות ספקים 5%":
            alt_items = supplier_increase(alt_items)
        elif scenario == "התייקרות מוצרי חלב":
            alt_items = dairy_increase(alt_items, dairy_pct / 100)
        elif scenario == "מסלול אשראי אחר (דוגמה)":
            alt_payment = card_plan_change(payment, variable_rate=0.01)
        alt_items = apply_whatif(alt_items, sell_pct=sell_pct, spoilage_pp=spoil_pp, supplier_pct=supplier_pct)
        alt = calculate_basket(alt_items, alt_payment)
    except ValueError as e:
        st.error(f"יש לתקן את הסל: {e}")
        return None

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("🛍️ הכנסות", ils(base.total_revenue))
    k2.metric("🏷️ רווח נאיבי (לפני פחת ועמלה)", ils(base.naive_profit))
    k3.metric("🧩 סך השחיקה (פחת + עמלה)", ils(base.spoilage_loss + base.card_fee))
    margin_txt = f"{base.margin_pct:.1f}%" if base.margin_pct is not None else "אין הכנסות"
    k4.metric("🏆 " + CONTRIBUTION_LABEL.split(" — ")[0], ils(base.contribution))
    st.caption(
        f"אחוז הרווח התרומתי: {margin_txt} מההכנסות. "
        f"נקודת איזון של הסל: {ils(base.breakeven_revenue)}. "
        f"{CONTRIBUTION_LABEL}."
    )
    for w in base.warnings:
        st.info("אומדן: " + w)

    left, right = st.columns([3, 2])
    with left:
        st.markdown("**מפל הרווח** (נאיבי ← פחת ← עמלה ← תרומתי)")
        st.plotly_chart(waterfall_figure(base))
        st.markdown(
            f"במילים: {ils(base.naive_profit)} − פחת {ils(base.spoilage_loss)} "
            f"− עמלה {ils(base.card_fee)} = רווח תרומתי {ils(base.contribution)}"
        )

    with right:
        st.markdown("**לפני ואחרי**")
        labels = {
            "total_revenue": "הכנסות",
            "adjusted_cost": "עלות מתואמת לפחת",
            "spoilage_loss": "הפסד על פחת",
            "card_fee": "עמלת אשראי",
            "contribution": "רווח תרומתי משוער",
            "breakeven_revenue": "נקודת איזון",
        }
        rows = [
            {
                "מדד": labels[key],
                "לפני": ils(v["before"]),
                "אחרי": ils(v["after"]),
                "שינוי": _signed(v["change"]),
                "כיוון": _direction(v["change"]),
            }
            for key, v in compare_scenarios(base, alt).items()
        ]
        st.table(pd.DataFrame(rows))
        st.caption("בהוצאות (פחת, עמלה, עלות מתואמת) ירידה היא לטובה העסק.")
        if scenario == "ללא" and (sell_pct, spoil_pp, supplier_pct) == (0, 0, 0):
            st.caption("בחרו תרחיש או הזיזו מחוון כדי לראות שינוי.")

    st.markdown("**💡 תובנות**")
    insights = rule_insights(base)
    if insights:
        for msg in insights:
            st.markdown(f"- {msg}")
    else:
        st.markdown("- אין הערות מיוחדות לסל הזה.")
    st.caption("התובנות נוצרות לפי כללים קבועים בלבד.")

    with st.expander("פירוט לפי מוצר (לפני)"):
        st.table(
            pd.DataFrame(
                [
                    {
                        "מוצר": r.name,
                        "כמות": r.quantity,
                        "מחיר קנייה": ils(r.buy_price),
                        "אומדן": "כן" if r.buy_price_estimated else "",
                        "פחת %": round(r.spoilage_rate * 100, 1),
                        "עלות מתואמת": ils(r.adjusted_cost),
                        "הכנסה": ils(r.revenue),
                        "רווח לפני עמלה": ils(r.margin_before_card),
                    }
                    for r in base.items
                ]
            )
        )
    return base_items


# ---------- לשוניות ----------
tab_basket, tab_suppliers, tab_tax = st.tabs(["🧺 הסל שלי", "🤝 ספקים", "🌱 תכנון מס"])
with tab_basket:
    current_items = basket_tab()
with tab_suppliers:
    render_suppliers(current_items, payment)
with tab_tax:
    render_tax()
