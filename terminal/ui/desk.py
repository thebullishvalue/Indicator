"""The security desk: the tabs a desk keeps on the instrument itself, beside Anumaan's own (Plan, Forecast, Audit, Signals).

    Financials  what does the business earn and owe?   statements (annual / quarterly), margins, growth, earnings record
    Risk        how does it move, and with what?       volatility, drawdowns, value at risk, beta and correlation, seasonality
    News        what is being said, what is due?       headlines, the earnings date, dividends and splits
    Data        the numbers themselves                  every bar with Anumaan's series, to read or download

The Overview (what it is, how it has done) stays in panels.py. Every figure here is Yahoo's, delayed; where Yahoo has no
answer the panel says so in its place.
"""
from __future__ import annotations

import html as _html
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui import components as K, say, theme, usage
from engine.board import since
from ui.panels import _TOK, _big, _chart, _fig, _na, _px, _sg, _signed_pct, _unsigned_zero

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _tok(tok: dict) -> None:
    _TOK.clear()
    _TOK.update(tok)


def _pc(x, dec: int = 1) -> str:
    return "—" if _na(x) else _unsigned_zero(f"{100 * x:.{dec}f}%".replace("-", "−"))


def _card_money(x, cur: str) -> str:
    """Money on a card, where a lakh crore does not fit in full: 1,057,219 Cr reads 10.57 L Cr. The tables give it in full."""
    return f"{'−' if x < 0 else ''}{abs(x) / 1e12:,.2f} L Cr" if cur == "INR" and not _na(x) and abs(x) >= 1e12 else _big(x, cur)


def _tone_sign(tok: dict):
    # the family's table tones (as Plan, Forecast and Audit colour theirs), not the chart's candle colours
    return lambda v: None if not isinstance(v, str) or v in ("—", "") else "var(--short)" if v.startswith("−") else "var(--long)" if v.startswith("+") else None


# ═══ FINANCIALS ═════════════════════════════════════════════════════════════
def _line(df: pd.DataFrame, *names) -> pd.Series:
    for n in names:
        if n in df.index:
            return pd.to_numeric(df.loc[n], errors="coerce")
    return pd.Series(np.nan, index=df.columns, dtype=float)


def _periods(inc: pd.DataFrame, bal: pd.DataFrame) -> list:
    """The periods with a revenue or net income line (or, with no income statement, total assets): Yahoo carries an
    older column with almost nothing filed in it, which is dropped."""
    keep = set()
    if not inc.empty:
        key = pd.concat([_line(inc, "Total Revenue", "Operating Revenue"), _line(inc, "Net Income", "Net Income Common Stockholders")], axis=1)
        keep |= set(key.index[key.notna().any(axis=1)])
    if not keep and not bal.empty:
        a = _line(bal, "Total Assets")
        keep |= set(a.index[a.notna()])
    return sorted(keep, reverse=True)[:6]


def lender(op: pd.Series, gp: pd.Series, nii: pd.Series, loans: pd.Series, assets: pd.Series) -> bool:
    """A bank or a finance company, by what it files: no operating or gross profit, interest earned over interest paid, and
    loans that are a fifth or more of what it owns (JPMorgan's are a third; an insurer's are under a hundredth)."""
    share = (loans / assets).dropna()
    return bool(op.isna().all() and gp.isna().all() and (nii.dropna() > 0).any() and len(share) and share.iloc[0] >= 0.2)


def financials(stm: dict | None, state: str, fund: dict, currency: str, tok: dict, name: str) -> None:
    """The statements as an analyst reads them: the lines that matter, newest period first, with margins and growth."""
    _tok(tok)
    if state == "none":
        K.box("Statements are filed by companies: an index, a future, a currency, a coin or a fund has none.")
        return
    parts = [] if not stm else [f for p in ("annual", "quarterly") for f in stm[p].values()]
    if not parts or all(f.empty for f in parts):
        K.box("Yahoo did not answer for the statements just now. Refresh in a minute.", "warn")
        return
    fcur = fund.get("financialCurrency") or currency
    money = lambda x: _big(x, fcur)
    cash_ = lambda x: _card_money(x, fcur)
    # statements write a negative in parentheses, as filed: (122,916 Cr)
    acct = lambda x: "—" if _na(x) else f"({_big(-x, fcur)})" if x < 0 else _big(x, fcur)
    with st.container(key="fin_ctl"):
        period = st.segmented_control("Period", ["Annual", "Quarterly"], key="fin_period",
                                      label_visibility="collapsed", on_change=theme.one_stays("fin_period", "Annual")) or "Annual"
    P = stm["annual" if period == "Annual" else "quarterly"]
    inc, bal, cf = P["income"], P["balance"], P["cash"]
    cols = _periods(inc, bal)
    if not cols:
        K.box(f"Yahoo has no {period.lower()} statements for {name}.")
        return
    q = period == "Quarterly"
    lab = [pd.Timestamp(c).strftime("%b %Y") for c in cols]
    R = lambda df, *n: _line(df, *n).reindex(cols) if not df.empty else pd.Series(np.nan, index=cols)
    rev = R(inc, "Total Revenue", "Operating Revenue")
    gp, op = R(inc, "Gross Profit"), R(inc, "Operating Income", "EBIT")
    ebitda, ni = R(inc, "EBITDA", "Normalized EBITDA"), R(inc, "Net Income", "Net Income Common Stockholders")
    eps = R(inc, "Diluted EPS", "Basic EPS")
    eps_lab = "EPS · diluted"
    # growth against the same period a year before, found by date: Yahoo sometimes skips a quarter
    year_ago = {c: next((c2 for c2 in cols if abs((pd.Timestamp(c) - pd.Timestamp(c2)).days - 365) <= 45), None) for c in cols}
    grow = lambda s: pd.Series([s[c] / s[year_ago[c]] - 1 if year_ago[c] is not None and not _na(s[year_ago[c]]) and s[year_ago[c]] > 0
                                and not _na(s[c]) else np.nan for c in cols], index=cols)
    assets, liab = R(bal, "Total Assets"), R(bal, "Total Liabilities Net Minority Interest")
    equity = R(bal, "Stockholders Equity", "Common Stock Equity")
    debt, cash = R(bal, "Total Debt"), R(bal, "Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments")
    netdebt = R(bal, "Net Debt")
    netdebt = netdebt.where(netdebt.notna(), debt - cash)
    shares = R(bal, "Ordinary Shares Number", "Share Issued").bfill().ffill()   # a share count changes slowly: carried to periods without one
    if eps.isna().all() and shares.notna().any():      # Yahoo files no EPS line for some companies: net income over shares
        eps, eps_lab = ni / shares, "EPS · net income / shares"
    ocf, capex = R(cf, "Operating Cash Flow"), R(cf, "Capital Expenditure")
    fcf = R(cf, "Free Cash Flow")
    fcf = fcf.where(fcf.notna(), ocf + capex)
    divs, buyb = R(cf, "Cash Dividends Paid"), R(cf, "Repurchase Of Capital Stock")

    nii, loans = R(inc, "Net Interest Income"), R(bal, "Net Loan")
    bank = lender(op, gp, nii, loans, assets)

    # the latest period, on cards
    i0 = 0
    roe = ni.iloc[i0] / equity.iloc[i0] * (4 if q else 1) if equity.iloc[i0] > 0 else np.nan      # on a deficit a profit would read as a loss
    card = lambda label, v, sub="", tone="neutral", tip="": dict(label=label, value=v, subtext=sub, tone=tone, tooltip=tip)
    fours = "Four times the quarter's, so it reads as a year. " if q else ""
    g0 = grow(rev).iloc[i0]
    ratio = lambda a, b: a.iloc[i0] / b.iloc[i0] if not _na(b.iloc[i0]) and b.iloc[i0] else np.nan
    gn, gl = grow(nii).iloc[i0], grow(loans).iloc[i0]
    on_year = lambda g: "" if _na(g) else f"{_signed_pct(g, 1)} on a year before"
    three = [        # a lender has no operating margin, and its borrowings and cash flow are its trade, not its debt or its surplus
        card("Net interest income", cash_(nii.iloc[i0]), on_year(gn), tip="Interest earned less interest paid: a lender's main income."),
        card("Loans", cash_(loans.iloc[i0]), on_year(gl), tip="What customers owe it, after what it has set aside for bad loans."),
        card("Return on assets", _pc(ratio(ni, assets) * (4 if q else 1), 2), "quarter × 4" if q else "", tip="Net income over everything it owns. " + fours)] if bank else [
        card("Operating margin", _pc(op.iloc[i0] / rev.iloc[i0]), tip="Operating income, before interest and tax, as a share of revenue."),
        card("Free cash flow", cash_(fcf.iloc[i0]), "" if _na(fcf.iloc[i0] / rev.iloc[i0]) else f"{_pc(fcf.iloc[i0] / rev.iloc[i0])} of revenue",
             tip="Cash from the business less what it spent on plant and equipment."),
        card("Net cash" if netdebt.iloc[i0] < 0 else "Net debt", cash_(abs(netdebt.iloc[i0])),
             "" if _na(netdebt.iloc[i0] / equity.iloc[i0]) else "equity is negative" if equity.iloc[i0] <= 0 else f"{abs(netdebt.iloc[i0]) / equity.iloc[i0]:.2f}× equity",
             tip="Borrowings less cash; net cash when the cash is larger.")]
    K.kpi_strip([
        card("Revenue", cash_(rev.iloc[i0]), f"{'quarter' if q else 'year'} to {lab[0]}" + ("" if _na(g0) else f" · {_signed_pct(g0, 1)} on a year before"),
             "neutral" if _na(g0) or not g0 else "success" if g0 > 0 else "danger",
             "What it sold. Every card here is for the same period. Green when it grew on the same period a year before, red when it fell."),
        card("Net income", cash_(ni.iloc[i0]), "" if _na(ni.iloc[i0] / rev.iloc[i0]) else f"net margin {_pc(ni.iloc[i0] / rev.iloc[i0])}",
             "neutral" if _na(ni.iloc[i0]) or not ni.iloc[i0] else "success" if ni.iloc[i0] > 0 else "danger",
             "The profit left for shareholders after every cost. Green for a profit, red for a loss."),
        three[0],
        card(eps_lab.replace("net income / shares", "approx."), "—" if _na(eps.iloc[i0]) else f"{eps.iloc[i0]:,.2f}", "" if _na(grow(eps).iloc[i0]) else f"{_signed_pct(grow(eps).iloc[i0], 1)} on a year before",
             tip="Net income for each share. " + ("Yahoo files no such line for this company, so it is net income over the shares it reports." if "net income" in eps_lab else "")),
        *three[1:],
        card("Return on equity", _pc(roe), "equity is negative" if equity.iloc[i0] <= 0 else "quarter × 4" if q else "", tip="Net income over the shareholders' equity at the period's end. " + fours),
        card("Book value / share", "—" if _na(equity.iloc[i0] / shares.iloc[i0]) else f"{equity.iloc[i0] / shares.iloc[i0]:,.2f}", fcur,
             tip="Shareholders' equity for each share. A period with no share count takes the nearest one."),
    ], key="kpi-fin", max_cols=8)

    def table(rows):
        rows = [r for r in rows if r[1].notna().any()]          # a line this company does not file is no line
        out = pd.DataFrame([{"Line": r[0], **{lb: r[2](v) for lb, v in zip(lab, r[1].tolist())}} for r in rows])
        K.table(out, align_left=("Line",), tone={lb: _tone_sign(tok) for lb in lab})
    left, right = st.columns(2, gap="small")
    with left:
        with K.panel("fin-inc", "Income statement", context=f"{period.lower()} · {fcur}" + (" · growth on the same quarter a year before" if q else ""),
                     help="The lines an analyst reads first, as Yahoo files them. Margins are on revenue; growth is on the same period a year before."):
            table([("Revenue", rev, acct), ("Revenue growth", grow(rev), lambda x: _signed_pct(x, 1)),
                   *([("Net interest income", nii, acct)] if bank else []), ("Gross profit", gp, acct),
                   ("Gross margin", gp / rev, _pc), ("Operating income", op, acct), ("Operating margin", op / rev, _pc),
                   ("EBITDA", ebitda, acct), ("Net income", ni, acct), ("Net margin", ni / rev, _pc),
                   (eps_lab, eps, lambda x: "—" if _na(x) else f"{x:,.2f}"), ("EPS growth", grow(eps), lambda x: _signed_pct(x, 1))])
        with K.panel("fin-bal", "Balance sheet", context=f"at each period's end · {fcur}",
                     help="Net debt is Yahoo's: borrowings less cash. Total debt also counts leases, so the two can differ by more than the cash. In parentheses, "
                          "net cash. Assets exceed liabilities and equity by the share of subsidiaries others own."):
            if bal.empty:
                K.note(f"Yahoo has no {period.lower()} balance sheet for {name}.")
            else:
                table([("Total assets", assets, acct), ("Total liabilities", liab, acct), ("Shareholders' equity", equity, acct),
                       *([("Loans", loans, acct), ("Cash and equivalents", cash, acct), ("Equity / assets", equity / assets, _pc)] if bank else
                         [("Total debt", debt, acct), ("Cash and equivalents", cash, acct), ("Net debt", netdebt, acct),
                          ("Debt / equity", debt / equity.where(equity > 0), lambda x: "—" if _na(x) else f"{x:.2f}")]),
                       ("Book value / share", equity / shares, lambda x: "—" if _na(x) else f"{x:,.2f}")])
    with right:
        with K.panel("fin-chart", "Revenue and profit", context=f"{period.lower()} · {fcur}",
                     help="Side by side for each period. A loss is a bar below zero. The figures are in the hover and in the tables."):
            fig = go.Figure()
            xs = lab[::-1]
            # three steps of one hue, darkest the bottom line: red and green read as loss and gain in the family, and a
            # year's profit drawn red read as a loss (a loss is the bar below zero, whatever its colour)
            for nm, s_, col in (("Revenue", rev, "rgba(176,185,198,0.45)"),
                                ("Net interest income", nii, "rgba(157,189,249,0.45)") if bank else ("Operating income", op, "rgba(157,189,249,0.45)"),
                                ("Net income", ni, "rgba(157,189,249,0.9)")):
                v = s_.tolist()[::-1]
                fig.add_trace(go.Bar(x=xs, y=v, name=nm, marker_color=col, customdata=[f"{nm} · {x}<br>{money(y)}" for x, y in zip(xs, v)],
                                     hovertemplate="%{customdata}<extra></extra>"))
            fig.update_layout(**dict(_fig(tok, 262), barmode="group", bargap=0.25, hovermode="closest"))
            fig.update_xaxes(gridcolor=tok["grid"], type="category")
            fig.update_yaxes(gridcolor=tok["grid"], side="right", showticklabels=False)   # the figures are in the hover and the table
            _chart(fig)
        with K.panel("fin-cash", "Cash flow", context=f"{period.lower()} · {fcur}",
                     help="Money spent is in parentheses. Free cash flow is operating cash flow less capital expenditure; its margin is on revenue."):
            if cf.empty or cf.reindex(columns=cols).isna().all().all():
                K.note(f"Yahoo has no {period.lower()} cash flow statement for {name}.")
            else:
                table([("Operating cash flow", ocf, acct), ("Capital expenditure", capex, acct),
                       *([] if bank else [("Free cash flow", fcf, acct), ("FCF margin", fcf / rev, _pc)]), ("Dividends paid", divs, acct), ("Share buybacks", buyb, acct)])
        _earnings(stm.get("earnings"), tok)


def _earnings(ed: pd.DataFrame | None, tok: dict) -> None:
    with K.panel("fin-eps", "Earnings", context="EPS against the analysts' estimate",
                 help="Yahoo's earnings calendar: the estimate going in, what was reported, and the surprise. The next date is Yahoo's expectation."):
        if ed is None or ed.empty:
            K.note("Yahoo has no earnings calendar for this symbol.")
            return
        now = pd.Timestamp.now(tz="UTC")
        rows = []
        for t_, r in ed.sort_index(ascending=False).iterrows():
            ts = pd.Timestamp(t_)
            ts = ts.tz_convert("UTC") if ts.tzinfo else ts.tz_localize("UTC")
            est, rep, sur = r.get("EPS Estimate"), r.get("Reported EPS"), r.get("Surprise(%)")
            upcoming = ts > now and _na(rep)
            if not upcoming and _na(rep) and _na(est):
                continue
            rows.append({"Date": ts.strftime("%d %b %Y") + (" · next" if upcoming else ""), "Estimate": "—" if _na(est) else f"{est:,.2f}",
                         "Reported": "—" if _na(rep) else f"{rep:,.2f}", "Surprise": "—" if _na(sur) else _sg(float(sur), ".1f") + "%"})
        upcoming = [r for r in rows if r["Date"].endswith("next")][-1:]
        past = [r for r in rows if not r["Date"].endswith("next")][:7]
        K.table(pd.DataFrame(upcoming + past), align_left=("Date",), tone={"Surprise": _tone_sign(tok)})


# ═══ RISK ═══════════════════════════════════════════════════════════════════
def _closes(df: pd.DataFrame) -> pd.Series:
    c = df["close"].astype(float).dropna()
    c = c[c > 0]
    c.index = pd.DatetimeIndex(c.index).tz_localize(None).normalize() if c.index.tz is not None else pd.DatetimeIndex(c.index).normalize()
    return c[~c.index.duplicated(keep="last")]


def _bpy(c: pd.Series) -> float:
    """Bars a year, from the last two years of this series (about 250 for a stock, 365 for a coin)."""
    last = c.index[-1]
    n = int((c.index > last - pd.Timedelta(days=730)).sum())
    return max(50.0, min(366.0, n / 2 if len(c) and (last - c.index[0]).days >= 700 else 252.0))


def _beta_corr(c: pd.Series, cb: pd.Series, years: int = 2):
    """Beta and correlation on weekly returns (Friday to Friday) over two years, as desk terminals measure them: daily
    returns of markets in different time zones are not taken at the same moment (Nifty closes before New York opens),
    which drives a same-day correlation toward zero."""
    wk = lambda x: np.log(x.resample("W-FRI").last().dropna()).diff().dropna()
    j = pd.concat([wk(c), wk(cb)], axis=1, join="inner").dropna()
    j = j[j.index > j.index[-1] - pd.Timedelta(days=365 * years)] if len(j) else j
    if len(j) < 40:
        return np.nan, np.nan, len(j)
    a, b = j.iloc[:, 0], j.iloc[:, 1]
    return float(a.cov(b) / b.var()), float(a.corr(b)), len(j)


def risk(daily: pd.DataFrame, bench: pd.DataFrame | None, bench_name: str, others: dict, name: str, tok: dict, currency: str) -> None:
    """How the instrument moves, on its daily closes: how much, how deep it has fallen, what a bad day costs, what it moves
    with, and in which months."""
    _tok(tok)
    c = _closes(daily)
    if len(c) < 60:
        K.box(f"Risk needs at least 60 daily closes; {name} has {len(c)}.")
        return
    bpy = _bpy(c)
    ann = math.sqrt(bpy)
    r = np.log(c).diff().dropna()
    sr = c.pct_change().dropna()
    y1 = r.iloc[-int(bpy):]
    y3s = sr.iloc[-int(3 * bpy):]
    vol = lambda x: float(x.std() * ann) if len(x) > 5 else np.nan
    yrs = (c.index[-1] - c.index[0]).days / 365.25
    # a young listing says how long it has traded, not "5Y" over twenty months of it
    span = lambda n: f"{n}Y" if yrs >= n - 0.1 else f"{yrs:.1f}Y" if yrs >= 1 else f"{max(1, round(12 * yrs))}M"      # noqa: E731
    dd = c / c.cummax() - 1
    c5 = c[c.index > c.index[-1] - pd.Timedelta(days=5 * 365)]
    dd5 = c5 / c5.cummax() - 1
    var = lambda x, a: float(-np.quantile(x, a)) if len(x) > 50 else np.nan
    es = lambda x, a: float(-x[x <= np.quantile(x, a)].mean()) if len(x) > 50 else np.nan
    beta, corr, _ = _beta_corr(c, _closes(bench)) if bench is not None and len(bench) > 60 else (np.nan, np.nan, 0)
    K.kpi_strip([
        dict(label="Volatility · 20 days", value=_pc(vol(r.iloc[-20:])), subtext="as a yearly rate",
             tooltip="How widely daily returns have spread, as a yearly rate: in about two years of three the return should fall within this much of its average."),
        dict(label="Volatility · 1Y", value=_pc(vol(y1)), subtext=f"{_pc(vol(r.iloc[-int(5 * bpy):]))} over {span(5)}",
             tooltip="The same measure over the last year, and over the longer stretch beside it."),
        dict(label="Drawdown now", value=_pc(dd5.iloc[-1]), tone="danger" if dd5.iloc[-1] < -0.1 else "neutral",
             # both cards and the chart under them on the same five years; an older, higher peak is named beside it
             subtext=f"from a high of {c5.max():,.2f}" + (f" · {_pc(dd.iloc[-1])} from its record" if c.max() > c5.max() else ""),
             tooltip=f"How far the last close is below the highest close of the last {span(5)}. Red past 10%."),
        dict(label=f"Max drawdown · {span(5)}", value=_pc(dd5.min()), subtext=f"lowest in {dd5.idxmin():%b %Y}", tone="danger" if dd5.min() < 0 else "neutral",
             tooltip="The deepest fall from a high to a later low, on closes."),
        dict(label="VaR 95% · 1 day", value=_pc(var(y3s, 0.05), 2), subtext=f"from the last {span(3)}",
             tooltip="Value at risk: on 95 days in 100 the loss was smaller than this; on the other five it was larger."),
        dict(label="ES 95% · 1 day", value=_pc(es(y3s, 0.05), 2), subtext="average of the worst 5% of days",
             tooltip="Expected shortfall: the average loss on the days worse than the value at risk."),
        dict(label=f"Beta vs {bench_name}", value="—" if _na(beta) else f"{beta:.2f}", subtext="2Y of weekly returns",
             tooltip=f"How far this has moved, on average, for each 1% that {bench_name} moved."),
        dict(label="Correlation", value="—" if _na(corr) else f"{corr:.2f}", subtext=f"with {bench_name} · 2Y weekly",
             tooltip="How closely the two move together: 1 always the same way, 0 no link, −1 always opposite ways."),
    ], key="kpi-risk", max_cols=8)

    left, right = st.columns(2, gap="small")
    with left:
        with K.panel("risk-dd", "Drawdown", context=f"below the running high · {span(5)}",
                     help="How far the close stood below its highest close so far, every day. The deepest fall and when it bottomed are on the card above."):
            fig = go.Figure(go.Scatter(x=dd5.index, y=100 * dd5.values, fill="tozeroy", line=dict(color=tok["candleDown"], width=1),
                                       fillcolor="rgba(242,54,69,0.14)", customdata=[f"{_pc(v)} below the high" for v in dd5.values],   # the date is the header
                                       hovertemplate="%{customdata}<extra></extra>", showlegend=False))
            fig.update_layout(**_fig(tok, 240))
            fig.update_xaxes(gridcolor=tok["grid"])
            fig.update_yaxes(gridcolor=tok["grid"], side="right", ticksuffix="%")
            _chart(fig)
        with K.panel("risk-dist", "Daily returns", context=f"{span(3)} · against a normal curve of the same width",
                     help="How often each size of day came. Excess kurtosis above 0 means big days come more often than the normal curve (dotted) says. Skew below 0 "
                          "means the big days have more often been falls, above 0 rises."):
            x = 100 * y3s.values
            # Binned here, so a bar's hover names its range and its count with a typographic minus; Plotly's own
            # histogram hover gave one hyphen-signed edge, "-0.75%".
            dens, edges = np.histogram(x, bins=60, density=True)
            cnt, _ = np.histogram(x, bins=edges)
            _e = lambda v: _sg(v, ".2f") + "%"
            fig = go.Figure(go.Bar(x=(edges[:-1] + edges[1:]) / 2, y=dens, width=np.diff(edges), marker_color="rgba(157,189,249,0.55)",
                                   customdata=[f"{_e(a)} to {_e(b)}<br>{k:,} day{'s' if k != 1 else ''}" for a, b, k in zip(edges[:-1], edges[1:], cnt)],
                                   hovertemplate="%{customdata}<extra></extra>", showlegend=False))
            mu, sd = float(np.mean(x)), float(np.std(x))
            gx = np.linspace(x.min(), x.max(), 200)
            fig.add_trace(go.Scatter(x=gx, y=np.exp(-0.5 * ((gx - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi)), mode="lines",
                                     line=dict(color=tok["axis"], width=1, dash="dot"), hoverinfo="skip", showlegend=False))
            fig.update_layout(**dict(_fig(tok, 200), hovermode="closest", bargap=0.04))
            fig.update_xaxes(gridcolor=tok["grid"], ticksuffix="%")
            fig.update_yaxes(gridcolor=tok["grid"], showticklabels=False)
            _chart(fig)
            K.kv_list([("Mean day", _signed_pct(float(y3s.mean()), 3)), ("Days up", _pc(float((y3s > 0).mean()))),
                       ("Best day", f"{_signed_pct(float(y3s.max()))} · {y3s.idxmax():%d %b %Y}"),
                       ("Worst day", f"{_signed_pct(float(y3s.min()))} · {y3s.idxmin():%d %b %Y}"),
                       ("Skew", f"{float(y3s.skew()):.2f}".replace("-", "−")), ("Excess kurtosis", f"{float(y3s.kurt()):.2f}".replace("-", "−"))])
    with right:
        with K.panel("risk-vol", "Realised volatility", context=f"as a yearly rate · 20 and 60 days · {span(3)}",
                     help="How widely daily returns spread over the last 20 and 60 days, at each date, as a yearly rate. The dotted line is the middle value of the 60-day line."):
            v20 = (r.rolling(20).std() * ann).iloc[-int(3 * bpy):]
            v60 = (r.rolling(60).std() * ann).iloc[-int(3 * bpy):]
            fig = go.Figure()
            for nm, s_, col, w in (("20 days", v20, "rgba(157,189,249,0.9)", 1.2), ("60 days", v60, tok["ink"], 1.4)):
                fig.add_trace(go.Scatter(x=s_.index, y=100 * s_.values, name=nm, line=dict(color=col, width=w),
                                         customdata=[f"{nm} · {d:%d %b %Y}<br>{_pc(v)}" for d, v in s_.items()], hovertemplate="%{customdata}<extra></extra>"))
            med = float(v60.median()) * 100 if v60.notna().any() else None
            if med:
                fig.add_hline(y=med, line=dict(color=tok["axis"], width=1, dash="dot"))
            fig.update_layout(**dict(_fig(tok, 240), hovermode="closest"))
            fig.update_xaxes(gridcolor=tok["grid"])
            fig.update_yaxes(gridcolor=tok["grid"], side="right", ticksuffix="%")
            _chart(fig)
        with K.panel("risk-var", "Value at risk", context=f"from daily closes over {span(3)}",
                     help="VaR, value at risk: the loss a day (or ten days) has exceeded only 5% (or 1%) of the time. ES, expected shortfall: the average loss on "
                          "those days. The ten-day figures are measured on ten-day returns, not worked out from one day."):
            c3 = c.iloc[-int(3 * bpy) - 10:]
            r10 = (c3 / c3.shift(10) - 1).dropna()
            rows = [{"Horizon": h, "VaR 95%": _pc(var(x_, 0.05), 2), "ES 95%": _pc(es(x_, 0.05), 2), "VaR 99%": _pc(var(x_, 0.01), 2),
                     "ES 99%": _pc(es(x_, 0.01), 2)} for h, x_ in (("1 day", y3s), ("10 days", r10))]
            K.table(pd.DataFrame(rows), align_left=("Horizon",))
        with K.panel("risk-corr", "Beta and correlation", context="2 years of weekly returns",
                     help=f"Against {bench_name} and the symbols you compare on the chart. Beta: how far this moves for each 1% the other moves. "
                          "Weekly returns, because markets in different time zones do not close at the same moment."):
            rows = []
            pool = ([(bench_name, bench)] if bench is not None else []) + [(k, v) for k, v in others.items() if v is not None and k != bench_name]
            for nm, odf in pool:
                if odf is None or len(odf) < 60:
                    continue
                oc = _closes(odf)
                ro = np.log(oc).diff().dropna()
                b_, c_, n_ = _beta_corr(c, oc)
                o1 = since(oc, oc.index[-1] - pd.DateOffset(years=1))
                rows.append({"Against": nm, "Beta": "—" if _na(b_) else f"{b_:.2f}", "Correlation": "—" if _na(c_) else f"{c_:.2f}",
                             "Its 1Y": "—" if o1 is None else _signed_pct(o1),
                             "Its volatility": _pc(float(ro.iloc[-int(_bpy(oc)):].std() * math.sqrt(_bpy(oc)))), "Weeks": f"{n_:,}"})
            c1 = since(c, c.index[-1] - pd.DateOffset(years=1))
            rows.insert(0, {"Against": f"{name} itself", "Beta": "1.00", "Correlation": "1.00",
                            "Its 1Y": "—" if c1 is None else _signed_pct(c1), "Its volatility": _pc(vol(y1)), "Weeks": "—"})
            K.table(pd.DataFrame(rows), align_left=("Against",), tone={"Its 1Y": _tone_sign(tok)})
    _seasonality(c, tok)


def month_in_progress(last: pd.Timestamp, now: pd.Timestamp) -> bool:
    """Whether the last close's month is still running: its return so far is not a month's."""
    return (last.year, last.month) == (now.year, now.month)


def _seasonality(c: pd.Series, tok: dict) -> None:
    m = c.resample("ME").last()
    mr = m.pct_change().dropna()
    if len(mr) < 13:
        return
    mr = mr[mr.index.year > mr.index[-1].year - 10]
    grid = pd.DataFrame({"y": mr.index.year, "m": mr.index.month, "r": mr.values}).pivot(index="y", columns="m", values="r").reindex(columns=range(1, 13))
    part = month_in_progress(c.index[-1], pd.Timestamp.now(tz="Asia/Kolkata"))
    full = grid.copy()
    if part:                                    # shown, and left out of the averages
        full.loc[mr.index[-1].year, mr.index[-1].month] = np.nan
    avg, up = full.mean(), (full > 0).sum() / full.notna().sum()
    yrs = [str(y) for y in grid.index][::-1]
    z = grid.values[::-1]
    with K.panel("risk-season", "Seasonality", context=f"monthly returns · {yrs[-1]}–{yrs[0]}" + (f" · {MONTHS[mr.index[-1].month - 1]} so far, not averaged" if part else ""),
                 help="Each month's return in %, by year, for up to ten years. The last two rows: the average, and the share of years the month closed higher. A month "
                      "still running is shown and not counted. An average of ten months at most is a description, not an edge."):
        # An HTML table, not a chart: it reads at any width (a phone scrolls it sideways with the year pinned, as every
        # table here does), its numbers stay crisp, and Paper and Slate restyle it. A cell's fill is the family's long or
        # short tone, as the tables' figures are coloured, deeper as the month's return nears the grid's 95th percentile.
        lim = float(np.nanpercentile(np.abs(z), 95)) if np.isfinite(z).any() else 0.05
        lim = lim if lim > 0 else 0.05

        def cell(v, cls=""):
            if _na(v):
                return f'<td class="{cls}">·</td>'
            share = min(abs(v) / lim, 1.0)
            col = "var(--long)" if v > 0 else "var(--short)"
            fill = f"color-mix(in srgb, {col} {round(5 + 20 * share)}%, transparent)"
            txt = "0.0" if abs(100 * v) < 0.05 else f"{100 * v:+.1f}".replace("-", "−")
            return f'<td class="{cls}" style="background:{fill}" title="{100 * v:+.2f}%">{txt}</td>'
        head = '<th class="l">Year</th>' + "".join(f"<th>{m_}</th>" for m_ in MONTHS)
        rows = [f'<tr><td class="l">{y}</td>{"".join(cell(v) for v in row)}</tr>' for y, row in zip(yrs, z)]
        rows.append('<tr class="ss-gap"><td colspan="13"></td></tr>')
        rows.append('<tr class="ss-avg"><td class="l">Average</td>' + "".join(cell(v) for v in avg.values) + "</tr>")
        rows.append('<tr class="ss-up"><td class="l">Higher</td>' + "".join(
            "<td>·</td>" if _na(v) else f'<td title="{int(round(v * full[i + 1].notna().sum()))} of {int(full[i + 1].notna().sum())} years">{100 * v:.0f}%</td>'
            for i, v in enumerate(up.values)) + "</tr>")
        st.markdown(f'<div class="t-table t-season"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>',
                    unsafe_allow_html=True)


# ═══ NEWS ═══════════════════════════════════════════════════════════════════
def _ago(ts) -> str:
    if ts is None:
        return ""
    d = pd.Timestamp.now(tz="UTC") - ts
    s = d.total_seconds()
    return f"{int(s // 60)}m ago" if s < 3600 else f"{int(s // 3600)}h ago" if s < 86400 else f"{int(s // 86400)}d ago" if s < 7 * 86400 else ts.strftime("%d %b %Y")


def earnings_dates(earnings: pd.DataFrame | None) -> tuple:
    """The next results' date and the last one's (UTC); None for one that is not known."""
    if earnings is None or earnings.empty:
        return None, None
    now = pd.Timestamp.now(tz="UTC")
    idx = [pd.Timestamp(t).tz_convert("UTC") if pd.Timestamp(t).tzinfo else pd.Timestamp(t).tz_localize("UTC") for t in earnings.index]
    return min((t for t in idx if t > now), default=None), max((t for t in idx if t <= now), default=None)


def _due(when, now) -> str:
    """How far off a date is, in calendar days in India: "today", "tomorrow", "in 29 days"."""
    ist = "Asia/Kolkata"
    d = (when.tz_convert(ist).normalize() - now.tz_convert(ist).normalize()).days
    return "today" if d <= 0 else "tomorrow" if d == 1 else f"in {d} days"


def news(items: list | None, actions: dict | None, earnings: pd.DataFrame | None, last: float, currency: str, tok: dict, name: str,
         of: str = "") -> None:
    """The headlines (of: whose they are, where not the symbol's own), and the dates a holder must know: the next earnings, the dividends and the splits."""
    _tok(tok)
    left, right = st.columns([1.6, 1], gap="small")
    with left:
        n_items = len(items or [])
        with K.panel("news", "Headlines", context=f"Yahoo Finance · on {of} · newest first" if of else "Yahoo Finance · newest first",
                     help="As Yahoo files them under this symbol, or under its company's name. The terminal does not choose or check them.", meta=f"{n_items} {'story' if n_items == 1 else 'stories'}"):
            if not items:
                K.note(f"Yahoo has no headlines for {of or name} just now.")
            else:
                html = []
                for it in items:
                    t = _html.escape(it["title"])
                    head = f'<a href="{_html.escape(it["url"])}" target="_blank" rel="noopener">{t}</a>' if it["url"] else t
                    meta = " · ".join(x for x in (_html.escape(it["publisher"] or ""), _ago(it["time"])) if x)
                    summ = f'<div class="nw-s">{_html.escape(it["summary"])}</div>' if it["summary"] else ""
                    html.append(f'<div class="nw"><div class="nw-t">{head}</div><div class="nw-m">{meta}</div>{summ}</div>')
                st.markdown(f'<div class="t-news">{"".join(html)}</div>', unsafe_allow_html=True)
    with right:
        now = pd.Timestamp.now(tz="UTC")
        nxt, prev = earnings_dates(earnings)
        dv = (actions or {}).get("dividends")
        sp = (actions or {}).get("splits")
        with K.panel("cal", "Calendar", context="what is due, and what was paid",
                     help="Results dates are Yahoo's and can move. Ex: the first day a buyer no longer gets that dividend. Yield is the last 12 months' dividends over the last price."):
            rows = [] if nxt is None and prev is None else [("Next earnings", f"{nxt:%d %b %Y} · {_due(nxt, now)}" if nxt is not None else "—"),
                    ("Last earnings", f"{prev:%d %b %Y}" if prev is not None else "—")]
            if dv is not None and len(dv):
                d_ix = pd.DatetimeIndex(dv.index)
                d_ix = d_ix.tz_convert("UTC") if d_ix.tz is not None else d_ix.tz_localize("UTC")
                ttm = float(dv[d_ix > now - pd.Timedelta(days=365)].sum())
                rows += [("Last dividend", f"{float(dv.iloc[-1]):,.2f} {currency} · ex {d_ix[-1]:%d %b %Y}"),
                         ("Dividends · 12 months", f"{ttm:,.2f} {currency}" + (f" · yield {_pc(ttm / last, 2)}" if last and ttm else ""))]
            else:
                rows.append(("Dividends", "none on record"))
            if sp is not None and len(sp):
                s_ix = pd.DatetimeIndex(sp.index)
                rows.append(("Last split", f"{float(sp.iloc[-1]):g} for 1 · {s_ix[-1]:%d %b %Y}"))
            K.kv_list(rows)
        if dv is not None and len(dv):
            with K.panel("divs", "Dividends", context="by ex-date · newest first", meta=f"latest {min(10, len(dv))} of {len(dv)}",
                         help="Each dividend against the one before it. Yahoo restates old dividends for later splits and bonus issues."):
                d = dv.iloc[::-1].iloc[:10]
                vals = d.values.astype(float)
                older = dv.iloc[::-1].iloc[1:11].values.astype(float)
                rows = [{"Ex-date": f"{pd.Timestamp(t):%d %b %Y}", "Amount": f"{v:,.2f}",
                         "Change": _signed_pct(v / o - 1, 1) if i < len(older) and o else "—"}
                        for i, (t, v, o) in enumerate(zip(d.index, vals, list(older) + [np.nan] * 10))]
                K.table(pd.DataFrame(rows), align_left=("Ex-date",), tone={"Change": _tone_sign(tok)})
        if sp is not None and len(sp):
            with K.panel("splits", "Splits and bonus issues", context="as Yahoo records them",
                         help="2 for 1: each share held became two."):
                K.table(pd.DataFrame([{"Date": f"{pd.Timestamp(t):%d %b %Y}", "Ratio": f"{float(v):g} for 1"} for t, v in sp.iloc[::-1].items()]),
                        align_left=("Date",))


# ═══ DATA ═══════════════════════════════════════════════════════════════════
def data(df: pd.DataFrame, e: dict, decimals: int, intraday: bool, name: str, interval: str, tok: dict, profile: str = "") -> None:
    """Every bar of this chart with Anumaan's own series beside it: the last 120 to read, all of them to download."""
    _tok(tok)
    s, H = e["series"], e["inputs"].H
    out = pd.DataFrame({"open": df["open"], "high": df["high"], "low": df["low"], "close": df["close"], "volume": df["volume"]})
    out["change_pct"] = 100 * df["close"].pct_change()
    out["surprise"] = s["u"]
    out["exposure_pct"] = 100 * np.asarray(s["E"], float)
    out[f"risk_pct_{H}"] = 100 * np.asarray(s["sH"], float)
    out[f"cone_low_{H}"], out[f"cone_high_{H}"] = s["lower"], s["upper"]
    out["long_stop"], out["short_stop"] = s["stopL"], s["stopS"]
    idx = df.index.tz_localize(None) if df.index.tz is not None else df.index
    out.index = idx
    out.index.name = "time"
    with K.panel("data", "Bars", context=f"{name} · the latest {min(120, len(out))} of {len(out):,} {say.bars(interval)}",
                 help=f"Prices and volume as charted, with the script's own figures on each bar. Surprise: the move over {H} bars against its forecast, 1 being one standard move. "
                      f"Exposure: the share of a full position. Risk: one standard move over {H} bars. The stops are the script's. The download has every bar, and the cone."
                      + (f" The chart's volume profile is built from {profile}." if profile else "")):
        dl = st.container(key="data_dl")
        c1, c2, _ = dl.columns([1, 1, 3], gap="small")
        stamp = pd.Timestamp.now(tz="Asia/Kolkata").strftime("%Y%m%d")
        with c1:
            # the files are written when clicked (a callable), not on every run, and no stale download is left behind a rerun
            st.download_button("Bars and Anumaan · CSV", usage.file("bars and Anumaan as CSV", lambda: out.to_csv(float_format="%.6g").encode()), f"{name}_{interval}_anumaan_{stamp}.csv",
                               "text/csv", icon=":material/download:", key="dl_all", width="stretch", on_click="ignore")
        with c2:
            st.download_button("Bars only · CSV", usage.file("bars as CSV", lambda: out[["open", "high", "low", "close", "volume"]].to_csv(float_format="%.8g").encode()),
                               f"{name}_{interval}_bars_{stamp}.csv", "text/csv", icon=":material/download:", key="dl_bars", width="stretch",
                               on_click="ignore")
        view = out.iloc[::-1].iloc[:120]
        fmt_t = "%d %b %Y %H:%M" if intraday else "%d %b %Y"
        px = lambda x: _px(x, decimals)
        tbl = pd.DataFrame({"Time": [t.strftime(fmt_t) for t in view.index], "Open": view["open"].map(px), "High": view["high"].map(px),
                            "Low": view["low"].map(px), "Close": view["close"].map(px),
                            "Change": view["change_pct"].map(lambda x: "—" if _na(x) else _sg(x, ".2f") + "%"),
                            "Volume": view["volume"].map(lambda x: "—" if _na(x) or not x else _big(x)),
                            "Surprise": view["surprise"].map(lambda x: "—" if _na(x) else _sg(x, ".2f")),
                            "Exposure": view["exposure_pct"].map(lambda x: "—" if _na(x) else f"{x:.0f}%"),
                            f"Risk, {H} bars": view[f"risk_pct_{H}"].map(lambda x: "—" if _na(x) else f"±{x:.1f}%"),
                            "Long stop": view["long_stop"].map(px), "Short stop": view["short_stop"].map(px)})
        K.table(tbl, align_left=("Time",), tone={"Change": _tone_sign(tok)})
