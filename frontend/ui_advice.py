"""תצוגת הלשוניות "ספקים" ו"תכנון מס". החישובים והדירוג נמצאים ב-smartbasket/advice.py."""
from html import escape
from urllib.parse import quote

import streamlit as st

from smartbasket import art, money
from smartbasket.advice import covered_categories, load_suppliers, load_tax_tips, rank_suppliers, rank_tax_tips

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}

CSS = """
<style>
.sb-hero {display:flex; align-items:center; justify-content:space-between; gap:1.5rem; flex-wrap:wrap;
  background:linear-gradient(120deg,#1F3A5F,#0F766E); color:#fff; border-radius:20px; padding:1.4rem 1.8rem; margin-bottom:1rem;}
.sb-hero.light {background:#fff; color:#1E293B; border:1px solid #CBD5E1;}
.sb-hero > div {flex:1 1 260px;}
.sb-hero .sb-title {font-size:2rem; font-weight:700; line-height:1.25; margin:0 0 .4rem;}
.sb-hero.light .sb-title {font-size:1.5rem; color:#1F3A5F;}
.sb-hero p {font-size:1.05rem; margin:.2rem 0;}
.sb-hero img.sb-art {flex:0 0 auto; width:300px !important; max-width:100% !important; height:auto;}
.sb-hero.light img.sb-art {width:200px !important;}
.sb-pill {display:inline-block; border-radius:999px; padding:.15rem .75rem; margin:.15rem 0 .15rem .35rem;
  background:#E5EEFF; color:#1F3A5F; font-weight:500; font-size:1rem;}
.sb-pill.good {background:#CCFBF1; color:#115E59;}
.sb-card {background:#fff; border:1px solid #CBD5E1; border-inline-start:6px solid #0D9488; border-radius:16px; padding:1rem 1.2rem; margin-bottom:.4rem;}
.sb-card.first {background:#F0FDFA; border-color:#0D9488;}
.sb-card .sb-name {font-weight:700; color:#1F3A5F; font-size:1.2rem; margin:0; padding:0;}
.sb-card p {margin:.45rem 0; font-size:1rem;}
.sb-card a {color:#0F766E; text-decoration:underline;}
.sb-head {display:flex; justify-content:space-between; align-items:center; gap:.8rem; flex-wrap:wrap;}
[data-testid="stSidebar"][data-collapsed="true"], [data-testid="stSidebar"][data-collapsed="true"] * {visibility:hidden !important;}
[data-testid="stCaptionContainer"] {opacity:1 !important;}
[data-testid="stMetric"] {background:#fff; border:1px solid #CBD5E1; border-radius:16px; padding:.9rem 1.1rem;}
[data-testid="stTabs"] [role="tab"] p {font-size:1.1rem !important; font-weight:600;}
</style>
"""


def hero(title: str, text: str, picture: str, alt: str, light: bool = False, heading: str = "h2") -> None:
    st.markdown(
        f'<div class="sb-hero{" light" if light else ""}"><div><div class="sb-title" role="heading" '
        f'aria-level="{heading[1]}">{title}</div><p>{text}</p></div>{art.img(picture, alt)}</div>',
        unsafe_allow_html=True,
    )


def _rank_text(row: dict) -> str:
    return f'{MEDALS.get(row["rank"], "⭐")} מקום {row["rank"]}' + (" (משותף)" if row["shared"] else "")


def _sources(row: dict) -> str:
    links = " · ".join(
        f'<a href="{escape(quote(url, safe=":/?=&,.()_-%"))}" target="_blank" rel="noopener">{escape(name)}</a>'
        for name, url in row["sources"]
    )
    return f"<p>🔗 מקור: {links}</p>"


def _card(row: dict, title: str, pills: str, body: str) -> None:
    st.markdown(
        f'<div class="sb-card{" first" if row["rank"] == 1 else ""}"><div class="sb-head"><div class="sb-name" role="heading" aria-level="3">{row["icon"]} {escape(title)}</div>'
        f'<span class="sb-pill good">{_rank_text(row)}</span></div>{pills}{body}{_sources(row)}</div>',
        unsafe_allow_html=True,
    )


def render_suppliers(items, payment) -> None:
    hero("🤝 ספקים שכדאי לבקש מהם הצעת מחיר",
         "מדורגים מהמתאים ביותר לפחות. הזינו את ההנחה שקיבלתם, והדירוג יתעדכן לפי החיסכון בסל שלכם.",
         art.truck(), "איור: משאית אספקה עם פירות וירקות טריים", light=True)
    data = load_suppliers()
    st.info(
        f"המידע נאסף ממקורות פומביים ונבדק ב-{data['checked']}. הספקים לא מפרסמים מחירים, ולכן "
        "הציון מראה התאמה ולא מחיר זול. רק הצעת מחיר אמיתית תראה אם יש חיסכון."
    )
    discounts = {s["id"]: st.session_state.get("disc_" + s["id"], 0.0) for s in data["suppliers"]}
    rows = rank_suppliers(items or [], payment, discounts)
    if not items:
        st.warning("אין כרגע סל תקין, ולכן אי אפשר לחשב חיסכון. הדירוג הוא לפי התאמה בלבד.")
    st.markdown("**הדירוג עכשיו:** " + ("לפי החיסכון בסל, מההצעות שהזנתם." if any(r["saving"] for r in rows)
                                         else "לפי ציון ההתאמה. עוד לא הוזנו הצעות מחיר."))
    for r in rows:
        cats = "".join(f'<span class="sb-pill">{c}</span>' for c in r["categories"]) or '<span class="sb-pill">מזון כללי, בלי פירוט</span>'
        saving = f'<span class="sb-pill good">💰 חיסכון בסל: ₪{money(r["saving"]):.2f}</span>' if discounts[r["id"]] and items else ""
        _card(r, r["name"], f'<p><span class="sb-pill good">ציון התאמה {r["score"]}/100</span>{saving}{cats}</p>',
              f'<p>👍 {escape(r["why"])}</p><p>📍 {escape(r["area_text"])}</p><p>🔎 <b>לבדוק:</b> {escape(r["check"])}</p>')
        c1, _ = st.columns([2, 3])
        c1.number_input(
            f"הנחה שקיבלתי מ{r['name']} (%)", min_value=0.0, max_value=50.0, step=1.0, key="disc_" + r["id"],
            help="ביחס למחיר הקנייה שלכם היום. חל על: " + ", ".join(covered_categories(r)),
        )
    with st.expander("איך מחושב ציון ההתאמה?"):
        st.markdown(
            "- **קטגוריות:** 15 נקודות לכל קטגוריה שפורסמה (מזון כללי בלי פירוט: 15)\n"
            "- **קהל:** 25 אם פורסם שמוכרים למכולות, 15 אם לעסקים באופן כללי\n"
            "- **אזור:** 15 לכל הארץ, 8 לאזור אחד\n"
            "- **הזמנה באינטרנט:** 10. **בלי התניית כמות:** 5\n\n"
            "מידע שלא פורסם לא מקבל נקודות, ולכן ספק עם ציון נמוך יכול להיות טוב. "
            "כשהקטגוריות לא פורסמו, חישוב החיסכון מניח שההנחה חלה על כל הסל."
        )


def render_tax() -> None:
    data = load_tax_tips()
    hero("🌱 רעיונות לתכנון מס",
         f"מדורגים מהמתאים ביותר למכולת טיפוסית לפחות מתאים. נכון לשנת המס {data['tax_year']}.",
         art.savings(), "איור: צמח צומח ממטבעות ליד מסמך מאושר", light=True)
    st.warning("זה מידע כללי ולא ייעוץ מס. לפני כל החלטה כדאי להתייעץ עם רואה חשבון או יועץ מס.")
    for r in rank_tax_tips():
        _card(r, r["title"],
              f'<p><span class="sb-pill good">ציון {r["score"]}/100</span><span class="sb-pill">📅 {escape(r["deadline"])}</span></p>',
              f'<p>👍 {escape(r["what"])}</p><p>🔢 {escape(r["numbers"])}</p><p>🔎 <b>לבדוק:</b> {escape(r["check"])}</p>')
    with st.expander("איך נקבע הציון?"):
        st.markdown(
            "הציון הוא **הערכה של הצוות**, לא דירוג רשמי: התאמה למכולת (עד 40), גודל ההטבה (עד 30) וקלות הביצוע (עד 30). "
            "אפשר לשנות אותו בקובץ `data/tax_tips.json`."
        )
