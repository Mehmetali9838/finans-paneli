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


def facts(items: Iterable[tuple]) -> None:
    """(etiket, değer) ya da (etiket, değer, ⓘ HTML'i: ``info_html`` çıktısı, güvenilir)."""
    cells = "".join(f"<div><dt>{esc(it[0])}{it[2] if len(it) > 2 else ''}</dt><dd>{esc(it[1])}</dd></div>"
                    for it in items)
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


def headline(label: str, value: str, unit: str, info: str = "") -> None:
    st.html(f'<div class="fp-headline"><span>{esc(label)}{info}</span>'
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


# ----------------------------------------------------------------- tasarım sistemi v2
def tutor_on() -> bool:
    """Öğretici mod: açıksa bölüm başlarında ders kutuları gösterilir (varsayılan açık)."""
    return bool(st.session_state.get("tutor", True))


def info_html(title: str, what: str, example: str = "", warn: str = "") -> str:
    """ⓘ baloncuğu (HTML parçası): tanım, o anki verilerle örnek, dikkat."""
    parts = [f'<b class="fp-i-t">{esc(title)}</b>', f"<p>{esc(what)}</p>"]
    if example:
        parts.append(f'<p class="fp-i-eg"><span class="fp-i-lbl">Örnek</span>{esc(example)}</p>')
    if warn:
        parts.append(f'<p class="fp-i-warn"><span class="fp-i-lbl">Dikkat</span>{esc(warn)}</p>')
    return (f'<details class="fp-i"><summary aria-label="Açıklama: {esc(title)}" title="Ne demek?">i</summary>'
            f'<div class="fp-i-pop">{"".join(parts)}</div></details>')


def lesson(title: str, text: str, example: str = "", icon: str = "?") -> None:
    """Öğretici mod kutusu: bu bölüm ne anlatıyor + örnek."""
    if not tutor_on():
        return
    eg = f'<p class="fp-eg">{esc(example)}</p>' if example else ""
    st.html(f'<div class="fp-lesson"><div class="fp-lesson-icon">{esc(icon)}</div><b>{esc(title)}</b>'
            f"<p>{esc(text)}</p>{eg}</div>")


def section(title: str, sub: str = "", info: str = "") -> None:
    st.html(f'<div class="fp-section-title fp-anim">{esc(title)}{info}</div>'
            + (f'<p class="fp-section-sub">{esc(sub)}</p>' if sub else ""))


def hero(title_html: str, text: str) -> None:
    """title_html güvenilir sabit metindir (vurgu için <span> içerir); kullanıcı girdisi verilmez."""
    st.html(f'<div class="fp-hero fp-anim"><h1>{title_html}</h1><p>{esc(text)}</p></div>')


def cards(items: Sequence[tuple[str, str, str, str]], steps: bool = False) -> None:
    """(simge, başlık, metin, örnek) kartları; örnek, '**' ile kalın yazılabilen tek satırdır."""
    out = []
    for i, (icon, title, text, example) in enumerate(items):
        eg = ""
        if example:
            bits = esc(example).split("**")
            eg = '<div class="fp-eg">' + "".join(f"<b>{b}</b>" if k % 2 else b for k, b in enumerate(bits)) + "</div>"
        ic = f'<div class="fp-card-icon">{esc(icon)}</div>' if icon else ""
        out.append(f'<div class="fp-card fp-anim" style="--i:{i}">{ic}<h4>{esc(title)}</h4>'
                   f"<p>{esc(text)}</p>{eg}</div>")
    cls = "fp-grid fp-steps" if steps else "fp-grid"
    st.html(f'<div class="{cls}">{"".join(out)}</div>')


def sparkline(values: Sequence[float], up: bool | None, width: int = 220, height: int = 46,
              delay_ms: int = 0) -> str:
    """Kendini çizen mini fiyat grafiği. Streamlit satır içi SVG'yi süzdüğü için animasyonunu kendi içinde
    taşıyan bir SVG, data URI'li <img> olarak verilir. Renk son değişimin yönünden."""
    import base64
    v = [float(x) for x in values if x == x]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    span = (hi - lo) or 1.0
    pts = [(i * width / (len(v) - 1), 3 + (height - 6) * (1 - (x - lo) / span)) for i, x in enumerate(v)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{line} L{width},{height} L0,{height} Z"
    color = "#42be65" if up else "#fa4d56" if up is False else "#78a9ff"
    d = delay_ms / 1000
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" preserveAspectRatio="none">'
           "<style>@keyframes d{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
           "@keyframes f{from{opacity:0}to{opacity:.16}}"
           f".l{{fill:none;stroke:{color};stroke-width:1.8;stroke-linejoin:round;stroke-linecap:round;"
           f"stroke-dasharray:1;animation:d 1.1s cubic-bezier(.2,.7,.2,1) {d + .15:.2f}s both}}"
           f".a{{fill:{color};opacity:.16;animation:f 1s ease {d + .5:.2f}s both}}"
           "@media (prefers-reduced-motion:reduce){.l,.a{animation:none}}</style>"
           f'<path class="a" d="{area}"/><path class="l" d="{line}" pathLength="1"/></svg>')
    uri = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    return f'<img class="fp-spark" src="{uri}" alt="">'


def market_card(i: int, name: str, symbol: str, kind: str, price: str, unit: str, change: float | None,
                date: str, spark: Sequence[float]) -> None:
    cls = "" if fmt.missing(change) else "fp-up" if change > 0 else "fp-down" if change < 0 else ""
    up = bool(spark[-1] >= spark[0]) if len(spark) > 1 else None     # grafiğin rengi kendi döneminin yönü
    st.html(f'<div class="fp-card fp-anim" style="--i:{i}"><div class="fp-mc-top"><div>'
            f'<div class="fp-mc-name">{esc(name)}</div><div class="fp-mc-sym">{esc(symbol)} · {esc(kind)}</div>'
            f'</div><span class="fp-chip {cls}">{esc(fmt.pct(change, signed=True))}</span></div>'
            f'<div class="fp-mc-price">{esc(price)}<small>{esc(unit)}</small></div>'
            f'{sparkline(spark, up, delay_ms=60 * i)}'
            f'<div class="fp-mc-foot"><span>Son 3 ay</span><span>{esc(date)}</span></div></div>')


def scenarios(items: Sequence[tuple[str, str, str, str, str]]) -> None:
    """Senaryo kartları: (başlık, değer, alt satır, ⓘ HTML'i, ton: up/down/mid)."""
    out = []
    for i, (title, value, sub, info, tone) in enumerate(items):
        out.append(f'<div class="fp-card fp-scn fp-scn-{esc(tone)} fp-anim" style="--i:{i}">'
                   f'<div class="fp-scn-t">{esc(title)}{info}</div><div class="fp-scn-v">{esc(value)}</div>'
                   f'<div class="fp-scn-s">{esc(sub)}</div></div>')
    st.html(f'<div class="fp-grid fp-scns">{"".join(out)}</div>')


def explainers(items: Sequence[tuple[str, str]]) -> None:
    """Başlığın altında küçük açıklama satırı: (terim, ``info_html`` çıktısı) çiftleri."""
    cells = "".join(f'<span class="fp-xp-item">{esc(label)}{info}</span>' for label, info in items)
    st.html(f'<div class="fp-xp fp-anim"><span class="fp-xp-lbl">Açıklamalar</span>{cells}</div>')


def tour() -> None:
    """Varlık sayfasının ilk açılışındaki kısa tur (öğretici mod açıkken, oturum başına bir kez)."""
    steps = [
        ("Sekmeler tek soru cevaplar.", "Tahmin: “fiyat nerede olabilir?”, Risk: “kötü günde ne kaybederim?”, "
         "Portföy: “birlikte tutunca ne olur?”"),
        ("ⓘ işaretine tıklayın.", "Tanım, bu varlığın kendi sayılarıyla bir örnek ve dikkat edilecek nokta açılır."),
        ("Mavi kutular derstir.", "Her bölümün ne anlattığını örnekle söyler. Üstteki “Öğretici mod” ile "
         "kapatabilirsiniz."),
        ("Ufku değiştirin.", "Üst çubuktaki “Ufuk” 1, 5 veya 20 işlem günü sonrası için aralığı yeniden hesaplar."),
    ]
    items = "".join(f'<li style="--i:{i}"><b>{esc(a)}</b> {esc(b)}</li>' for i, (a, b) in enumerate(steps))
    st.html(f'<div class="fp-tour fp-anim"><h3>Hızlı tur: bu sayfa nasıl okunur?</h3><ol>{items}</ol></div>')
