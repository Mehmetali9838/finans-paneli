"""Türkçe sayı, yüzde ve tarih biçimi."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from ..catalog import DOVIZ
from ..models import AR, ML_BASE, ML_TDA, NAIVE

DASH = "—"
MINUS = "−"


def missing(x) -> bool:
    return x is None or (isinstance(x, (float, np.floating)) and not np.isfinite(x))


def num(x, decimals: int = 2, signed: bool = False) -> str:
    """1234.5 → 1.234,50. Sıfıra yuvarlanan değer işaret almaz."""
    if missing(x):
        return DASH
    value = round(float(x), decimals)
    body = f"{abs(value):,.{decimals}f}".translate(str.maketrans(",.", ".,"))
    if value < 0:
        return MINUS + body
    return f"+{body}" if signed and value > 0 else body


def pct(x, decimals: int = 2, signed: bool = False) -> str:
    """0.69 → %0,69 (işaret yüzde işaretinin önünde)."""
    text = num(x, decimals, signed)
    if text == DASH:
        return text
    return f"{text[0]}%{text[1:]}" if text[0] in (MINUS, "+") else f"%{text}"


def day(x) -> str:
    return DASH if x is None or pd.isna(x) else pd.Timestamp(x).strftime("%d.%m.%Y")


def stamp(x) -> str:
    t = pd.Timestamp(x)
    if t.tzinfo is None:
        t = t.tz_localize("UTC")
    return t.tz_convert("Europe/Istanbul").strftime("%d.%m.%Y %H:%M")


def localize_dates(text: str) -> str:
    """Metin içindeki 2026-11-20 biçimli tarihleri 20.11.2026 yapar."""
    return re.sub(r"\b(\d{4})-(\d{2})-(\d{2})\b", r"\3.\2.\1", str(text))


def price_decimals(last: float, instrument_type: str = "") -> int:
    return 4 if instrument_type == DOVIZ or abs(last) < 10 else 2


MODEL_NAMES = {NAIVE: "Değişim yok (referans)", AR: "AR(p), klasik",
               ML_BASE: "Makine öğrenmesi", ML_TDA: "Makine öğrenmesi + TDA"}

TDA_NAMES = {"h0_toplam": "H0 toplam kalıcılık", "h0_maks": "H0 en uzun çubuk",
             "h0_entropi": "H0 entropi", "h1_sayi": "H1 döngü sayısı",
             "h1_toplam": "H1 toplam kalıcılık", "h1_maks": "H1 en uzun çubuk",
             "h1_entropi": "H1 entropi", "h0_sonsuz": "H0 sonsuz çubuk (hariç)",
             "h1_sonsuz": "H1 sonsuz çubuk (hariç)"}


def model(name: str) -> str:
    return MODEL_NAMES.get(name, name)


def tda(name: str) -> str:
    return TDA_NAMES.get(name.removeprefix("tda_"), name)
