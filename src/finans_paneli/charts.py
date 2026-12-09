"""Plotly grafikleri: sabit (sürükleme/yakınlaştırma yok), yalnızca üzerine gelince değer gösterir.

Renkler dataviz doğrulayıcısıyla #161616 yüzeyinde test edildi (CVD, kontrast):
mavi #3987e5, turuncu #d95926, yeşil-mavi #199e70, sarı #c98500 (sabit sıra, döngüsüz).
Başlıklar grafiğin içinde değil sayfadadır; böylece lejantla çakışmaz.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .models import AR, ML_BASE, ML_TDA, NAIVE
from .ui import fmt

SURFACE = "#161616"
GRID = "#2c2c2c"
AXIS = "#525252"
MUTED = "#a8a8a8"
TEXT = "#c6c6c6"
FONT = "Segoe UI, system-ui, sans-serif"
SLOTS = ["#3987e5", "#d95926", "#199e70", "#c98500"]
MODEL_COLORS = {NAIVE: SLOTS[0], AR: SLOTS[1], ML_BASE: SLOTS[2], ML_TDA: SLOTS[3]}
MODEL_DASH = {NAIVE: "dot", AR: "dash", ML_BASE: "solid", ML_TDA: "solid"}

CONFIG = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False,
          "showAxisDragHandles": False, "responsive": True}

_DAY_MS = 86_400_000
_DATE_TICKS = [dict(dtickrange=[None, 27 * _DAY_MS], value="%d.%m.%y"),
               dict(dtickrange=[27 * _DAY_MS, "M11"], value="%m.%Y"),
               dict(dtickrange=["M12", None], value="%Y")]


def _layout(fig: go.Figure, height: int, *, dates: bool = False, legend: bool = False,
            hover: str = "closest") -> go.Figure:
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=SURFACE, plot_bgcolor=SURFACE, height=height,
        margin=dict(l=4, r=4, t=28 if legend else 8, b=4), separators=",.",
        font=dict(family=FONT, size=12, color=TEXT), dragmode=False, hovermode=hover,
        hoverlabel=dict(bgcolor="#262626", bordercolor=AXIS, font=dict(family=FONT, color="#f4f4f4")),
        showlegend=legend,
        legend=dict(orientation="h", x=0, y=1.01, yanchor="bottom", bgcolor="rgba(0,0,0,0)",
                    itemclick=False, itemdoubleclick=False))
    axis = dict(gridcolor=GRID, zeroline=False, linecolor=AXIS, fixedrange=True, automargin=True)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    if dates:
        fig.update_xaxes(showgrid=False, tickformatstops=_DATE_TICKS, hoverformat="%d.%m.%Y", tickangle=0)
    return fig


def price_chart(df: pd.DataFrame, mas: pd.DataFrame | None, decimals: int, show_volume: bool,
                height: int = 300) -> go.Figure:
    rows = 2 if show_volume else 1
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.04,
                        row_heights=[0.78, 0.22] if show_volume else [1.0])
    value = f"%{{y:,.{decimals}f}}"
    fig.add_trace(go.Scatter(x=df.index, y=df["price"], name="Fiyat", hovertemplate=value,
                             line=dict(color=SLOTS[0], width=2)), row=1, col=1)
    has_ma = mas is not None and len(mas.columns) > 0
    if has_ma:
        for i, c in enumerate(mas.columns):
            fig.add_trace(go.Scatter(x=mas.index, y=mas[c], name=f"{c[2:]} günlük ort.",
                                     hovertemplate=value,
                                     line=dict(color=SLOTS[1 + i % 3], width=1.5, dash="dot")),
                          row=1, col=1)
    if show_volume:
        fig.add_trace(go.Bar(x=df.index, y=df["volume"], name="Hacim", showlegend=False,
                             hovertemplate="%{y:,.0f}", marker=dict(color=AXIS, line=dict(width=0))),
                      row=2, col=1)
        fig.update_yaxes(nticks=3, row=2, col=1)
    fig.update_yaxes(side="right")
    return _layout(fig, height, dates=True, legend=has_ma, hover="x unified")


def line_chart(series: dict[str, pd.Series], height: int = 230, decimals: int = 2) -> go.Figure:
    fig = go.Figure()
    for i, (name, s) in enumerate(series.items()):
        fig.add_trace(go.Scatter(x=s.index, y=s, name=name, hovertemplate=f"%{{y:,.{decimals}f}}",
                                 line=dict(color=SLOTS[i % 4], width=2 if i == 0 else 1.5)))
    return _layout(fig, height, dates=True, legend=len(series) > 1, hover="x unified")


def acf_chart(acf_df: pd.DataFrame, column: str, slot: int = 0) -> go.Figure:
    fig = go.Figure(go.Bar(x=acf_df["gecikme"], y=acf_df[column],
                           marker=dict(color=SLOTS[slot], line=dict(width=0)),
                           hovertemplate="Gecikme %{x}<br>ACF %{y:.3f}<extra></extra>"))
    for sign in (1, -1):
        fig.add_hline(y=sign * float(acf_df["bant"].iloc[0]), line=dict(color=MUTED, dash="dash", width=1))
    fig.update_xaxes(title_text="Gecikme (gözlem)")
    return _layout(fig, 220)


def histogram(ret: pd.Series) -> go.Figure:
    fig = go.Figure(go.Histogram(x=ret * 100, nbinsx=80,
                                 marker=dict(color=SLOTS[0], line=dict(color=SURFACE, width=1)),
                                 hovertemplate="%{x:.2f}<br>%{y} gün<extra></extra>"))
    fig.update_xaxes(title_text="Günlük log getiri (%)")
    return _layout(fig, 230)


def persistence_diagram(dgms: list[np.ndarray]) -> go.Figure:
    finite = [d[np.isfinite(d[:, 1])] for d in dgms if len(d)]
    points = np.concatenate(finite) if finite else np.empty((0, 2))
    inf_y = (float(points[:, 1].max()) if len(points) else 1.0) * 1.1
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, inf_y], y=[0, inf_y], mode="lines", showlegend=False, hoverinfo="skip",
                             line=dict(color=MUTED, dash="dash", width=1)))
    fig.add_trace(go.Scatter(x=[0, inf_y], y=[inf_y, inf_y], mode="lines", showlegend=False, hoverinfo="skip",
                             line=dict(color=AXIS, width=1)))
    fig.add_annotation(x=inf_y, y=inf_y, text="∞", showarrow=False, xanchor="left", xshift=4)
    names = ("H0 bileşen", "H1 döngü")
    for k, d in enumerate(dgms[:2]):
        fin, inf = d[np.isfinite(d[:, 1])], d[~np.isfinite(d[:, 1])]
        fig.add_trace(go.Scatter(
            x=fin[:, 0], y=fin[:, 1], mode="markers", name=names[k],
            marker=dict(color=SLOTS[k], size=8, symbol=("circle", "diamond")[k],
                        line=dict(color=SURFACE, width=1)),
            hovertemplate=f"H{k}<br>Doğum %{{x:.3f}}<br>Ölüm %{{y:.3f}}<extra></extra>"))
        if len(inf):
            fig.add_trace(go.Scatter(
                x=inf[:, 0], y=[inf_y] * len(inf), mode="markers", name=f"H{k} sonsuz (hariç)",
                marker=dict(color=SLOTS[k], size=10, symbol="triangle-up"),
                hovertemplate=f"H{k} sonsuz<br>Doğum %{{x:.3f}}<extra></extra>"))
    fig.update_xaxes(title_text="Doğum")
    fig.update_yaxes(title_text="Ölüm")
    return _layout(fig, 280, legend=True)


def point_cloud(cloud: np.ndarray) -> go.Figure:
    """İlk iki koordinatın izdüşümü. 3B çizim döndürme/sürükleme gerektirdiği için kullanılmaz."""
    fig = go.Figure(go.Scatter(
        x=cloud[:, 0], y=cloud[:, 1], mode="markers+lines", line=dict(color=AXIS, width=1),
        marker=dict(size=7, color=np.arange(len(cloud)), colorscale=[[0, "#184f95"], [1, "#a6c8ff"]]),
        hovertemplate="Sıra %{marker.color}<extra></extra>"))
    fig.update_xaxes(title_text="x(t)")
    fig.update_yaxes(title_text="x(t+τ)")
    return _layout(fig, 280)


def backtest_chart(P: pd.DataFrame, models: list[str]) -> go.Figure:
    fig = go.Figure(go.Scatter(x=P.index, y=P["y"] * 100, name="Gerçekleşen", hovertemplate="%{y:.2f}",
                               line=dict(color=MUTED, width=1)))
    for m in models:
        fig.add_trace(go.Scatter(x=P.index, y=P[m] * 100, name=fmt.model(m), hovertemplate="%{y:.2f}",
                                 line=dict(color=MODEL_COLORS[m], width=2, dash=MODEL_DASH[m])))
    return _layout(fig, 260, dates=True, legend=True, hover="x unified")


def cumulative_error_chart(P: pd.DataFrame) -> go.Figure:
    diff = (np.abs(P["y"] - P[ML_BASE]) - np.abs(P["y"] - P[ML_TDA])).cumsum() * 100
    fig = go.Figure(go.Scatter(x=P.index, y=diff, name="Kümülatif fark", hovertemplate="%{y:.3f}",
                               line=dict(color=MODEL_COLORS[ML_TDA], width=2)))
    fig.add_hline(y=0, line=dict(color=MUTED, width=1, dash="dash"))
    return _layout(fig, 220, dates=True, hover="x unified")


def forecast_ranges(fc: pd.DataFrame, last_price: float, lo_col: str, hi_col: str,
                    decimals: int) -> go.Figure:
    """Model başına bir satır: ampirik aralık + nokta tahmin; son fiyat dikey çizgi."""
    fig = go.Figure()
    for _, r in fc.iterrows():
        name, color = fmt.model(r["Model"]), MODEL_COLORS[r["Model"]]
        point = r["Karşılık gelen fiyat"]
        fig.add_trace(go.Scatter(
            x=[r[lo_col], r[hi_col]], y=[name, name], mode="lines+markers", hoverinfo="x",
            line=dict(color=color, width=2),
            marker=dict(symbol="line-ns", size=12, color=color, line=dict(color=color, width=2))))
        fig.add_trace(go.Scatter(
            x=[point], y=[name], mode="markers+text", text=[fmt.num(point, decimals)],
            textposition="top center", textfont=dict(color=TEXT, size=12),
            marker=dict(size=10, color=color, line=dict(color=SURFACE, width=2)), hoverinfo="x"))
    fig.add_vline(x=last_price, line=dict(color=MUTED, width=1, dash="dash"),
                  annotation_text=f"Son {fmt.num(last_price, decimals)}", annotation_position="top",
                  annotation_font=dict(color=MUTED, size=11))
    fig = _layout(fig, 250)
    fig.update_layout(margin=dict(l=4, r=12, t=22, b=4))
    fig.update_xaxes(tickformat=f",.{decimals}f", hoverformat=f",.{decimals}f", nticks=6)
    fig.update_yaxes(range=[len(fc) - 0.6, -0.85], showgrid=False)
    return fig


def _blue(alpha: float) -> str:
    return f"rgba(57,135,229,{alpha})"


def fan_chart(price: pd.Series, fc, decimals: int) -> go.Figure:
    """Geçmiş + gelecekteki %50/%80/%90 bantları. Gelecekte takvim tarihi uydurulmaz: eksen işlem günüdür."""
    h = fc.horizon
    past = price.iloc[-{1: 15, 5: 40, 20: 90}.get(h, 40):]
    x0 = np.arange(-len(past) + 1, 1)
    x1 = np.arange(0, h + 1)
    path = np.vstack([np.full(fc.quantiles.shape[1], fc.last_price), fc.last_price * np.exp(fc.quantiles)])
    value = f"%{{y:,.{decimals}f}}"
    fig = go.Figure()
    for level, (lo, hi), alpha in ((90, (0, 18), 0.16), (80, (1, 17), 0.20), (50, (4, 14), 0.30)):
        fig.add_trace(go.Scatter(x=x1, y=path[:, hi], mode="lines", line=dict(width=0), showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=x1, y=path[:, lo], mode="lines", line=dict(width=0), fill="tonexty",
                                 fillcolor=_blue(alpha), name=f"%{level}", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x1, y=path[:, 9], mode="lines", name="Orta değer", hovertemplate=value,
                             line=dict(color=TEXT, width=1, dash="dot")))
    fig.add_trace(go.Scatter(x=x0, y=past, mode="lines", showlegend=False, name="Gerçekleşen",
                             customdata=[fmt.day(d) for d in past.index],
                             hovertemplate="%{customdata}<br>" + value + "<extra></extra>",
                             line=dict(color="#f4f4f4", width=1.8)))
    fig.add_vline(x=0, line=dict(color=AXIS, width=1))
    fig = _layout(fig, 232, legend=True)
    fig.update_layout(legend=dict(traceorder="reversed"))
    first = int(x0[0])
    ticks = [first, first // 2, 0, h]
    labels = [fmt.day(past.index[t - first])[:5] for t in ticks[:3]] + [f"+{h} gün"]
    fig.update_xaxes(tickvals=ticks, ticktext=labels, showgrid=False)
    fig.update_yaxes(side="right", tickformat=f",.{decimals}f", nticks=6)
    return fig


def var_history(t: pd.DataFrame, alpha: float) -> go.Figure:
    """Geriye dönük test: günlük getiri, o gün için önceden hesaplanmış VaR ve aşımlar."""
    col = f"VaR_{alpha}"
    hit = (t["r"] < t[col]).to_numpy()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t.index, y=t["r"], mode="markers", name="Günlük getiri",
                             marker=dict(color=MUTED, size=2.5), hovertemplate="%{y:.2f}"))
    fig.add_trace(go.Scatter(x=t.index, y=t[col], mode="lines", name=f"VaR %{alpha * 100:g}",
                             line=dict(color=SLOTS[0], width=1.6), hovertemplate="%{y:.2f}"))
    fig.add_trace(go.Scatter(x=t.index[hit], y=t["r"].to_numpy()[hit], mode="markers", name="Aşım",
                             marker=dict(color=SLOTS[1], size=6), hovertemplate="%{y:.2f}"))
    fig.update_yaxes(ticksuffix="%")
    return _layout(fig, 250, dates=True, legend=True)


def vol_history(h: pd.DataFrame) -> go.Figure:
    """Örneklem dışı HAR tahmini ve sonradan gerçekleşen 20 günlük oynaklık (yıllık %)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=h.index, y=h["gerceklesen"], name="Gerçekleşen", hovertemplate="%{y:.1f}",
                             line=dict(color=MUTED, width=1)))
    fig.add_trace(go.Scatter(x=h.index, y=h["tahmin"], name="Önceden tahmin", hovertemplate="%{y:.1f}",
                             line=dict(color=SLOTS[0], width=2)))
    fig.update_yaxes(ticksuffix="%")
    return _layout(fig, 230, dates=True, legend=True, hover="x unified")


def regime_chart(prob: pd.Series, price: pd.Series) -> go.Figure:
    """Üstte fiyat, altta gergin rejimde olma olasılığı."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.6, 0.4])
    p = price.reindex(prob.index)
    fig.add_trace(go.Scatter(x=p.index, y=p, name="Fiyat", hovertemplate="%{y:,.2f}",
                             line=dict(color=SLOTS[0], width=1.6)), row=1, col=1)
    fig.add_trace(go.Scatter(x=prob.index, y=prob * 100, name="P(gergin)", fill="tozeroy",
                             fillcolor="rgba(217,89,38,0.35)", hovertemplate="%{y:.0f}%",
                             line=dict(color=SLOTS[1], width=1)), row=2, col=1)
    fig.add_hline(y=50, line=dict(color=MUTED, width=1, dash="dash"), row=2, col=1)
    fig.update_yaxes(range=[0, 100], ticksuffix="%", nticks=3, row=2, col=1)
    fig.update_yaxes(side="right")
    return _layout(fig, 300, dates=True, hover="x unified")


def drawdown_chart(dd: pd.Series) -> go.Figure:
    fig = go.Figure(go.Scatter(x=dd.index, y=dd, fill="tozeroy", fillcolor="rgba(217,89,38,0.30)",
                               line=dict(color=SLOTS[1], width=1), hovertemplate="%{y:.1f}%"))
    fig.update_yaxes(ticksuffix="%")
    return _layout(fig, 220, dates=True, hover="x unified")


def band_history(t: pd.DataFrame) -> go.Figure:
    """Geçmişte verilen aralıklar ve gerçekleşen getiri."""
    fig = go.Figure()
    for level, alpha in ((90, 0.18), (80, 0.24)):
        fig.add_trace(go.Scatter(x=t.index, y=t[f"ust{level}"] * 100, mode="lines", line=dict(width=0),
                                 showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=t.index, y=t[f"alt{level}"] * 100, mode="lines", line=dict(width=0),
                                 fill="tonexty", fillcolor=_blue(alpha), name=f"%{level} aralık",
                                 hoverinfo="skip"))
    out = ((t["y"] < t["alt90"]) | (t["y"] > t["ust90"])).to_numpy()
    for mask, name, color, size in ((~out, "İçeride", MUTED, 2.5), (out, "Dışarıda", SLOTS[1], 4.5)):
        fig.add_trace(go.Scatter(x=t.index[mask], y=t["y"].to_numpy()[mask] * 100, mode="markers", name=name,
                                 marker=dict(color=color, size=size), hovertemplate="%{y:.2f}"))
    return _layout(fig, 240, dates=True, legend=True)


# ----------------------------------------------------------------- portföy
# 8 yuvalı sıra: ilk 4 panelin yuvaları, 5–8 referans paletin koyu adımları. #161616 üzerinde doğrulandı
# (validate_palette.js --mode dark: tüm denetimler geçti; en zayıf komşu çift sarı↔yeşil-mavi CVD ΔE 8,4).
SLOTS8 = SLOTS + ["#e24d8b", "#0aac23", "#9887ef", "#eb6263"]
DIVERGING = [[0.0, "#3987e5"], [0.5, "#383838"], [1.0, "#eb6263"]]   # −1 mavi · 0 gri · +1 kırmızı


def performance_chart(V: pd.DataFrame, names: dict[str, str], colors: dict[str, str]) -> go.Figure:
    """100'e endekslenmiş seriler (tek eksen); son değer sağda etiketli değil, lejant + üzerine gelince."""
    fig = go.Figure()
    for c in V.columns:
        fig.add_trace(go.Scatter(x=V.index, y=V[c], name=names.get(c, c), hovertemplate="%{y:,.1f}",
                                 line=dict(color=colors[c], width=2)))
    fig.add_hline(y=100, line=dict(color=AXIS, width=1))
    fig.update_yaxes(side="right")
    return _layout(fig, 320, dates=True, legend=True, hover="x unified")


def correlation_heatmap(C: pd.DataFrame, names: dict[str, str]) -> go.Figure:
    """Eksenlerde kısa kod (ör. THYAO, GC=F); tam ad üzerine gelince."""
    short = [c.removesuffix(".IS") for c in C.columns]
    full = [names.get(c, c) for c in C.columns]
    z = C.to_numpy(float)
    text = [[fmt.num(v, 2) for v in row] for row in z]
    hover = [[f"{full[i]} · {full[j]}: {text[i][j]}" for j in range(len(full))] for i in range(len(full))]
    fig = go.Figure(go.Heatmap(z=z, x=short, y=short, zmin=-1, zmax=1, colorscale=DIVERGING,
                               text=text, texttemplate="%{text}", textfont=dict(color="#f4f4f4", size=12),
                               customdata=hover, xgap=2, ygap=2, showscale=False,
                               hovertemplate="%{customdata}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, side="top", tickangle=0)
    return _layout(fig, 60 + 46 * len(short))


def contribution_chart(t: pd.DataFrame, names: dict[str, str]) -> go.Figure:
    labels = [names.get(c, c) for c in t.index]
    fig = go.Figure()
    for col, title, color in (("agirlik", "Ağırlık", SLOTS[0]), ("risk_payi", "Risk payı", SLOTS[1])):
        fig.add_trace(go.Bar(y=labels, x=t[col], name=title, orientation="h", marker=dict(color=color),
                             hovertemplate=f"{title}: %{{x:,.1f}}%<extra>%{{y}}</extra>"))
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(ticksuffix="%", zeroline=True, zerolinecolor=AXIS)
    return _layout(fig, 70 + 52 * len(labels), legend=True)


def pattern_chart(price: pd.Series, dates: tuple, values: tuple, name: str, bullish: bool,
                  decimals: int, height: int = 260) -> go.Figure:
    """Formasyon: fiyat (formasyon çevresi) + kullanılan uç noktalar ve onları birleştiren çizgi."""
    fig = go.Figure()
    value = f"%{{y:,.{decimals}f}}"
    fig.add_trace(go.Scatter(x=price.index, y=price, name="Fiyat", hovertemplate=value,
                             line=dict(color=TEXT, width=1.5)))
    color = SLOTS[2] if bullish else SLOTS[1]
    fig.add_trace(go.Scatter(x=list(dates), y=list(values), name=name, mode="lines+markers",
                             hovertemplate=value, line=dict(color=color, width=2),
                             marker=dict(size=9, color=color, line=dict(color=SURFACE, width=2))))
    fig.update_yaxes(side="right")
    return _layout(fig, height, dates=True, legend=True, hover="x unified")
