"""Yatay kaymayan HTML bileşenleri.

``st.dataframe`` bilerek kullanılmaz (tuval tablosu dar alanda yana kayar).
Dışarıdan gelen her metin (Yahoo adları, kullanıcı girdisi) HTML-escape edilir.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from html import escape
from pathlib import Path

import streamlit as st

from . import fmt

_CSS = Path(__file__).with_name("style.css")


def inject_css() -> None:
    st.html(f"<style>{_CSS.read_text(encoding='utf-8')}</style>")


def esc(x) -> str:
    return escape(str(x), quote=True)


def brand() -> None:
    st.html('<a class="fp-brand" href="./" target="_self" title="Ana sayfa (Piyasalar)">Finans Paneli</a>')


def _cell(value) -> str:
    """Değer ya da (değer, alt açıklama)."""
    if isinstance(value, tuple):
        main, sub = value
        return f"<span>{esc(main)}" + (f"<small>{esc(sub)}</small>" if sub else "") + "</span>"
    return f"<span>{esc(value)}</span>"


def table(headers: Sequence[str], rows: Iterable[Sequence], caption: str = "", text: bool = False) -> None:
    head = "".join(f'<th scope="col">{esc(h)}</th>' for h in headers)
    body = "".join(
        "<tr>" + "".join(f'<td data-label="{esc(h)}">{_cell(v)}</td>' for h, v in zip(headers, row)) + "</tr>"
        for row in rows)
    cap = f"<caption>{esc(caption)}</caption>" if caption else ""
    cls = "fp-table fp-text" if text else "fp-table"
    st.html(f'<table class="{cls}">{cap}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def facts(items: Iterable[tuple[str, str]]) -> None:
    cells = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in items)
    st.html(f'<dl class="fp-facts">{cells}</dl>')


def quote(*, name: str, symbol: str, details: Sequence[str], last: str, currency: str,
          change: float | None, date: str, state: str, warn: bool, note: str = "",
          date_label: str = "Son kapanış") -> None:
    chg = ""
    if not fmt.missing(change):
        cls = "fp-up" if change > 0 else "fp-down" if change < 0 else ""
        chg = f'<span class="fp-change {cls}">{esc(fmt.pct(change, signed=True))}</span>'
    meta = " · ".join([f"<b>{esc(symbol)}</b>", *(esc(d) for d in details if d)])
    extra = f'<div class="fp-meta fp-warn">{esc(note)}</div>' if note else ""
    state_cls = ' class="fp-warn"' if warn else ""
    st.html(
        f'<div class="fp-quote"><div class="fp-quote-id"><h1>{esc(name)}</h1>'
        f'<div class="fp-meta">{meta}</div>{extra}</div>'
        f'<div class="fp-price"><strong data-field="last-price">{esc(last)}</strong>'
        f'<span class="fp-unit" data-field="currency">{esc(currency)}</span>{chg}'
        f'<div class="fp-meta">{esc(date_label)} <span data-field="last-date">{esc(date)}</span>'
        f' · <span{state_cls}>{esc(state)}</span></div></div></div>')


def row(title: str, detail: str, side: str = "", side_detail: str = "") -> None:
    right = (f'<div class="fp-row-side">{esc(side)}<div class="fp-meta">{esc(side_detail)}</div></div>'
             if side or side_detail else "")
    st.html(f'<div class="fp-row"><div class="fp-row-main">{esc(title)}'
            f'<div class="fp-meta">{esc(detail)}</div></div>{right}</div>')


def market_row(name: str, detail: str, price: str, unit: str, change: float | None, date: str) -> None:
    cls = "" if fmt.missing(change) else "fp-up" if change > 0 else "fp-down" if change < 0 else ""
    st.html(f'<div class="fp-market"><div class="fp-market-name">{esc(name)}'
            f'<div class="fp-meta">{esc(detail)}</div></div>'
            f'<div class="fp-market-price">{esc(price)} <span class="fp-meta">{esc(unit)}</span></div>'
            f'<div class="fp-market-change {cls}">{esc(fmt.pct(change, signed=True))}</div>'
            f'<div class="fp-market-date">{esc(date)}</div></div>')


def headline(label: str, value: str, unit: str) -> None:
    st.html(f'<div class="fp-headline"><span>{esc(label)}</span>'
            f'<strong data-field="interval90">{esc(value)}</strong><em>{esc(unit)}</em></div>')


def finding(text: str) -> None:
    st.html(f'<p class="fp-finding">{esc(text)}</p>')


def note(text: str) -> None:
    st.html(f'<p class="fp-note">{esc(text)}</p>')


def bullets(items: Iterable[str]) -> None:
    st.html('<ul class="fp-list">' + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>")


def demo_banner() -> None:
    st.html('<div class="fp-demo">DEMO MODU: Tüm sonuçlar sentetik veriye dayanır; gerçek piyasa '
            "verisi değildir.</div>")


def technical(detail: str, label: str = "Teknik ayrıntı") -> None:
    if detail:
        with st.expander(label):
            st.code(detail[:2000], language=None, wrap_lines=True)


# ----------------------------------------------------------------- tembel sekmelerde bileşen durumu
def kept(key: str, valid=None, **defaults) -> dict:
    """Tembel sekmede (yalnız açık sekme çizilir) bileşen durumunu korur. Streamlit, bir çalıştırmada
    çizilmeyen bileşenin değerini siler; değer gölge anahtarda (``_keep_<key>``) saklanır ve bileşen yeniden
    çizilmeden önce geri yüklenir. Dönüş: bileşene verilecek varsayılanlar (değer zaten varsa boş; böylece
    "hem varsayılan hem oturum değeri" uyarısı çıkmaz). ``valid``: geri yüklenecek değer için denetim."""
    ss = st.session_state
    shadow = f"_keep_{key}"
    if key not in ss and shadow in ss and (valid is None or valid(ss[shadow])):
        ss[key] = ss[shadow]
    return {} if key in ss else defaults


def keep(key: str) -> None:
    if key in st.session_state:
        st.session_state[f"_keep_{key}"] = st.session_state[key]
