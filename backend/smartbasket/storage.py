"""שמירת תרחישי סל במסד הנתונים Neon (Postgres).

החיבור (DATABASE_URL) נלקח מ-.streamlit/secrets.toml, שלא עולה ל-Git, ולא מופיע בקוד.
השמירה נעשית דרך ה-HTTP SQL של Neon (פורט 443) עם ספריית התקן של פייתון, כי פורט 5432 חסום במחשב הזה.
המודול לא מחשב כלום: הוא שומר ומחזיר את שורות הסל כפי שהן. החישובים נשארים במנוע.
"""
import json
import math
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

MAX_BASKET_NAME = 80
TIMEOUT_SECONDS = 10

SCHEMA = """
CREATE TABLE IF NOT EXISTS saved_baskets (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    fixed_fee NUMERIC NOT NULL,
    variable_rate NUMERIC NOT NULL,
    basket_rows JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


class StorageError(Exception):
    """שגיאה בשמירה או בטעינה. ההודעה בעברית ומוצגת למשתמש."""


def clean_rows(rows: list[dict]) -> list[dict]:
    """מחליף NaN ב-None, כי JSON לא מכיר NaN."""
    return [
        {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in row.items()}
        for row in rows
    ]


def _check_name(name: str | None) -> str:
    name = (name or "").strip()
    if not name:
        raise ValueError("יש להזין שם לתרחיש לפני השמירה.")
    if len(name) > MAX_BASKET_NAME:
        raise ValueError(f"שם התרחיש ארוך מדי (עד {MAX_BASKET_NAME} תווים).")
    return name


def _run(url: str | None, sql: str, params: list | None = None) -> list[dict]:
    """שולח שאילתה אחת ל-Neon ומחזיר את השורות."""
    if not url:
        raise StorageError("אין חיבור למסד הנתונים (DATABASE_URL חסר).")
    host = urllib.parse.urlsplit(url).hostname
    if not host:
        raise StorageError("כתובת מסד הנתונים לא תקינה.")
    body = json.dumps({"query": sql, "params": params or []}).encode("utf-8")
    req = urllib.request.Request(
        f"https://{host}/sql",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "Neon-Connection-String": url},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise StorageError(f"מסד הנתונים דחה את הבקשה (קוד {e.code}).") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise StorageError("אין תקשורת עם מסד הנתונים כרגע.") from None
    return data.get("rows", [])


def ensure_schema(url: str | None) -> None:
    """יוצר את הטבלה אם היא לא קיימת."""
    _run(url, SCHEMA)


def save_basket(
    url: str | None,
    name: str | None,
    payment_method: str,
    fixed_fee: float,
    variable_rate: float,
    rows: list[dict],
) -> int:
    """שומר תרחיש סל ומחזיר את מספר הזיהוי שלו."""
    name = _check_name(name)
    ensure_schema(url)
    out = _run(
        url,
        "INSERT INTO saved_baskets (name, payment_method, fixed_fee, variable_rate, basket_rows) "
        "VALUES ($1, $2, $3::numeric, $4::numeric, $5::jsonb) RETURNING id",
        [
            name,
            payment_method,
            float(fixed_fee),
            float(variable_rate),
            json.dumps(clean_rows(rows), ensure_ascii=False),
        ],
    )
    return int(out[0]["id"])


def list_baskets(url: str | None, limit: int = 50) -> list[tuple[int, str, datetime | str]]:
    """מחזיר (מספר, שם, תאריך יצירה) מהחדש לישן."""
    ensure_schema(url)
    out = _run(
        url,
        "SELECT id, name, created_at FROM saved_baskets ORDER BY created_at DESC LIMIT $1",
        [int(limit)],
    )
    result = []
    for r in out:
        raw = r["created_at"]
        try:
            created = datetime.fromisoformat(raw)
        except (TypeError, ValueError):
            created = raw
        result.append((int(r["id"]), r["name"], created))
    return result


def load_basket(url: str | None, basket_id: int) -> dict:
    """טוען תרחיש שמור: שם, אמצעי תשלום, עמלות ושורות הסל."""
    ensure_schema(url)
    out = _run(
        url,
        "SELECT name, payment_method, fixed_fee, variable_rate, basket_rows "
        "FROM saved_baskets WHERE id = $1",
        [int(basket_id)],
    )
    if not out:
        raise StorageError("התרחיש לא נמצא.")
    r = out[0]
    return {
        "name": r["name"],
        "payment_method": r["payment_method"],
        "fixed_fee": float(r["fixed_fee"]),
        "variable_rate": float(r["variable_rate"]),
        "rows": r["basket_rows"],
    }


def delete_basket(url: str | None, basket_id: int) -> None:
    """מוחק תרחיש שמור. משמש לניקוי בדיקות בלבד."""
    _run(url, "DELETE FROM saved_baskets WHERE id = $1", [int(basket_id)])
