"""מאגר המוצרים המדומים (data/products.json).

הפונקציה load_products() קוראת את הקובץ ומחזירה רשימת Product (סוג של Item) שהמנוע מקבל כמו שהיא.
שיעור הפחת לא נשמר במאגר: המנוע משלים אותו לפי הקטגוריה (defaults.CATEGORY_SPOILAGE).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .engine import Item

PRODUCTS_PATH = Path(__file__).resolve().parent.parent / "data" / "products.json"


@dataclass
class Product(Item):
    """פריט מהמאגר: כל מה שיש ב-Item, ובנוסף משקל וברקוד. המנוע לא משתמש בשדות האלה."""
    weight_kg: float = 1.0  # משקל האריזה
    barcode: str = ""       # EAN-13 מדומה

    @property
    def price_per_kg(self) -> float:
        return self.sell_price / self.weight_kg


def load_products(path: Path | str = PRODUCTS_PATH) -> list[Product]:
    """מחזירה את כל מוצרי המאגר, כל אחד בכמות 1."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [
        Product(
            name=p["name"],
            category=p["category"],
            quantity=1,
            sell_price=p["sell_price"],
            buy_price=p.get("buy_price"),
            weight_kg=p["weight_kg"],
            barcode=p["barcode"],
        )
        for p in data["products"]
    ]


def find_product(name: str, path: Path | str = PRODUCTS_PATH) -> Product:
    """מחזירה מוצר מהמאגר לפי שם מדויק. זורקת KeyError אם אינו קיים."""
    for item in load_products(path):
        if item.name == name:
            return item
    raise KeyError(f"המוצר '{name}' לא נמצא במאגר")
