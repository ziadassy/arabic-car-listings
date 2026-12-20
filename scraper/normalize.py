"""Normalise messy Arabic car-listing text into structured, queryable fields."""
from __future__ import annotations

import re
from typing import Optional

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_TATWEEL = "\u0640"

_SCALES = {
    "الف": 1_000,
    "ألف": 1_000,
    "آلاف": 1_000,
    "مليون": 1_000_000,
    "مليونين": 2_000_000,
}

_AUTOMATIC = ["اتوماتيك", "أوتوماتيك", "اوتوماتيك", "اتوماتك", "automatic"]
_MANUAL = ["مانيوال", "مانوال", "مانيول", "manual", "فتيس عادي", "فتيس عادى", "عادي", "عادى"]

_FACTORY_PAINT = ["فابريكا", "فابريكه", "فابريكة", "factory paint"]
_REPAINTED = ["رشة", "رشه", "مرشوش", "مرشوشه", "دهان جديد", "معاد دهان", "رش"]

_KEYWORDS = {
    "is_metallic": ["ميتالك", "ميتاليك", "metallic"],
    "is_first_owner": ["اول مالك", "أول مالك", "اول يد", "first owner"],
    "is_imported": ["استيراد", "وارد الخارج", "imported"],
    "is_full_option": ["فول اوبشن", "فل اوبشن", "فول أوبشن", "كامله الكماليات", "كاملة الكماليات"],
    "has_sunroof": ["فتحة سقف", "فتحه سقف", "سن روف", "sunroof"],
    "has_ac": ["تكييف", "مكيف", "تكيف", "air condition"],
    "has_power_windows": ["زجاج كهرباء", "زجاج كهربا", "زجاج كهربائي"],
    "has_power_steering": ["باور ستيرنج", "باور", "power steering"],
    "has_abs": ["abs", "ايه بي اس"],
    "has_airbags": ["ايرباج", "إيرباج", "airbag"],
    "has_leather_seats": ["كراسي جلد", "فرش جلد", "leather"],
}


def clean(text: Optional[str]) -> str:
    """Arabic-Indic digits to ASCII, tatweel removed, whitespace collapsed."""
    if not text:
        return ""
    out = str(text).translate(_ARABIC_DIGITS).replace(_TATWEEL, "")
    return re.sub(r"\s+", " ", out).strip()


def parse_amount(text: Optional[str]) -> Optional[int]:
    """'120,000' -> 120000, '120 الف' -> 120000, '1.5 مليون' -> 1500000."""
    t = clean(text).replace(",", "").replace("\u066c", "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*(الف|ألف|آلاف|مليونين|مليون)?", t)
    if not m:
        return None
    value = float(m.group(1))
    unit = m.group(2)
    if unit:
        value *= _SCALES[unit]
    return int(round(value))


def parse_year(text: Optional[str]) -> Optional[int]:
    t = clean(text)
    m = re.search(r"\b(19[89]\d|20[0-2]\d)\b", t)
    return int(m.group(1)) if m else None


def parse_mileage(text: Optional[str]) -> Optional[int]:
    """Mileage in km: '120 الف كم', '120,000 كم', '60 الف كيلو'."""
    t = clean(text)
    m = re.search(r"(\d[\d,\.]*\s*(?:الف|ألف|آلاف|مليون)?)\s*(?:كم|كيلو|كيلومتر|km)", t)
    if m:
        return parse_amount(m.group(1))
    m = re.search(r"(?:كم|كيلو|كيلومتر|km)\s*(\d[\d,\.]*\s*(?:الف|ألف|آلاف)?)", t)
    return parse_amount(m.group(1)) if m else None


def parse_price(text: Optional[str]) -> Optional[int]:
    """'1,250,000 جنيه', '1.25 مليون جنيه', 'السعر 850 الف'."""
    t = clean(text)
    m = re.search(r"(\d[\d,\.]*\s*(?:الف|ألف|آلاف|مليونين|مليون)?)\s*(?:جنيه|ج\.م|جنية|EGP|egp)", t)
    if m:
        return parse_amount(m.group(1))
    m = re.search(r"(?:سعر|price)\s*[:\-]?\s*(\d[\d,\.]*\s*(?:الف|ألف|مليون)?)", t)
    return parse_amount(m.group(1)) if m else None


def _has_any(t: str, words) -> bool:
    return any(w in t for w in words)


def parse_specs(text: Optional[str]) -> dict:
    """Map spec prose to booleans. Unknown stays None, never a silent False."""
    t = clean(text).lower()
    out = {key: None for key in _KEYWORDS}
    out["is_automatic"] = None
    out["is_factory_paint"] = None

    if _has_any(t, _AUTOMATIC):
        out["is_automatic"] = True
    elif _has_any(t, _MANUAL):
        out["is_automatic"] = False

    if _has_any(t, _REPAINTED):
        out["is_factory_paint"] = False
    elif _has_any(t, _FACTORY_PAINT):
        out["is_factory_paint"] = True

    for key, words in _KEYWORDS.items():
        if _has_any(t, words):
            out[key] = True
    return out


def normalize_listing(text: str) -> dict:
    """One listing's text -> numbers + spec flags."""
    specs = parse_specs(text)
    return {
        "year": parse_year(text),
        "mileage_km": parse_mileage(text),
        "price_egp": parse_price(text),
        **specs,
    }
