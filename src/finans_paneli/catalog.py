"""Varlık modeli ve yerel sembol çözümleme.

Yerel katalog bir *başlangıç* listesidir (``catalog_store`` ile JSON'dan, kaynak ve güncelleme
tarihiyle yüklenir); küresel arama değildir. Çevrim içi arama ayrı bir servistir
(``search_service``) ve başarısız olması yerel çözümlemeyi ENGELLEMEZ.

Eşleşme kademeleri (yüksekten düşüğe):
  100 kesin sembol           "froto.is"  → FROTO.IS
   95 sağlayıcı sembolü      "froto"     → FROTO.IS  (son ek eklenmiş biçim; yalnızca katalogda
                                           kayıtlı sembol için — körlemesine .IS eklenmez)
   90 tam ad / takma ad      "ford otosan"
   70 ad kelime öneki        "ford oto"
   50 ad içinde geçiyor      "otosan"
  Öneri (yaklaşık)          "frotto" → FROTO.IS? — ASLA otomatik seçilmez.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field, replace

# Enstrüman türleri (arayüzde aynen gösterilir)
ENDEKS = "Endeks"
HISSE = "Hisse"
DOVIZ = "Döviz çifti"
ALTIN_VADELI = "Altın - vadeli işlem"
ALTIN_ETF = "Altın - ETF"
ALTIN_TURETILMIS = "Altın - türetilmiş (gram)"
FON = "Fon"
DIGER = "Diğer"
BILINMIYOR = "bilinmiyor"

SOURCE_LOCAL = "Yerel katalog"
SOURCE_ONLINE = "Yahoo çevrim içi arama"
SOURCE_USER = "Kullanıcı girdisi"

EXACT_SCORE = 90  # bu ve üstü "kesin" kabul edilir

KIND_SYMBOL = "kesin sembol"
KIND_PROVIDER_SYMBOL = "sağlayıcı sembolü"
KIND_NAME = "şirket adı / takma ad"
KIND_NAME_PARTIAL = "ad (kısmi)"
KIND_FUZZY = "öneri (yaklaşık)"
KIND_DIRECT = "doğrudan sembol (doğrulanmamış)"
KIND_ONLINE = "çevrim içi arama"


@dataclass(frozen=True)
class Asset:
    symbol: str
    name: str
    instrument_type: str
    exchange: str
    country: str
    currency: str
    provider: str = "yahoo"
    calendar: str = ""
    unit: str = ""
    aliases: tuple[str, ...] = ()
    note: str = ""
    source: str = SOURCE_LOCAL
    market: str = ""
    provider_exchange: str = ""      # sağlayıcının borsa kodu (ör. Yahoo "IST"); doğrulamada kullanılır
    verified: bool = False           # sağlayıcı meta verisiyle doğrulandı mı
    verified_at: str = ""
    provider_name: str = ""

    @property
    def label(self) -> str:
        return (f"{self.name} · {self.symbol} · {self.instrument_type} · "
                f"{self.exchange} · {self.country} · {self.currency}")

    @property
    def verification_text(self) -> str:
        if self.verified:
            text = f"doğrulandı ({self.verified_at[:10]})" if self.verified_at else "doğrulandı"
            return f"{text}, kullanıcı girdisi" if self.source == SOURCE_USER else text
        if self.source == SOURCE_USER:
            return "doğrulanmamış sembol"
        if self.source == SOURCE_ONLINE:
            return "arama sonucu (fiyat çekilince doğrulanır)"
        return "katalog kaydı (sağlayıcıyla henüz doğrulanmadı)"


@dataclass(frozen=True)
class Match:
    asset: Asset
    kind: str
    score: int

    @property
    def is_exact(self) -> bool:
        return self.score >= EXACT_SCORE


@dataclass
class Resolution:
    """Yerel çözümleme sonucu."""

    query: str
    matches: list[Match] = field(default_factory=list)       # kesin + kısmi
    suggestions: list[Match] = field(default_factory=list)   # yaklaşık (onay gerektirir)
    direct: list[Match] = field(default_factory=list)        # doğrudan sembol adayları

    @property
    def exact(self) -> list[Match]:
        return [m for m in self.matches if m.is_exact]

    @property
    def auto_selectable(self) -> Asset | None:
        """Tek ve kesin bir eşleşme varsa (ve başka güçlü aday yoksa) kullanıcıyı bekletmeden
        ilerletmek için. Ör. "ford": F kesin, FROTO güçlü kısmi → seçim kullanıcıya bırakılır."""
        ex = self.exact
        if len(ex) != 1:
            return None
        rivals = [m for m in self.matches if m.asset.symbol != ex[0].asset.symbol and m.score >= 70]
        return None if rivals else ex[0].asset

    @property
    def needs_choice(self) -> bool:
        return self.auto_selectable is None and bool(self.matches or self.direct or self.suggestions)


_TR_MAP = str.maketrans({"ı": "i", "İ": "i", "I": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
                         "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c",
                         "â": "a", "î": "i", "û": "u", "Â": "a", "Î": "i", "Û": "u"})
_SYMBOL_RE = re.compile(r"^[\^A-Za-z0-9][A-Za-z0-9.\-=^]{0,19}$")
_SUFFIXES = (".is", "=x", "=f", ".de", ".l", ".t")


def normalize(text: str) -> str:
    """Türkçe karakterleri ASCII'ye indirger, küçük harfe çevirir, boşlukları sadeleştirir."""
    return " ".join(text.translate(_TR_MAP).lower().split())


def bare_symbol(symbol: str) -> str:
    s = normalize(symbol)
    for suffix in _SUFFIXES:
        if s.endswith(suffix):
            return s[: -len(suffix)]
    return s.lstrip("^")


def looks_like_symbol(query: str) -> bool:
    q = query.strip()
    return bool(q) and " " not in q and bool(_SYMBOL_RE.match(q))


def _score(asset: Asset, q: str) -> tuple[int, str]:
    sym = normalize(asset.symbol)
    if q == sym:
        return 100, KIND_SYMBOL
    if q == bare_symbol(asset.symbol):
        return 95, KIND_PROVIDER_SYMBOL
    name = normalize(asset.name)
    aliases = [normalize(a) for a in asset.aliases]
    if q == name or q in aliases:
        return 90, KIND_NAME
    if len(q) >= 2 and (sym.startswith(q) or bare_symbol(asset.symbol).startswith(q)):
        return 75, KIND_PROVIDER_SYMBOL
    words = name.split() + [w for a in aliases for w in a.split()]
    if len(q) >= 2 and (name.startswith(q) or any(a.startswith(q) for a in aliases)
                        or any(w.startswith(q) for w in words)):
        return 70, KIND_NAME_PARTIAL
    if len(q) >= 3 and (q in name or any(q in a for a in aliases)):
        return 50, KIND_NAME_PARTIAL
    return 0, ""


def _fuzzy(q: str, catalog: tuple[Asset, ...], exclude: set[str], n: int = 5) -> list[Match]:
    keys: dict[str, Asset] = {}
    for a in catalog:
        for k in {bare_symbol(a.symbol), normalize(a.name), *(normalize(x) for x in a.aliases)}:
            keys.setdefault(k, a)
    out, seen = [], set(exclude)
    for k in difflib.get_close_matches(q, list(keys), n=n * 3, cutoff=0.72):
        a = keys[k]
        if a.symbol not in seen:
            seen.add(a.symbol)
            ratio = difflib.SequenceMatcher(None, q, k).ratio()
            out.append(Match(a, KIND_FUZZY, int(ratio * 40)))
        if len(out) >= n:
            break
    return out


def direct_symbol_candidates(query: str, known: set[str]) -> list[Match]:
    """Katalogda olmayan, sembole benzeyen girdi için DOĞRULANMAMIŞ adaylar.

    Girdi aynen aday olur. Son eki olmayan 3–6 harfli girdi için ayrıca "Borsa İstanbul adayı"
    (``.IS``) önerilir ve listede ÖNCE gelir: Yahoo'da BIST payları yalnızca ``.IS`` ekiyle bulunur, eksiz
    hali (ör. BETAE) 404 verir. Eksiz aday ABD payı gibi semboller için altta kalır. Hiçbiri körlemesine
    seçilmez; kullanıcı seçer ve fiyat çekilince borsa/tür sağlayıcı meta verisiyle doğrulanır.
    """
    q = query.strip()
    if not looks_like_symbol(q):
        return []
    sym = q.upper()
    out = []
    bist = re.fullmatch(r"[A-Za-z]{3,6}", q) is not None
    if bist and f"{sym}.IS" not in known:
        out.append(Match(Asset(f"{sym}.IS", f"{sym}.IS (Borsa İstanbul payıysa bunu seçin; doğrulanmamış)",
                               BILINMIYOR, "Borsa İstanbul (doğrulanmamış)", "Türkiye (doğrulanmamış)",
                               BILINMIYOR, source=SOURCE_USER, market="BIST", provider_exchange="IST",
                               calendar="sağlayıcı verisindeki işlem günleri"), KIND_DIRECT, 10))
    if sym not in known:
        name = (f"{sym} (eksiz sembol, ör. ABD payı; doğrulanmamış)" if bist
                else f"{sym} (doğrulanmamış sembol)")
        out.append(Match(Asset(sym, name, BILINMIYOR, BILINMIYOR,
                               BILINMIYOR, BILINMIYOR, source=SOURCE_USER,
                               calendar="sağlayıcı verisindeki işlem günleri"), KIND_DIRECT, 9 if bist else 10))
    return out


def resolve(query: str, catalog: tuple[Asset, ...] | None = None) -> Resolution:
    if catalog is None:
        catalog = get_catalog()
    q = normalize(query)
    res = Resolution(query=query)
    if len(q) < 1:
        return res
    scored = [(s, k, a) for a in catalog for s, k in [_score(a, q)] if s > 0]
    scored.sort(key=lambda t: (-t[0], t[2].symbol))
    res.matches = [Match(a, k, s) for s, k, a in scored]
    found = {m.asset.symbol for m in res.matches}
    if not res.exact and len(q) >= 3:
        res.suggestions = _fuzzy(q, catalog, found)
    if not res.exact:
        res.direct = direct_symbol_candidates(query, {a.symbol.upper() for a in catalog})
    return res


def search_local(query: str, catalog: tuple[Asset, ...] | None = None) -> list[Asset]:
    """Geriye uyumluluk: kesin + kısmi eşleşmeler (öneriler ve doğrulanmamış adaylar hariç)."""
    if len(normalize(query)) < 2:
        return []
    return [m.asset for m in resolve(query, catalog).matches]


@dataclass
class SearchOutcome:
    results: list[Asset]
    online_error: str | None = None
    online_used: bool = False

    @property
    def is_ambiguous(self) -> bool:
        return len(self.results) > 1

    @property
    def exact(self) -> Asset | None:
        return self.results[0] if len(self.results) == 1 else None


def search_assets(query: str, online_search=None, online: bool = True,
                  limit: int = 15) -> SearchOutcome:
    """Geriye uyumluluk: yerel + (isteğe bağlı) çevrim içi; çevrim içi hata yerel sonucu bozmaz."""
    results = search_local(query)
    outcome = SearchOutcome(results=list(results))
    if online and online_search is not None and len(normalize(query)) >= 2:
        outcome.online_used = True
        try:
            seen = {a.symbol.upper() for a in results}
            for a in online_search(query):
                if a.symbol.upper() not in seen:
                    seen.add(a.symbol.upper())
                    outcome.results.append(replace(a, source=SOURCE_ONLINE))
        except Exception as exc:  # ağ hatası aramayı bozmamalı
            detail = str(exc).split(". See ")[0][:120]
            outcome.online_error = f"Çevrim içi arama başarısız ({type(exc).__name__}: {detail})"
    outcome.results = outcome.results[:limit]
    return outcome


def get_catalog() -> tuple[Asset, ...]:
    from .catalog_store import load_catalog

    return load_catalog().assets


def __getattr__(name: str):
    # LOCAL_CATALOG geriye uyumluluk için tembel yüklenir
    if name == "LOCAL_CATALOG":
        return get_catalog()
    raise AttributeError(name)
