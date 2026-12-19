"""BIA Engine – bilingual (English default for international demos, complete Hungarian) investment intelligence dashboard.
Static, self-contained HTML generator (inline SVG charts, no network, no external assets).

Inputs (JSON, produced by other code; never modified here):
  reports/paper_summary.json      paper portfolios (nav_tail, targets, exec_map, cost_drag_pa, ...), suspended
  reports/regime.json             market regime
  reports/alternatives.json       asset-class history in HUF
  reports/research_summary.json   experiments counts, invalidated grids, frozen hash, sealed holdout
  state/<id>/{nav.csv,signals.jsonl}
  ledger/experiments.jsonl        discovery/validation metrics (matched by frozen-config hash)

CLI:  python -m v9.dashboard [--lang hu|en|bilingual] [--home DIR] [--out FILE]
API:  render(root, lang="hu")              -> single-language full HTML document (Hungarian default: Pi production)
      render_bilingual(root, default_lang="en") -> one HTML document with EN/HU panes and a language selector
"""
import argparse, csv, html, json, math, os, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote as _urlquote
from .i18n import t, DATA_EN, PORTFOLIO_EN, WATCHLIST_EN, AI_PORTFOLIO_EN

# Inline brand mark as favicon (self-contained: no /favicon.ico request, no external asset)
FAVICON = "data:image/svg+xml," + _urlquote(
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect x='1' y='1' width='30' height='30' rx='8' fill='#0C1525' stroke='#243B5E'/>"
    "<path d='M8.4 22.6V9.4h6.2c3.3 0 5.2 1.5 5.2 3.9 0 1.5-.8 2.6-2.2 3.2 1.8.5 3 1.8 3 3.5 0 2.7-2.1 4.5-5.8 4.5H8.4zm4.1-7.1h2c1.2 0 1.9-.6 1.9-1.5s-.7-1.5-1.9-1.5h-2v3zm0 5.5h2.4c1.3 0 2.1-.6 2.1-1.6s-.8-1.6-2.1-1.6h-2.4v3.2z' fill='#EEF4FF'/>"
    "<path d='M23.4 9.1 27.7 16l-4.3 6.9' fill='none' stroke='#5C9DFF' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'/></svg>",
    safe="")

VERSION = "BIA Engine"
RELEASE = Path(__file__).resolve().parents[1].name
BANNER_HU = "Csak papír-kereskedés (virtuális). Valódi megbízás nincs. A múltbeli eredmény nem garancia a jövőre."
LANGS = ("en", "hu")

# Cost scenarios (mirror of v9/costs.py; kept here so the dashboard is self-contained).
# one-way cost per trade = max(min_fee, bps*notional) + fx_bps*notional (when ccy != HUF). ASSUMPTION, not a broker price list.
COST_SCENARIOS = {
    "low":  dict(etf_us=dict(bps=3, fee=450),  etf_ucits=dict(bps=6, fee=450),   crypto=dict(bps=25, fee=0), stock_hu=dict(bps=15, fee=500), fx_bps=10),
    "mid":  dict(etf_us=dict(bps=8, fee=1500), etf_ucits=dict(bps=15, fee=1500), crypto=dict(bps=60, fee=0), stock_hu=dict(bps=35, fee=1500), fx_bps=40),
    "high": dict(etf_us=dict(bps=20, fee=3000), etf_ucits=dict(bps=35, fee=3000), crypto=dict(bps=120, fee=0), stock_hu=dict(bps=60, fee=3000), fx_bps=100),
}

# ---- localisation helpers and locale-aware formatters ---------------------------------------------
def _lang(lang):
    return lang if lang in LANGS else "hu"

def _is_missing(x):
    if x is None:
        return True
    try:
        v = float(x)
    except (TypeError, ValueError):
        return True
    return math.isnan(v) or math.isinf(v)

def fmt_num(x, decimals=0, lang="hu"):
    """Locale number: en '1,234,567.89', hu '1 234 567,89'. Missing -> localized 'no data'."""
    lang = _lang(lang)
    if _is_missing(x):
        return t("no_data", lang)
    s = f"{float(x):,.{int(decimals)}f}"
    if lang == "en":
        return s
    ip, sep, fp = s.partition(".")
    return ip.replace(",", " ") + (("," + fp) if sep else "")

def fmt_pct(x, decimals=1, lang="hu"):
    """Fraction -> localized percent. Missing -> localized 'no data'."""
    lang = _lang(lang)
    if _is_missing(x):
        return t("no_data", lang)
    return fmt_num(float(x) * 100.0, decimals, lang) + "%"

def fmt_plain_pct(x, decimals=1, lang="hu"):
    lang = _lang(lang)
    if _is_missing(x):
        return t("no_data", lang)
    return fmt_num(float(x) * 100.0, decimals, lang) + "%"

def _signed_pct(x, decimals=1, lang="hu"):
    """Signed percent with +/- (localized number formatting)."""
    lang = _lang(lang)
    if _is_missing(x):
        return f'<span class="num na">{esc(t("no_data", lang))}</span>'
    v = float(x) * 100.0
    sign = "+" if v >= 0 else "\u2212"
    cls = "pos" if v >= 0 else "neg"
    return f'<span class="num {cls}">{sign}{fmt_num(abs(v), decimals, lang)}%</span>'

def fmt_huf(x, lang="hu"):
    """HUF amount: hu '976 237 Ft', en 'HUF 976,237'. Missing -> localized 'no data'."""
    lang = _lang(lang)
    if _is_missing(x):
        return t("no_data", lang)
    n = fmt_num(round(float(x)), 0, lang)
    return (f"{n} Ft") if lang == "hu" else (f"HUF {n}")

def fmt_bn_usd(x, decimals=1, lang="hu"):
    lang = _lang(lang)
    if _is_missing(x):
        return t("no_data", lang)
    return fmt_num(float(x) / 1e9, decimals, lang) + " " + t("bn_usd_unit", lang)

_MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

def fmt_date(iso, lang="hu"):
    """YYYY-MM-DD -> en 'Dec 18, 2026', hu '2026. 12. 18.'. Unparseable input is returned unchanged."""
    lang = _lang(lang)
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", str(iso or ""))
    if not m:
        return str(iso)
    y, mo, d = m.groups()
    if lang == "hu":
        return f"{y}. {mo}. {d}."
    return f"{_MONTHS_EN[int(mo) - 1]} {int(d)}, {y}"

def fmt_datetime(ts, lang="hu"):
    """YYYY-MM-DDTHH:MM(:SS)?Z -> en 'Dec 19, 2026 07:04 UTC', hu '2026. 12. 19. 07:04 UTC'."""
    lang = _lang(lang)
    m = re.match(r"^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})", str(ts or ""))
    if not m:
        return str(ts)
    return f"{fmt_date(m.group(1), lang)} {m.group(2)}:{m.group(3)} UTC"

# ---- data localisation (optional bilingual fields + deterministic catalogue mappings) ----------------
def pick(d, key, lang, default=""):
    """Pick `<key>_<lang>` from a data dict when present (bilingual demo/export data), else `<key>`."""
    if isinstance(d, dict):
        v = d.get(f"{key}_{lang}")
        if v is not None:
            return v
        v = d.get(key)
        if v is not None:
            return v
    return default

def pick_list(d, key, lang):
    if isinstance(d, dict):
        v = d.get(f"{key}_{lang}")
        if isinstance(v, list):
            return v
        v = d.get(key)
        if isinstance(v, list):
            return [localize_text(x, lang) for x in v]
    return []

def localize_text(text, lang):
    """Map known deterministic Hungarian report values to English. Never alters free-form content or numbers."""
    s = str(text)
    if lang == "hu":
        return s
    return DATA_EN.get(s, s)

def _pf_label(pid, p, lang):
    p = p or {}
    v = p.get(f"label_{lang}")
    if v:
        return str(v)
    if lang == "en" and pid in PORTFOLIO_EN:
        return PORTFOLIO_EN[pid][0]
    return str(p.get("label", pid))

def _pf_hyp(pid, p, lang):
    p = p or {}
    v = p.get(f"hypothesis_{lang}")
    if v:
        return str(v)
    if lang == "en" and pid in PORTFOLIO_EN:
        return PORTFOLIO_EN[pid][1]
    return str(p.get("hypothesis", ""))

# ---- loaders (all robust to missing/empty files) -------------------------------------------------
def _load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def load_paper(root):
    return _load_json(os.path.join(root, "reports", "paper_summary.json"), {})

def load_regime(root):
    return _load_json(os.path.join(root, "reports", "regime.json"), {})

def load_alternatives(root):
    alt = _load_json(os.path.join(root, "reports", "alternatives.json"), [])
    return alt if isinstance(alt, list) else []

def load_research(root):
    return _load_json(os.path.join(root, "reports", "research_summary.json"), {})

def load_frozen(root):
    return _load_json(os.path.join(root, "reports", "frozen_candidates.json"), {})

def load_nav(pid, root):
    """Returns [(date_str, nav_float), ...] from state/<pid>/nav.csv."""
    try:
        p = os.path.join(root, "state", pid, "nav.csv")
        with open(p, encoding="utf-8") as f:
            rows = []
            for r in csv.reader(f):
                if len(r) < 2:
                    continue
                rows.append((r[0].strip(), float(r[1])))
        return rows[1:] if rows and rows[0][0].lower().startswith(("date", "index")) else rows
    except Exception:
        return []

def load_signals(pid, root):
    """Returns list of signal dicts from state/<pid>/signals.jsonl."""
    try:
        out = []
        with open(os.path.join(root, "state", pid, "signals.jsonl"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except Exception:
                    continue
        return out
    except Exception:
        return []

def load_ledger(root):
    """experiments.jsonl -> {hash_suffix: row}. Keeps latest non-error row per config hash (stable)."""
    try:
        out = {}
        with open(os.path.join(root, "ledger", "experiments.jsonl"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                if row.get("error"):
                    continue
                h = str(row.get("id", "")).split(":")[-1]
                out[h] = row
        return out
    except Exception:
        return {}

def frozen_hash_of(ledger, fam, params):
    import hashlib
    return hashlib.sha1(json.dumps([fam, params], sort_keys=True, default=str).encode()).hexdigest()[:12]

def ledger_row(ledger, fam, params, preferred_tag="g3_low_0.08_500000"):
    h = frozen_hash_of(ledger, fam, params)
    if h in ledger:
        return ledger[h]
    return {} if h not in ledger else ledger[h]

# ---- shared small builders -----------------------------------------------------------------------
def esc(s):
    return html.escape(str(s))

CAT_COLORS = ["#5C9DFF", "#A78BFA", "#2DD4BF", "#FBBF24", "#F472B6", "#60A5FA", "#34D399", "#FB923C"]
ASSET_COLORS = {
    "SPY": "#5C9DFF", "EFA": "#A78BFA", "EEM": "#2DD4BF", "IEF": "#FBBF24", "VNQ": "#F472B6",
    "TLT": "#818CF8", "GLD": "#FBBF24", "DBC": "#FB923C",
    "BTC-USD": "#F59E0B", "ETH-USD": "#8B5CF6", "SOL-USD": "#22D3EE",
    "VWCE.DE": "#5C9DFF", "VRT": "#FB923C", "ETN": "#34D399", "VST": "#A78BFA",
}
CASH_COLOR = "#64748B"

def asset_color(a):
    return ASSET_COLORS.get(a, "#6B7782")

def role_badge(role, lang="hu"):
    r = t("role_challenger" if role == "challenger" else "role_benchmark", lang)
    return f'<span class="badge role-{esc(role)}">{esc(r)}</span>'

def evidence_badge(sharpe, cagr, cash, world_sharpe, world_cagr, lang="hu"):
    """Evidence tier for challengers vs B_cash_HUF and B_world_eq_proxy (scenario low, capital 500000)."""
    if _is_missing(sharpe) or _is_missing(cagr):
        return (f'<span class="badge ev-na">{esc(t("badge_na", lang))}</span>', t("ev_t_na", lang))
    cc = cash.get("cagr") if isinstance(cash, dict) else None
    ws = world_sharpe, world_cagr
    if cagr >= (world_cagr or 0) and sharpe >= (ws[0] or 0):
        return (f'<span class="badge ev-strong">{esc(t("badge_strong", lang))}</span>', t("ev_t_strong", lang))
    if (not _is_missing(cc) and cagr > cc) and sharpe > 0:
        return (f'<span class="badge ev-mid">{esc(t("badge_mid", lang))}</span>', t("ev_t_mid", lang))
    return (f'<span class="badge ev-weak">{esc(t("badge_weak", lang))}</span>', t("ev_t_weak", lang))

def _fmt_target_table(targets, cash, lang="hu"):
    """targets dict + cash -> ordered [(name, weight)]."""
    items = [(k, float(v)) for k, v in (targets or {}).items() if abs(float(v)) > 1e-9]
    items.sort(key=lambda kv: -kv[1])
    if cash and float(cash) > 1e-9:
        items.append((t("cash_label", lang), float(cash)))
    return items

def alloc_bar(items, lang="hu"):
    if not items:
        return f'<div class="alloc-empty">{esc(t("no_data", lang))}</div>'
    segs = []
    for name, w in items:
        pct = max(0.0, float(w)) * 100.0
        style = f"background:{asset_color(name)}; "
        title = f"{esc(name)} {esc(fmt_num(pct, 1, lang))}%"
        segs.append(f'<span class="seg" style="{style}width:{pct:.2f}%" title="{title}"></span>')
    out = f'<div class="alloc" role="img" aria-label="{esc(t("alloc_aria", lang))}' + ", ".join(
        f"{esc(name)} {esc(fmt_pct(w, 1, lang))}" for name, w in items) + '"><div class="bar" style="display:flex;gap:2px">' + " ".join(segs) + "</div>"
    legend = '<div class="alloc-key">' + " ".join(
        f'<span class="kitem"><span class="sw" style="background:{asset_color(name)}"></span>{esc(name)} {esc(fmt_pct(w, 1, lang))}</span>'
        for name, w in items) + "</div></div>"
    return out + legend

# ---- SVG line chart (NAV indexed to 100) ----------------------------------------------------------
def _nice_range(lo, hi, n=5):
    if hi - lo < 1e-9:
        lo, hi = lo - 0.5, hi + 0.5
    span = hi - lo
    step = span / n
    if step <= 0:
        step = 1.0
    mag = 10.0 ** math.floor(math.log10(step))
    for m in (1, 2, 2.5, 5, 10):
        if step <= m * mag:
            step = m * mag
            break
    lo_t = math.floor(lo / step) * step
    hi_t = math.ceil(hi / step) * step
    if hi_t - lo_t < 1e-9:
        hi_t = lo_t + step
    return lo_t, hi_t, step

def nav_series(root):
    """[(pid, label, role, dates, vals_indexed)] built from state/<pid>/nav.csv, falling back to paper_summary.nav_tail."""
    out = []
    paper = load_paper(root)
    pf = paper.get("portfolios", {}) or {}
    for pid, p in pf.items():
        nav = load_nav(pid, root)
        if not nav:
            nav = [(d, v) for d, v in p.get("nav_tail", []) or []]
        if not nav:
            continue
        base = nav[0][1]
        if not base:
            continue
        out.append({"id": pid, "label": p.get("label", pid), "role": p.get("role", ""),
                    "dates": [d for d, _ in nav], "ys": [v / base * 100.0 for _, v in nav]})
    return out

def build_nav_svg(series, lang="hu"):
    if not series:
        return (f'<svg viewBox="0 0 920 400" role="img" aria-label="{esc(t("svg_empty_aria", lang))}">'
                f'<title>{esc(t("svg_empty_title", lang))}</title>'
                f'<text x="460" y="200" text-anchor="middle" font-size="16" fill="var(--muted)">{esc(t("no_data", lang))}</text></svg>')
    allv = [v for s in series for v in s["ys"]]
    lo, hi = min(allv), max(allv)
    lo, hi, step = _nice_range(lo, hi, 5)
    W, H, ml, mr, mt, mb = 920, 400, 56, 66, 18, 40
    iw, ih = W - ml - mr, H - mt - mb

    def X(i, n): return ml + (iw * i / max(1, n - 1))
    def Y(v): return mt + ih * (1 - (v - lo) / (hi - lo))

    ticks = []
    tt = lo
    while tt <= hi + step / 2:
        ticks.append(tt)
        tt += step
    grid = "".join(
        f'<line x1="{ml}" y1="{Y(x):.1f}" x2="{W - mr}" y2="{Y(x):.1f}" stroke="var(--chart-grid)" stroke-width="1"/>'
        f'<text x="{ml - 6}" y="{Y(x) + 4}" text-anchor="end" font-size="11" fill="var(--muted)">{esc(fmt_num(x, 1, lang))}</text>'
        for x in ticks)
    xlbl0, xlbl1 = "", ""
    for s in series:
        if s["dates"]:
            xlbl0 = str(s["dates"][0])
            xlbl1 = str(s["dates"][-1])
            break
    paths = []
    for s in series:
        n = len(s["ys"])
        pts = "".join(f"{X(i, n):.1f},{Y(v):.1f} " for i, v in enumerate(s["ys"]))
        dash = ' stroke-dasharray="6 4"' if s["role"] == "benchmark" else ""
        paths.append(f'<polyline points="{pts.strip()}" fill="none" stroke="{asset_color(s["id"])}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"{dash}/>')
    dots = ""
    ends = sorted(set(round(v, 5) for s in series for v in (s["ys"][-1],)) if series else [])
    if len(ends) and (max(ends) - min(ends)) > (hi - lo) * 0.15:
        dots = "".join(f'<circle cx="{X(len(s["ys"]) - 1, len(s["ys"])):.1f}" cy="{Y(s["ys"][-1]):.1f}" r="4" fill="{asset_color(s["id"])}" stroke="var(--surface)" stroke-width="2"/>' for s in series)
    svg = (
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(t("svg_aria_main", lang))}">'
        f'<title>{esc(t("svg_title_main", lang))}</title>'
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="var(--surface)"/>'
        f'<text x="{ml}" y="{mt - 6}" font-size="13" fill="var(--text)">{esc(t("svg_axis_label", lang))}</text>'
        f'{grid}<text x="{ml}" y="{H - 12}" font-size="11" fill="var(--muted)">{esc(fmt_date(xlbl0, lang) if re.match(r"^\\d{4}-\\d{2}-\\d{2}$", str(xlbl0)) else xlbl0)}</text>'
        f'<text x="{W - mr}" y="{H - 12}" text-anchor="end" font-size="11" fill="var(--muted)">{esc(fmt_date(xlbl1, lang) if re.match(r"^\\d{4}-\\d{2}-\\d{2}$", str(xlbl1)) else xlbl1)}</text>'
        + "".join(paths) + dots + "</svg>")
    return svg

# ---- section builders -----------------------------------------------------------------------------
def sec_header(sid, title, intro=None):
    head = f'<h2 id="{sid}">{esc(title)}</h2>'
    if intro:
        head += f'<p class="lead">{intro}</p>'
    return head

def _tbl(cls, head, rows):
    return (f'<div class="tbl-scroll" tabindex="0"><table class="{cls}"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) +
            "</tr></thead><tbody>" + "".join(f"<tr>{''.join(f'<td>{c}</td>' for c in r)}</tr>" for r in rows) + "</tbody></table></div>")

def _na(lang):
    return f'<p class="na-block">{esc(t("no_data", lang))}</p>'

def section_regime(reg, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "re"
    if not reg:
        return sec_header(sid, t("re_title", lang)) + _na(lang)
    label = localize_text(reg.get("label", t("no_data", lang)), lang)
    rule = localize_text(reg.get("label_rule", t("no_data", lang)), lang)
    vix = reg.get("vix")
    pct = reg.get("vix_1y_percentile")
    items = []
    spy_ok = reg.get("spy_above_sma200")
    spy_p = reg.get("spy_vs_sma200_pct")
    items.append(f'<span class="chip"><b>SPY / SMA200</b> {esc(t("re_above" if spy_ok else "re_below", lang))} ({esc(fmt_pct(spy_p, 1, lang))})</span>')
    items.append(f'<span class="chip"><b>{esc(t("re_vix", lang))}</b> {esc(fmt_num(vix, 1, lang))} ({esc(t("re_vix_pct", lang).format(pct=fmt_pct(pct, 0, lang)))})</span>')
    items.append(f'<span class="chip"><b>{esc(t("re_curve", lang))}</b> {esc(t("re_curve_val", lang).format(pp=fmt_num(reg.get("us_curve_10y_3m"), 2, lang), y=fmt_num(reg.get("us10y"), 2, lang)))}</span>')
    btc_ok = reg.get("btc_above_sma200")
    btc_p = reg.get("btc_vs_sma200_pct")
    items.append(f'<span class="chip"><b>{esc(t("re_btc_trend", lang))}</b> {esc(t("re_btc_above" if btc_ok else "re_btc_below", lang))} ({esc(fmt_pct(btc_p, 1, lang))})</span>')
    items.append(f'<span class="chip"><b>{esc(t("re_usdhuf", lang))}</b> {esc(fmt_num(reg.get("usdhuf"), 2, lang))} ({esc(t("re_usdhuf_3m", lang).format(x=fmt_pct(reg.get("usdhuf_3m_change"), 1, lang)))})</span>')
    items.append(f'<span class="chip"><b>{esc(t("re_huf_rate", lang))}</b> {esc(fmt_num(reg.get("huf_3m_interbank_pct"), 2, lang))}%</span>')
    out = sec_header(sid, t("re_title", lang), esc(t("re_lead_prefix", lang) + rule))
    out += f'<div class="regime-label"><span class="badge regime">{esc(label)}</span><span class="regime-note">{esc(t("re_note", lang))}</span></div>'
    out += '<div class="chips">' + "".join(items) + "</div>"
    return out

def section_ranklist(paper, research, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "ranglista"
    portfolios = paper.get("portfolios", {}) or {}
    ho = research.get("holdout", {}) or {}
    rows = []
    for pid in sorted(portfolios, key=lambda p: (-(portfolios[p].get("ret_since_start") or 0), p)):
        p = portfolios[pid]
        label = _pf_label(pid, p, lang)
        ev = ""
        if p.get("role") == "challenger":
            low = ho.get(f"{pid}|low|500000", {})
            cash = ho.get("B_cash_HUF|low|500000", {})
            world = ho.get("B_world_eq_proxy|low|500000", {})
            b, title = evidence_badge(low.get("sharpe"), low.get("cagr"), cash, world.get("sharpe"), world.get("cagr"), lang)
            ev = f'<span class="ev" title="{esc(title)}">{b}</span>'
        cell = role_badge(p.get("role"), lang) + f' <span class="pflabel">{esc(label)}</span> <span class="pmut pid">{esc(pid)}</span><div class="pmut">{esc(_pf_hyp(pid, p, lang))}</div>'
        rows.append([
            cell,
            f'<span class="num">{esc(fmt_huf(p.get("nav"), lang))}</span>',
            _signed_pct(p.get("ret_since_start"), 1, lang),
            _signed_pct(p.get("maxdd"), 1, lang),
            f'<span class="num">{esc(fmt_pct(p.get("cost_drag_pa"), 1, lang))}</span>',
            f'<span class="num">{esc(fmt_pct(p.get("turnover_pa"), 0, lang))}</span>',
            f'<span class="num">{esc(fmt_num(p.get("days"), 0, lang))}</span>',
            ev,
        ])
    if not rows:
        return sec_header(sid, t("rank_title", lang)) + _na(lang)
    legend = f'<p class="legend-note">{t("rank_legend_html", lang)}</p>'
    out = sec_header(sid, t("rank_title", lang), esc(t("rank_lead", lang)))
    out += legend
    head = [t("th_portfolio", lang), t("th_nav_huf", lang), t("th_ret_since", lang), t("th_maxdd", lang),
            t("th_cost_drag", lang), t("th_turnover", lang), t("th_days", lang), t("th_evidence", lang)]
    out += _tbl("rank", head, rows)
    return out

def section_mini(sid, title, series, note=None, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + sid
    out = sec_header(sid, title, note)
    out += build_nav_svg(series, lang)
    if note is None and series:
        days = max(len(s["ys"]) for s in series)
        if days < 60:
            out += f'<p class="warn-note">{esc(t("nav_chart_short_warn", lang).format(days=fmt_num(days, 0, lang)))}</p>'
    if not series:
        out += _na(lang)
    return out

def section_history(paper, research, root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "tortenet"
    portfolios = paper.get("portfolios", {}) or {}
    ho = research.get("holdout", {}) or {}
    fam_params = {}
    for lk, src in (("frozen_candidates.json", load_frozen(root)),):
        for pid, (fam, params) in ((src or {}).get("candidates", {}) or {}).items():
            fam_params[pid] = (fam, params)
    ledger = load_ledger(root)
    rows = []
    for pid in sorted(portfolios):
        p = portfolios[pid]
        fam, params = fam_params.get(pid, (None, None))
        lr = ledger_row(ledger, fam, params) if fam else {}
        lo = ho.get(f"{pid}|low|500000", {})
        mid = ho.get(f"{pid}|mid|500000", {})
        lo2 = ho.get(f"{pid}|low|2000000", {})
        rows.append([
            f'<span class="pflabel">{esc(_pf_label(pid, p, lang))}</span> <span class="pmut pid">{esc(pid)}</span>{role_badge(p.get("role"), lang)}',
            esc(fmt_pct(lr.get("discovery_cagr"), 1, lang)), esc(fmt_num(lr.get("discovery_sharpe"), 2, lang)),
            esc(fmt_pct(lr.get("validation_cagr"), 1, lang)), esc(fmt_num(lr.get("validation_sharpe"), 2, lang)),
            esc(fmt_pct(lo.get("cagr"), 1, lang)), esc(fmt_num(lo.get("sharpe"), 2, lang)), esc(fmt_pct(lo.get("maxdd"), 1, lang)),
            esc(fmt_huf(lo.get("final_huf"), lang)), esc(fmt_huf(lo.get("final_huf_with_50k_monthly"), lang)),
            esc(fmt_pct(mid.get("cagr"), 1, lang)), esc(fmt_huf(mid.get("final_huf"), lang)), esc(fmt_huf(lo2.get("final_huf"), lang)),
            _signed_pct(p.get("ret_since_start"), 1, lang),
        ])
    head = [t("th_portfolio", lang), t("th_discovery_cagr", lang), t("th_discovery_sharpe", lang), t("th_validation_cagr", lang),
            t("th_validation_sharpe", lang), t("th_holdout_cagr", lang), t("th_holdout_sharpe", lang), t("th_holdout_maxdd", lang),
            t("th_holdout_final", lang), t("th_holdout_plus", lang), t("th_holdout_mid", lang), t("th_holdout_2m", lang),
            t("th_paper_forward", lang)]
    if not rows:
        return sec_header(sid, t("hist_title", lang)) + _na(lang)
    out = sec_header(sid, t("hist_title", lang), esc(t("hist_note", lang)))
    out += _tbl("hist", head, rows)
    return out

def section_alloc(paper, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "allokacio"
    portfolios = paper.get("portfolios", {}) or {}
    cust = []
    for pid in sorted(portfolios):
        p = portfolios[pid]
        targets = p.get("current_targets", {}) or {}
        cash = p.get("cash_weight")
        items = _fmt_target_table(targets, cash, lang)
        execs = []
        for proxy, mapping in (p.get("exec_map", {}) or {}).items():
            instr = mapping[0] if isinstance(mapping, (list, tuple)) and len(mapping) > 0 else mapping
            tier = mapping[1] if isinstance(mapping, (list, tuple)) and len(mapping) > 1 else None
            flag = ""
            if isinstance(tier, str) and tier.startswith("approx"):
                flag = f' <span class="flag">{esc(t("alloc_approx", lang))}</span>'
            execs.append(f'<span class="flag-line">{esc(proxy)} \u2192 {esc(instr)}{flag}</span>')
        cust.append((pid, _pf_label(pid, p, lang), items, execs, p.get("last_decision", t("no_data", lang))))
    if not cust:
        return sec_header(sid, t("alloc_title", lang)) + _na(lang)
    out = sec_header(sid, t("alloc_title", lang), esc(t("alloc_lead", lang)))
    for pid, label, items, execs, dec in cust:
        bar = alloc_bar(items, lang)
        ex = " ".join(execs) if execs else "" 
        dec_disp = fmt_date(dec, lang) if re.match(r"^\d{4}-\d{2}-\d{2}$", str(dec)) else dec
        out += f'<div class="allocrow"><div class="alloclab"><span class="pflabel">{esc(label)}</span><span class="pmut">{esc(t("alloc_decision", lang).format(dec=dec_disp))}</span></div>{bar}{ex}</div>'
    return out

def section_signal(paper, root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "jel"
    portfolios = paper.get("portfolios", {}) or {}
    if not portfolios:
        return sec_header(sid, t("sig_title", lang)) + _na(lang)
    out = sec_header(sid, t("sig_title", lang), esc(t("sig_lead", lang)))
    for pid in sorted(portfolios):
        p = portfolios[pid]
        sigs = load_signals(pid, root)
        if not sigs:
            out += f'<div class="sigcard"><span class="pflabel">{esc(_pf_label(pid, p, lang))}</span>{_na(lang)}</div>'
            continue
        s = sigs[-1]
        rule = pick(s, "rule", lang, "") or pick(s, "rule_text", lang, "") or t("no_data", lang)
        frows = []
        for a, f in (s.get("features") or {}).items():
            ok = t("yes", lang) if f.get("above_sma200") else (t("no", lang) if "above_sma200" in f else t("no_data", lang))
            frows.append([esc(a), esc(fmt_pct(f.get("ret_126d"), 1, lang)), esc(fmt_pct(f.get("ret_252d"), 1, lang)), esc(ok), esc(fmt_pct(f.get("vol_60d_ann"), 1, lang)), esc(fmt_pct((s.get("targets") or {}).get(a), 1, lang))])
        feats = ""
        if frows:
            feats = _tbl("feat", [t("th_asset", lang), t("th_ret126", lang), t("th_ret252", lang), t("th_above_sma", lang), t("th_vol60", lang), t("th_target", lang)], frows)
        dday = s.get("decision_date", t("no_data", lang))
        dday_disp = fmt_date(dday, lang) if re.match(r"^\d{4}-\d{2}-\d{2}$", str(dday)) else dday
        out += (f'<div class="sigcard"><div class="alloclab"><span class="pflabel">{esc(_pf_label(pid, p, lang))}</span>'
                f'<span class="pmut">{esc(t("sig_decision_day", lang).format(d=dday_disp))}</span></div>'
                f'<div class="rule">{esc(rule)}</div>{feats}</div>')
    return out

def section_costs(paper, research, root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "koltseg"
    portfolios = paper.get("portfolios", {}) or {}
    ho = research.get("holdout", {}) or {}
    srows = []
    for name, sc in COST_SCENARIOS.items():
        detail = t("cost_scenario_detail", lang).format(
            ucits_bps=fmt_num(sc["etf_ucits"]["bps"], 0, lang), fee=fmt_num(sc["etf_ucits"]["fee"], 0, lang),
            crypto_bps=fmt_num(sc["crypto"]["bps"], 0, lang), fx_bps=fmt_num(sc["fx_bps"], 0, lang))
        srows.append([esc(t(f"cost_{name}", lang)), esc(detail)])
    model = _tbl("cost", [t("th_scenario", lang), t("th_cost_model", lang)], srows)
    drow = []
    seen = set()
    for pid in sorted(portfolios):
        if pid in seen:
            continue
        seen.add(pid)
        lo = ho.get(f"{pid}|low|500000", {})
        mid = ho.get(f"{pid}|mid|500000", {})
        drow.append([f'<span class="pflabel">{esc(_pf_label(pid, portfolios[pid], lang))}</span>',
                     esc(fmt_pct(lo.get("cagr"), 1, lang)), esc(fmt_pct(mid.get("cagr"), 1, lang)),
                     esc(fmt_huf(lo.get("final_huf"), lang)), esc(fmt_huf(mid.get("final_huf"), lang))])
    if not drow:
        nd = esc(t("no_data", lang))
        drow.append([nd, nd, nd, nd, nd])
    deg = _tbl("cost", [t("th_portfolio", lang), t("th_holdout_cagr_low", lang), t("th_holdout_cagr_mid", lang), t("th_final_low", lang), t("th_final_mid", lang)], drow)
    per = []
    for pid in sorted(portfolios):
        p = portfolios[pid]
        per.append([f'<span class="pflabel">{esc(_pf_label(pid, p, lang))}</span>', esc(fmt_pct(p.get("cost_drag_pa"), 1, lang)), esc(fmt_pct(p.get("turnover_pa"), 0, lang))])
    if not per:
        nd = esc(t("no_data", lang))
        per.append([nd, nd, nd])
    per_t = _tbl("cost", [t("th_portfolio", lang), t("th_cost_drag_paper", lang), t("th_turnover", lang)], per)
    out = sec_header(sid, t("cost_title", lang), t("cost_lead", lang))
    out += model + f"<h3>{esc(t('cost_h3_per', lang))}</h3>" + per_t + f"<h3>{esc(t('cost_h3_deg', lang))}</h3>" + deg
    return out

def section_alternatives(alt, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "alternativak"
    rows = []
    for r in alt:
        rows.append([esc(localize_text(pick(r, "name", lang, t("no_data", lang)), lang)), esc(fmt_pct(r.get("cagr"), 1, lang)), esc(fmt_pct(r.get("vol"), 1, lang)),
                    esc(fmt_pct(r.get("maxdd"), 1, lang)), esc(fmt_num(r.get("sharpe"), 2, lang)),
                    esc(fmt_huf(r.get("final_500k"), lang)), esc(fmt_huf(r.get("final_500k_plus_50k_month"), lang)),
                    esc(str(r.get("start", ""))) + "…" + esc(str(r.get("end", "")))])
    if not rows:
        rows.append([esc(t("no_data", lang))] * 8)
    out = sec_header(sid, t("alt_title", lang), t("alt_lead", lang))
    out += _tbl("alt", [t("th_alternative", lang), t("th_cagr", lang), t("th_vol", lang), t("th_maxdd", lang), t("th_sharpe", lang),
                        t("th_final_500", lang), t("th_final_plus", lang), t("th_period", lang)], rows)
    return out

PLAN_ROWS = [("plan_r1", .70), ("plan_r2", .15), ("plan_r3", .05), ("plan_r4", .10)]
PLAN_AMOUNTS = (100_000, 125_000, 150_000)
TAX_ROWS = [("plan_tax_r1", 4.4, 0.66, 1.22), ("plan_tax_r2", 7.7, 1.15, 2.14), ("plan_tax_r3", 41.6, 6.2, 11.6), ("plan_tax_r4", 60.5, 9.1, 16.9)]

def section_overview(root, paper, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "attekintes"
    c = _load_json(os.path.join(root, "state", "contributions.json"), {}) or {}
    dep = sum(x.get("amount", 0) for x in c.get("deposits", []))
    pf = paper.get("portfolios", {}) or {}
    mx = max([p.get("days", 0) for p in pf.values()] or [0])
    wl = (_load_json(os.path.join(root, "reports", "watchlist.json"), {}) or {}).get("items", {}) or {}
    best = t("ov_a4_warmup", lang).format(days=fmt_num(mx, 0, lang))
    if mx >= 30:
        pr = [(k, p) for k, p in pf.items() if p.get("role") != "benchmark"]
        k, p = max(pr, key=lambda kp: kp[1].get("ret_since_start", -9))
        best = t("ov_a4_best", lang).format(pid=k, ret=fmt_pct(p.get("ret_since_start"), 1, lang), days=fmt_num(p.get("days"), 0, lang))
    try:
        risk = "; ".join(f"{k}: {localize_text(pick(v, 'status', lang, t('no_data', lang)), lang)}" for k, v in wl.items() if k != "VWCE") or t("no_data", lang)
    except Exception:
        risk = t("no_data", lang)
    ai_doc = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}
    ai_pf = ai_doc.get("portfolios", {}) or {}
    all_pf = list(pf.values()) + list(ai_pf.values())
    total_nav = sum(float(p.get("nav") or 0) for p in all_pf)
    total_cap = sum(float(p.get("capital") or 0) for p in all_pf)
    pnl = total_nav - total_cap
    n_all = len(all_pf) or len(pf)
    models = len([p for p in ai_pf.values() if not str(p.get("model", "")).lower().startswith("committee")])
    pending_ai = sum(1 for p in ai_pf.values() if p.get("pending_decision_data_asof"))
    lr = _load_json(os.path.join(root, "reports", "last_run.json"), {}) or {}
    if lr and lr.get("ok") is True:
        issues = []
        if lr.get("macro_stale_series"): issues.append("macro stale")
        if lr.get("macro_fallback_series"): issues.append("fallback")
        if lr.get("degraded") and not issues: issues.append(t("kpi_degraded_flag", lang))
        if issues:
            sys_val, sys_sub = t("kpi_sys_degraded", lang), t("kpi_system_degraded", lang).format(issues=", ".join(issues))
        else:
            sys_val, sys_sub = t("kpi_sys_ok", lang), t("kpi_system_ok", lang).format(date=fmt_date(paper.get("data_asof"), lang))
    elif lr:
        sys_val, sys_sub = t("kpi_sys_down", lang), t("kpi_system_fail", lang)
    else:
        sys_val, sys_sub = t("kpi_sys_down", lang), t("kpi_system_fail", lang)
    pnl_cls = "pos" if pnl > 0 else ("neg" if pnl < 0 else "")
    ai_sub = t("kpi_ai_sub", lang).format(models=fmt_num(models, 0, lang), n=fmt_num(len(ai_pf), 0, lang)) if ai_pf else t("no_data", lang)
    if ai_pf:
        ai_sub += " · " + (t("kpi_ai_pending", lang).format(n=fmt_num(pending_ai, 0, lang)) if pending_ai else t("kpi_ai_none", lang))
    kpis = [
        (t("kpi_total_nav", lang), esc(fmt_huf(total_nav, lang)), t("kpi_total_nav_sub", lang).format(n=fmt_num(n_all, 0, lang), capital=fmt_huf(total_cap, lang)), ""),
        (t("kpi_pnl", lang), esc(("+" if pnl > 0 else "") + fmt_huf(pnl, lang)), t("kpi_pnl_sub", lang), pnl_cls),
        (t("kpi_ai", lang), esc(fmt_num(len(ai_pf), 0, lang)), esc(ai_sub), ""),
        (t("kpi_system", lang), esc(sys_val), esc(sys_sub), "pos" if sys_val == t("kpi_sys_ok", lang) else ("neg" if sys_val == t("kpi_sys_down", lang) else "")),
    ]
    kpi_html = f'<div class="kpi-grid" role="group" aria-label="{esc(t("kpi_aria", lang))}">' + "".join(
        f'<div class="kpi"><div class="kpi-label">{esc(lbl)}</div><div class="kpi-value {cls}">{val}</div><div class="kpi-sub">{sub}</div></div>' for lbl, val, sub, cls in kpis) + "</div>"
    rows = [[esc(t("ov_q1", lang)), esc(fmt_huf(dep, lang)) if dep else esc(t("ov_a1_none", lang))],
            [esc(t("ov_q2", lang)), esc(t("ov_a2", lang))],
            [esc(t("ov_q3", lang)), esc(t("ov_a3", lang))],
            [esc(t("ov_q4", lang)), esc(best)],
            [esc(t("ov_q5", lang)), esc(risk)],
            [esc(t("ov_q6", lang)), esc(t("ov_a6", lang))],
            [esc(t("ov_q7", lang)), esc(t("ov_a7", lang))],
            [esc(t("ov_q8", lang)), esc(t("ov_a8", lang))]]
    return (sec_header(sid, t("ov_title", lang), esc(t("ov_lead", lang))) + kpi_html
            + f"<h3>{esc(t('ov_h3_questions', lang))}</h3>" + _tbl("alt qa", [t("th_question", lang), t("th_answer", lang)], rows))

def section_watchlist(root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "figyelo"
    w = _load_json(os.path.join(root, "reports", "watchlist.json"), {}) or {}
    out = sec_header(sid, t("wl_title", lang), t("wl_lead", lang))
    items = w.get("items", {}) or {}
    if not items:
        return out + _na(lang)

    def wl_base(k, v, field, default=""):
        """Return (bilingual override if present, else mapped known catalogue, else base/localized data)."""
        if isinstance(v, dict) and f"{field}_{lang}" in v:
            return v[f"{field}_{lang}"]
        if lang == "en" and k in WATCHLIST_EN and field in WATCHLIST_EN[k]:
            return WATCHLIST_EN[k][field]
        return localize_text((v or {}).get(field, default), lang)

    def wl_name(k, v):
        return wl_base(k, v, "name", k)

    rows = []
    for k, v in items.items():
        pm = v.get("price_metrics", {}) or {}
        last = str(pm.get("last_date", t("no_data", lang)))
        if pm.get("stale"):
            last += f" {t('wl_stale', lang)}"
        st_list = pick_list(v, "status_reasons", lang)
        st_txt = localize_text(pick(v, "status", lang, t("no_data", lang)), lang) + (" – " + "; ".join(str(x) for x in st_list) if st_list else "")
        price_txt = t("no_data", lang) if pm.get("price") is None else f"{fmt_num(pm.get('price'), 2, lang)} {v.get('ccy', '')}"
        rows.append([esc(k), esc(price_txt), _signed_pct(pm.get("ret_1d"), 1, lang), _signed_pct(pm.get("ret_1m"), 1, lang), _signed_pct(pm.get("ret_3m"), 1, lang),
                     _signed_pct(pm.get("ret_12m_huf"), 1, lang), esc(fmt_pct(pm.get("dd_from_52w_high"), 1, lang)), esc(fmt_pct(pm.get("vol_60d"), 1, lang)), esc(last), '<div class="wrap">' + esc(st_txt) + "</div>"])
    out += _tbl("alt", [t("th_asset", lang), t("th_price", lang), t("th_1d", lang), t("th_1m", lang), t("th_3m", lang), t("th_12m_huf", lang),
                        t("th_dd52", lang), t("th_vol60_wl", lang), t("th_last_data", lang), t("th_status", lang)], rows)
    frows = []
    for k, v in items.items():
        f = v.get("fundamentals") or {}; va = v.get("valuation") or {}
        if not f.get("available"):
            continue
        frows.append([esc(k), esc(str(f.get("fiscal_year_end"))), esc(str(f.get("filed"))), esc(fmt_bn_usd(f.get("revenue"), 1, lang)), _signed_pct(f.get("revenue_growth"), 1, lang), esc(fmt_pct(f.get("op_margin"), 1, lang)),
                      esc(fmt_bn_usd(f.get("fcf"), 2, lang) if f.get("fcf") is not None else t("no_data", lang)),
                      esc(fmt_bn_usd(va.get("net_debt"), 1, lang) if va.get("net_debt") is not None else t("no_data", lang)),
                      esc(fmt_num(va.get("pe"), 0, lang)), esc(fmt_num(va.get("p_fcf"), 0, lang)), esc(fmt_num(va.get("p_sales"), 1, lang)), esc(fmt_bn_usd(va.get("market_cap_usd"), 0, lang))])
    th = w.get("thresholds", {}) or {}
    out += (f"<h3>{esc(t('wl_h3_fund', lang))}</h3>" + _tbl("alt", [t("th_company", lang), t("th_fy_end", lang), t("th_filed", lang), t("th_revenue", lang),
                                                                    t("th_rev_growth", lang), t("th_op_margin", lang), t("th_fcf", lang), t("th_net_debt", lang),
                                                                    t("th_pe", lang), t("th_pfcf", lang), t("th_ps", lang), t("th_mcap", lang)], frows)
            + f'<p class="lead">{t("wl_val_note", lang).format(pe=esc(fmt_num(th.get("P_E"), 0, lang)), pfcf=esc(fmt_num(th.get("P_FCF"), 0, lang)))}</p>')
    for k, v in items.items():
        if v.get("kind") == "etf":
            note = wl_base(k, v, "note", "")
            out += f"<h3>{esc(k)} – {esc(wl_name(k, v))}</h3><p>ISIN: <b>{esc(v.get('isin', ''))}</b> · {esc(v.get('listing', ''))} · {esc(note)}</p>"
            continue
        if v.get("kind") == "private":
            st_reasons = pick_list(v, "status_reasons", lang)
            out += (f"<h3>{esc(k)} – {esc(wl_name(k, v))}</h3><p><b>{esc(t('wl_status', lang))}</b> {esc(wl_base(k, v, 'status', t('no_data', lang)))} – {esc('; '.join(str(x) for x in st_reasons))}</p>"
                    + (f"<p><b>{esc(t('wl_theme', lang))}</b> {esc(wl_base(k, v, 'theme', ''))}</p>" if v.get("theme") else "")
                    + f"<p>{esc(wl_base(k, v, 'note', ''))}</p>")
            continue
        sec = v.get("sec", {}) or {}; ov = v.get("vwce_overlap_est") or {}
        facts = pick_list(sec, "facts", lang)
        risks = pick_list(sec, "risks", lang)
        st_reasons = pick_list(v, "status_reasons", lang)
        out += (f"<h3>{esc(k)} – {esc(wl_name(k, v))}</h3><p><b>{esc(t('wl_theme', lang))}</b> {esc(wl_base(k, v, 'theme', ''))}</p>"
                f"<p><b>{esc(t('wl_status', lang))}</b> {esc(wl_base(k, v, 'status', ''))} – {esc('; '.join(str(x) for x in st_reasons))}</p>"
                "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in facts) + "</ul>"
                f"<p><b>{esc(t('wl_risks', lang))}</b> {esc('; '.join(str(x) for x in risks))}</p>"
                + t("wl_source", lang).format(url=esc(str(sec.get("url", "")).replace("https://", "")))
                + (f"<p>{t('wl_overlap', lang).format(pct=esc(fmt_num(pick(ov, 'approx_weight_pct', lang), 2, lang)), assumption=esc(localize_text(pick(ov, 'assumption', lang), lang)))}</p>" if ov else ""))
    out += f"<h3>{esc(t('wl_rel_h3', lang))}</h3><p>{t('wl_rel_html', lang)}</p>"
    return out

_MACRO_SRC = {"live": "macro_src_live", "cache-fresh": "macro_src_cache_fresh", "cache-stale": "macro_src_cache_stale", "blocked": "macro_src_blocked",
              "treasury-live": "macro_src_treasury_live", "treasury-cache-fresh": "macro_src_treasury_fresh"}

def _macro_cell(root, lang="hu"):
    ms = (_load_json(os.path.join(root, "reports", "macro_data_status.json"), {}) or {}).get("series", {}) or {}
    if not ms:
        return esc(t("no_data", lang))
    out = []
    for k, v in ms.items():
        srckey = _MACRO_SRC.get(v.get("source"))
        src = t(srckey, lang) if srckey else str(v.get("source"))
        out.append(esc(t("macro_line", lang).format(key=k, src=src, age=fmt_num(v.get("cache_age_days"), 1, lang), last=v.get("last_observation"))))
    return "<br>".join(out)

_PC_OUTCOMES = {"ok": "pc_out_ok", "partial": "pc_out_partial", "failed": "pc_out_failed", "stale_snapshot": "pc_out_stale", "snapshot_unavailable": "pc_out_unavailable"}
_PC_OFFLINE_HOURS = 30

def _utc_age_hours(ts):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})Z$", str(ts or ""))
    if not m: return None
    try: dt = datetime(*(int(x) for x in m.groups()), tzinfo=timezone.utc)
    except Exception: return None
    return (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0

def _pc_outcome_label(outcome, lang):
    key = _PC_OUTCOMES.get(str(outcome or ""))
    return t(key, lang) if key else str(outcome or t("pc_no_status", lang))

def _pc_dec_summary(pc, lang):
    decs = (pc or {}).get("decisions") or {}
    if not isinstance(decs, dict) or not decs: return t("aipf_none", lang)
    ok = sum(1 for v in decs.values() if isinstance(v, dict) and v.get("ok"))
    reused = sum(1 for v in decs.values() if isinstance(v, dict) and v.get("ok") and v.get("reused"))
    s = f"{ok}/{len(decs)} {t('pc_dec_ok', lang)}"
    return s + (f" ({reused} {t('pc_dec_reused', lang)})" if reused else "")

def _pc_status_block(pc, ai_doc, lang, demo=False):
    if not isinstance(pc, dict) or pc.get("schema_version") != "bia.ai_pc_status/1":
        return f'<h3>{esc(t("pc_title", lang))}</h3><p class="warn-note">{esc(t("pc_no_status", lang))}</p>'
    outcome = str(pc.get("outcome") or ""); gen = pc.get("generated_utc")
    oll = pc.get("ollama") if isinstance(pc.get("ollama"), dict) else {}
    missing = [str(x) for x in (oll.get("models_missing") or []) if x] if isinstance(oll.get("models_missing"), list) else []
    an = pc.get("analyst") if isinstance(pc.get("analyst"), dict) else {}
    an_txt = t("pc_analyst_reused", lang) if (an.get("ok") and an.get("reused")) else (t("pc_analyst_ok", lang) if an.get("ok") else t("pc_analyst_failed", lang))
    chips = [(t("pc_chip_outcome", lang), _pc_outcome_label(outcome, lang)), (t("pc_chip_last", lang), fmt_datetime(str(gen or ""), lang)),
             (t("pc_chip_snapshot", lang), str(pc.get("data_asof") or t("aipf_none", lang))), (t("pc_chip_analyst", lang), an_txt),
             (t("pc_chip_decisions", lang), _pc_dec_summary(pc, lang))]
    if missing: chips.append((t("pc_chip_models", lang), ", ".join(missing)))
    out = f'<h3>{esc(t("pc_title", lang))}</h3><div class="chips">' + "".join(f'<span class="chip"><b>{esc(k)}:</b> {esc(str(v))}</span>' for k, v in chips) + "</div>"
    notes = []
    if outcome != "ok":
        notes.append(esc(_pc_outcome_label(outcome, lang)))
    ai_asof = ai_doc.get("data_asof") if isinstance(ai_doc, dict) else None
    if pc.get("data_asof") and ai_asof and str(pc.get("data_asof")) != str(ai_asof):
        notes.append(t("pc_stale_snapshot_warning", lang).format(pc=f"<b>{esc(str(pc.get('data_asof')))}</b>", pi=f"<b>{esc(str(ai_asof))}</b>"))
    if missing:
        notes.append(t("pc_missing_models_warning", lang).format(models=f"<b>{esc(', '.join(missing))}</b>"))
    age = _utc_age_hours(gen)
    if age is not None and age > _PC_OFFLINE_HOURS and not demo:
        notes.append(esc(t("pc_offline_note", lang).format(last=fmt_datetime(str(gen or ""), lang))))
    errs = [str(x) for x in (pc.get("errors") or []) if x][:3]
    if errs:
        notes.append(esc(t("pc_error_list", lang).format(errors="; ".join(errs))))
    if notes:
        out += "".join(f'<p class="warn-note">{n}</p>' for n in notes)
    return out

def _pc_status_summary(pc, lang, demo=False):
    if not isinstance(pc, dict) or pc.get("schema_version") != "bia.ai_pc_status/1":
        return esc(t("pc_no_status", lang))
    s = f"{_pc_outcome_label(pc.get('outcome'), lang)} · {fmt_datetime(str(pc.get('generated_utc') or ''), lang)} · {t('pc_chip_snapshot', lang)}: {pc.get('data_asof') or t('aipf_none', lang)}"
    oll = pc.get("ollama") if isinstance(pc.get("ollama"), dict) else {}
    missing = [str(x) for x in (oll.get("models_missing") or []) if x] if isinstance(oll.get("models_missing"), list) else []
    if missing: s += f" · {t('pc_chip_models', lang)}: {', '.join(missing)}"
    age = _utc_age_hours(pc.get("generated_utc"))
    if age is not None and age > _PC_OFFLINE_HOURS and not demo:
        s += f" · {t('pc_offline_note', lang).format(last=fmt_datetime(str(pc.get('generated_utc') or ''), lang))}"
    return esc(s)

def section_status(root, lang="hu", id_prefix="", demo=False):
    lang = _lang(lang); sid = id_prefix + "rendszer"
    lr = _load_json(os.path.join(root, "reports", "last_run.json"), {}) or {}
    ev = _load_json(os.path.join(root, "reports", "first_scheduled_run_evidence.json"), {}) or {}
    ps = _load_json(os.path.join(root, "reports", "paper_summary.json"), {}) or {}
    bk = sorted(Path(root, "backups").glob("v9-*.tgz")) if Path(root, "backups").exists() else []
    mail_dir = os.environ.get("BIA_V9_MAIL_STATE", "")
    mail = _load_json(os.path.join(mail_dir, "sent.json"), {}) if mail_dir else {}
    mail = mail or {}
    last_mail = max((v.get("ts", "") for v in mail.values() if isinstance(v, dict)), default="")
    blocked = ", ".join(sorted(k for k, v in (ps.get("portfolios", {}) or {}).items() if v.get("blocked"))) or t("none_word", lang)
    release = ps.get("release") or RELEASE
    pc = _load_json(os.path.join(root, "reports", "ai_pc_status.json"), None)
    ai_pf = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}
    rej_n = 0; rej_latest = (None, None)
    for pid, p in (ai_pf.get("portfolios") or {}).items():
        if not isinstance(p, dict): continue
        rej_n += int(p.get("rejected_decisions_count") or 0)
        rj = p.get("last_rejection")
        if isinstance(rj, dict) and rj:
            k = (str(rj.get("decision_data_asof") or ""), str(pid))
            if rej_latest[0] is None or k[0] > (rej_latest[0][0] if isinstance(rej_latest[0], tuple) else ""): rej_latest = (k, rj)
    if rej_n:
        k, rj = rej_latest
        rej_txt = t("st_pc_rejected_val", lang).format(n=fmt_num(rej_n, 0, lang), date=rj.get("decision_data_asof") or t("aipf_none", lang), pid=k[1])
    else:
        rej_txt = t("pc_no_rejections", lang)
    rows = [
        [t("st_release", lang), esc(str(release))],
        [t("st_last_run", lang), esc(fmt_datetime(str(lr.get("finished", t("no_data", lang))), lang) + (t("st_ok", lang) if lr.get("ok") else t("st_fail", lang)))],
        [t("st_data_day", lang), esc(str(ps.get("data_asof", t("no_data", lang))))],
        [t("st_macro", lang), _macro_cell(root, lang)],
        [t("st_blocked", lang), esc(blocked)],
        [t("st_backups", lang), esc(t("st_backups_val", lang).format(n=fmt_num(len(bk), 0, lang), name=bk[-1].name if bk else t("none_word", lang)))],
        [t("st_last_mail", lang), esc(last_mail or t("no_data", lang))],
        [t("st_first_run", lang), esc(str(pick(ev, "overall", lang, t("st_pending", lang))) + (" (" + str(ev.get("checked_at", "")) + ")" if ev else ""))],
        [t("st_pc_pipeline", lang), _pc_status_summary(pc, lang, demo=demo)],
        [t("st_pc_rejections", lang), esc(rej_txt)],
        [t("st_no_orders", lang), esc(t("st_no_orders_val", lang))],
    ]
    return sec_header(sid, t("status_title", lang), esc(t("status_lead", lang))) + _tbl("alt", [t("th_item", lang), t("th_status", lang)], rows)

def _sat_label(k, lang):
    fixed = {"passziv_vilag_reszveny": "sat_passziv", "novekedesi_ETF (50% Nasdaq-100 + 50% vilag)": "sat_novekedesi",
             "60/40 vilag/kotveny": "sat_60_40", "HUF_penzpiac": "sat_huf_mm", "krypto_trend C1 (olcso)": "sat_c1_cheap",
             "aktiv_multiasset C3 (olcso bróker)": "sat_c3_cheap", "aktiv_multiasset C3 (kozepes koltseg)": "sat_c3_mid",
             "BTC_buy_hold": "sat_btc_bh"}
    if k in fixed:
        return t(fixed[k], lang)
    m = re.match(r"core_satellite (\d+)% C1 trend", k)
    if m:
        return t("sat_core_c1", lang).format(x=m.group(1))
    m = re.match(r"core_satellite (\d+)% BTC buy&hold", k)
    if m:
        return t("sat_core_btc", lang).format(x=m.group(1))
    return k

def section_plan(root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "terv"
    out = sec_header(sid, t("plan_title", lang), t("plan_lead", lang))
    cols = [t("plan_col_month", lang).format(amount=fmt_num(b, 0, lang)) for b in PLAN_AMOUNTS]
    rows = [[esc(t(k, lang))] + [esc(fmt_huf(b * w, lang)) for b in PLAN_AMOUNTS] for k, w in PLAN_ROWS]
    out += _tbl("alt", [esc(t("th_item", lang))] + [esc(c) for c in cols], rows)
    out += (f"<h3>{esc(t('plan_h3_broker', lang))}</h3>" + _tbl("alt", [t("th_provider", lang), t("th_known_fee", lang), t("th_status", lang)], [
        ["Lightyear", esc(t("plan_b1", lang)), esc(t("plan_b1s", lang))],
        ["Interactive Brokers", "–", esc(t("plan_b2s", lang))],
        ["OTP/Erste/K&amp;H/MBH", esc(t("plan_b3", lang)), esc(t("plan_b3s", lang))]]))
    trows = []
    for key, gain, tax15, tax28 in TAX_ROWS:
        trows.append([esc(t(key, lang)), esc(fmt_num(gain, 1, lang) + " M"), esc(fmt_num(tax15, 2, lang) + " M"), esc(fmt_num(tax28, 2, lang) + " M")])
    out += (f"<h3>{esc(t('plan_h3_tax', lang))}</h3>" + _tbl("alt", [t("th_return_horizon", lang), t("th_profit", lang), t("th_tax15", lang), t("th_tax28", lang)], trows)
            + f'<p class="lead">{t("plan_tax_lead", lang)}</p>')
    s = _load_json(os.path.join(root, "reports", "satellites.json"), {}) or {}
    pf = s.get("portfolios", {}) or {}
    keys = ["passziv_vilag_reszveny", "novekedesi_ETF (50% Nasdaq-100 + 50% vilag)", "60/40 vilag/kotveny", "HUF_penzpiac",
            "krypto_trend C1 (olcso)", "aktiv_multiasset C3 (olcso bróker)", "aktiv_multiasset C3 (kozepes koltseg)", "BTC_buy_hold"] + \
           [f"core_satellite {x}% C1 trend, maradek vilag reszveny" for x in (5, 10, 20, 30)] + \
           [f"core_satellite {x}% BTC buy&hold, maradek vilag reszveny" for x in (5, 10, 20, 30)]
    srows = [[esc(_sat_label(k, lang)), esc(fmt_pct(pf[k].get("cagr"), 1, lang)), esc(fmt_pct(pf[k].get("vol"), 1, lang)), esc(fmt_pct(pf[k].get("maxdd"), 1, lang)), esc(fmt_pct(pf[k].get("worst_12m"), 1, lang))] for k in keys if k in pf]
    out += (f"<h3>{esc(t('plan_sat_h3', lang).format(sample=localize_text(pick(s, 'sample', lang, ''), lang)))}</h3><p class=\"lead\">{t('plan_sat_lead', lang)}</p>"
            + _tbl("alt", [t("th_portfolio", lang), t("th_cagr", lang), t("th_vol", lang), t("th_maxdd_monthly", lang), t("th_worst12", lang)], srows))
    c = _load_json(os.path.join(root, "state", "contributions.json"), {}) or {}
    deposits = c.get("deposits", []) or []
    dep = sum(x.get("amount", 0) for x in deposits)
    out += f"<h3>{esc(t('plan_contrib_h3', lang))}</h3>"
    if dep:
        out += f"<p>{t('plan_contrib_sum', lang).format(total=esc(fmt_huf(dep, lang)), n=fmt_num(len(deposits), 0, lang))}</p>"
    else:
        out += f'<p class="na-block">{t("plan_contrib_none", lang)}</p>'
    return out

def section_wealth(root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "vagyon"
    w = _load_json(os.path.join(root, "reports", "wealth.json"), {}) or {}
    if not w:
        return sec_header(sid, t("wealth_title", lang)) + _na(lang)
    names = [("konzervativ", "wealth_p_konzervativ"), ("kiegyensulyozott", "wealth_p_kiegyensulyozott"), ("novekedesi", "wealth_p_novekedesi"),
             ("100%_reszveny", "wealth_p_100_reszveny"), ("100%_HUF_cash", "wealth_p_100_huf_cash")]
    def plab(k):
        for key, ikey in names:
            if key == k:
                return t(ikey, lang)
        return k
    out = sec_header(sid, t("wealth_title", lang),
                     t("wealth_lead", lang).format(sample=esc(localize_text(pick(w, "sample", lang, ""), lang)), note=esc(localize_text(pick(w, "note", lang, ""), lang))))
    rows = []
    for k, _ in names:
        pr = (w.get("profiles") or {}).get(k, {})
        rows.append([esc(plab(k)), esc(fmt_pct(pr.get("cagr"), 1, lang)), esc(fmt_pct(pr.get("vol"), 1, lang)), esc(fmt_pct(pr.get("maxdd"), 1, lang))])
    out += f"<h3>{esc(t('wealth_h3_hist', lang))}</h3>" + _tbl("alt", [t("th_profile", lang), t("th_cagr_huf", lang), t("th_vol", lang), t("th_maxdd", lang)], rows)
    for sc, lkey in (("kozponti_-1.5%/ev", "wealth_sc1"), ("konzervativ_-3%/ev", "wealth_sc2")):
        brows = []
        for k, _ in names:
            bs = ((w.get("profiles") or {}).get(k, {}).get("bootstrap", {}) or {}).get(sc, {}) or {}
            for y in ("5", "10", "20"):
                d = (bs.get(y) or {}).get("125000")
                if not d:
                    continue
                r = d["net_real"]
                brows.append([esc(plab(k)), esc(t("horizon_years", lang).format(y=fmt_num(int(y), 0, lang))), esc(fmt_huf(d["deposited"], lang)),
                              esc(fmt_huf(r["p5"], lang)), esc(fmt_huf(r["p50"], lang)), esc(fmt_huf(r["p95"], lang)),
                              esc(fmt_pct(d["p_below_real_deposits"], 0, lang))])
        lab = t(lkey, lang)
        out += (f"<h3>{esc(t('wealth_sc_h3', lang).format(lab=lab))}</h3>" + _tbl("alt",
                [t("th_profile", lang), t("th_horizon", lang), t("th_deposited", lang), t("th_p5", lang), t("th_p50", lang), t("th_p95", lang), t("th_prob_below", lang)], brows))
    ce = w.get("cost_efficiency_last10y_world_equity", {}) or {}
    crows = []
    for lab, v in ce.items():
        d = v.get("125000", {}) if isinstance(v, dict) else {}
        if "havi" in d and "negyedeves" in d:
            labl = localize_text(pick(v, "label", lang, lab), lang)
            crows.append([esc(labl), esc(fmt_huf(d["havi"]["costs"], lang)), esc(fmt_pct(d["havi"]["xirr_net"], 2, lang)),
                          esc(fmt_huf(d["negyedeves"]["costs"], lang)), esc(fmt_pct(d["negyedeves"]["xirr_net"], 2, lang))])
    out += (f"<h3>{esc(t('wealth_h3_cost', lang))}</h3><p class=\"lead\">{esc(t('wealth_cost_lead', lang))}</p>"
            + _tbl("alt", [t("th_fee_scenario", lang), t("th_monthly_cost", lang), t("th_monthly_xirr", lang), t("th_q_cost", lang), t("th_q_xirr", lang)], crows))
    crow = [[esc(fmt_huf(int(k), lang)), esc(fmt_huf(v["3.0%"], lang)), esc(fmt_huf(v["3.5%"], lang)), esc(fmt_huf(v["4.0%"], lang))]
            for k, v in (w.get("capital_needed", {}) or {}).items()]
    out += (f"<h3>{esc(t('wealth_h3_capital', lang))}</h3>"
            + _tbl("alt", [t("th_monthly_goal", lang), t("th_wd30", lang), t("th_wd35", lang), t("th_wd40", lang)], crow))
    return out

def section_suspended(paper, research, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "felfuggesztett"
    susp = paper.get("suspended", {}) or {}
    inv = pick_list(research, "invalidation_reasons", lang)
    tags = research.get("invalidated_tags", []) or []
    rows = []
    ho = research.get("holdout", {}) or {}
    for pid, reason in susp.items():
        lo = ho.get(f"{pid}|low|500000", {})
        rows.append([f'<span class="pflabel">{esc(pid)}</span>', esc(localize_text(reason, lang)), esc(fmt_pct(lo.get("cagr"), 1, lang)), esc(fmt_num(lo.get("sharpe"), 2, lang)), esc(fmt_pct(lo.get("maxdd"), 1, lang))])
    if not rows:
        nd = esc(t("no_data", lang))
        rows.append([nd, nd, nd, nd, nd])
    out = sec_header(sid, t("susp_title", lang), esc(t("susp_lead", lang)))
    out += f"<h3>{esc(t('susp_h3', lang))}</h3>"
    out += _tbl("susp", [t("th_strategy", lang), t("th_reason", lang), t("th_holdout_cagr", lang), t("th_holdout_sharpe", lang), t("th_holdout_maxdd", lang)], rows)
    for reason in inv:
        out += f'<p class="inv">{esc(localize_text(reason, lang))}</p>'
    if not inv:
        out += f'<p class="na-block">{esc(t("susp_no_grids", lang))}</p>'
    if tags:
        out += f'<p class="mut">{esc(t("susp_invalidated_grids", lang).format(tags=", ".join(str(x) for x in tags)))}</p>'
    return out

# ---- Local AI analyst section (optional, PC-generated, deterministically validated) -----------------------------------------
_AI_EV_KEYS = {"none_warmup": "ai_ev_none_warmup", "weak": "ai_ev_weak", "moderate": "ai_ev_moderate", "strong": "ai_ev_strong"}
_AI_EV_CLS = {"none_warmup": "ev-na", "weak": "ev-weak", "moderate": "ev-mid", "strong": "ev-strong"}

def load_ai(root):
    """Return the AI report only if it passed the deterministic gate; otherwise None. Never trusts unvalidated content."""
    r = _load_json(os.path.join(root, "reports", "ai_analyst.json"), None)
    if not isinstance(r, dict) or r.get("schema_version") != "bia.ai_analyst_report/1":
        return None
    if r.get("ok") is not True or not ((r.get("validation") or {}).get("ok") is True) or not isinstance(r.get("decision"), dict):
        return None
    return r

def section_ai(root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "ai"
    out = sec_header(sid, t("ai_title", lang), t("ai_lead", lang))
    r = load_ai(root)
    if r is None:
        raw = _load_json(os.path.join(root, "reports", "ai_analyst.json"), None)
        msg = t("ai_no_report", lang) + (t("ai_no_report_failed", lang) if raw else t("ai_no_report_none", lang))
        return out + f'<p class="na-block">{esc(msg)}</p>'
    dec = r.get("decision") or {}
    loc = r.get("localization") if isinstance(r.get("localization"), dict) else {}
    tr = loc.get("translation") if loc.get("ok") and isinstance(loc.get("translation"), dict) else None
    use_tr = (lang == "hu") and tr is not None
    cur_asof = load_paper(root).get("data_asof")
    ai_asof = (r.get("snapshot") or {}).get("data_asof")
    if cur_asof and ai_asof and str(ai_asof) != str(cur_asof):
        out += f'<p class="warn-note">{t("ai_stale_warn", lang).format(ai=esc(str(ai_asof)), cur=esc(str(cur_asof)))}</p>'
    calls = r.get("calls") or []
    lat = sum((c.get("latency_s") or 0) for c in calls)
    tok = sum((c.get("eval_count") or 0) for c in calls)
    if lang == "en":
        lang_note = t("ai_lang_en", lang)
    else:
        lang_note = t("ai_lang_ok", lang) if tr else (t("ai_lang_en_no_loc", lang) if r.get("language") == "en" else t("ai_lang_hu", lang))
    att = (r.get("validation") or {}).get("attempts", t("no_data", lang))
    meta = [[t("ai_meta_model", lang), esc(str(r.get("model", t("no_data", lang))))],
            [t("ai_meta_run", lang), esc(fmt_datetime(str(r.get("generated_utc", t("no_data", lang))), lang))],
            [t("ai_meta_snapshot", lang), esc(str(ai_asof or t("no_data", lang)))],
            [t("ai_meta_lang", lang), esc(lang_note)],
            [t("ai_meta_validation", lang), esc(t("ai_meta_gate_ok", lang)) + esc(t("ai_meta_attempts", lang).format(n=att))],
            [t("ai_meta_res", lang), esc(t("ai_meta_res_val", lang).format(lat=fmt_num(lat, 1, lang), tok=fmt_num(tok, 0, lang)))]]
    out += '<div class="chips">' + "".join(f'<span class="chip"><b>{esc(k)}:</b> {v}</span>' for k, v in meta) + "</div>"
    if use_tr:
        summary = tr.get("summary_hu") or dec.get("summary_hu") or t("no_data", lang)
    else:
        summary = dec.get("summary_en") or dec.get("summary_hu") or t("no_data", lang)
    out += f'<h3>{esc(t("ai_h3_summary", lang))}</h3><div class="rule">{esc(str(summary))}</div>'
    if lang == "hu" and r.get("language") == "en" and not tr:
        out += f'<p class="mut">{esc(t("ai_not_localized_note", lang))}</p>'
    ma = dec.get("market_assessment") or {}
    view = (tr.get("market_view_hu") if use_tr else None) or ma.get("view") or t("no_data", lang)
    out += f'<h3>{esc(t("ai_h3_market", lang))}</h3><p>{esc(str(view))}</p><p class="mut">{esc(t("ai_confidence", lang).format(c=fmt_num(ma.get("confidence"), 2, lang)))}</p>'
    risks = (tr.get("key_risks_hu") if use_tr else None) or ma.get("key_risks") or []
    if risks:
        out += "<ul>" + "".join(f"<li>{esc(str(x))}</li>" for x in risks) + "</ul>"
    sc = dec.get("strategy_comparison") or []
    hu_sc = (tr.get("strategy_assessments_hu") if use_tr else None) or {}
    rows = []
    for x in sc:
        pid = str(x.get("portfolio_id", "")); ev = str(x.get("evidence_strength", "")); cls = _AI_EV_CLS.get(ev, "ev-na")
        txt = hu_sc.get(pid) or x.get("assessment") or t("no_data", lang)
        rows.append([f'<span class="pid">{esc(pid)}</span>', f'<span class="badge {cls}">{esc(t(_AI_EV_KEYS.get(ev, ev), lang))}</span>', '<div class="wrap">' + esc(str(txt)) + "</div>"])
    if rows:
        out += f"<h3>{esc(t('ai_h3_portfolios', lang))}</h3>" + _tbl("alt", [t("th_portfolio", lang), t("th_evidence", lang), t("th_eval", lang)], rows)
    ro = (tr.get("research_opportunities_hu") if use_tr else None) or dec.get("research_opportunities") or []
    if ro:
        out += f"<h3>{esc(t('ai_h3_topics', lang))}</h3><ul>" + "".join(
            "<li>" + t("ai_topic_item", lang).format(topic=f"<b>{esc(str(x.get('topic', '')))}</b>", rationale=esc(str(x.get('rationale', ''))), data=esc(str(x.get('data_needed', '')))) + "</li>"
            for x in ro if isinstance(x, dict)) + "</ul>"
    a = dec.get("proposed_virtual_allocation")
    if isinstance(a, dict):
        arows = [[esc(str(k)), esc(fmt_pct(v, 1, lang))] for k, v in (a.get("weights") or {}).items()] + [[esc(t("ai_alloc_cash", lang)), esc(fmt_pct(a.get("cash_weight"), 1, lang))]]
        rat = (tr.get("allocation_rationale_hu") if use_tr else None) or a.get("rationale") or ""
        out += (f"<h3>{esc(t('ai_h3_alloc', lang))}</h3>"
                + f'<p>{t("ai_alloc_text", lang).format(pid=esc(str(a.get("portfolio_id", ""))), cap=esc(fmt_huf(a.get("capital_huf"), lang)))}</p>'
                + _tbl("alt", [t("ai_alloc_asset", lang), t("ai_alloc_weight", lang)], arows) + (f'<p class="mut">{esc(str(rat))}</p>' if rat else ""))
    else:
        out += f'<h3>{esc(t("ai_h3_alloc_plain", lang))}</h3><p class="mut">{esc(t("ai_no_alloc", lang))}</p>'
    lims = (tr.get("limitations_hu") if use_tr else None) or dec.get("limitations") or []
    if lims:
        out += f"<h3>{esc(t('ai_h3_limits', lang))}</h3><ul>" + "".join(f"<li>{esc(str(x))}</li>" for x in lims) + "</ul>"
    out += f'<p class="lead">{esc(t("ai_footer", lang))}</p>'
    return out

# ---- AI paper portfolios (validated LLM decisions, deterministic execution on the Pi) -----------------------------------------
def _aipf_label(pid, p, lang):
    v = (p or {}).get(f"label_{lang}")
    if v:
        return str(v)
    if lang == "en" and pid in AI_PORTFOLIO_EN:
        return AI_PORTFOLIO_EN[pid]
    return str((p or {}).get("label", pid))

_AIPF_ORDER = ("LLM_Q3_8B_v1", "LLM_Q35_9B_v1", "LLM_GPTOSS_20B_v1", "LLM_COMMITTEE_v1")

def _aipf_model(p, lang):
    m = str((p or {}).get("model", "") or t("no_data", lang))
    if m.lower().startswith("committee"):
        return t("aipf_committee_model", lang)
    return m

def section_ai_portfolios(root, lang="hu", id_prefix="", demo=False):
    lang = _lang(lang); sid = id_prefix + "ai-portfolio"
    doc = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), None)
    paper = load_paper(root)
    out = sec_header(sid, t("aipf_title", lang), t("aipf_lead", lang))
    if not isinstance(doc, dict) or not doc.get("portfolios"):
        return out + f'<p class="na-block">{esc(t("aipf_na", lang))}</p>'
    pf = doc.get("portfolios") or {}; asof = pick(doc, "data_asof", lang, t("no_data", lang))
    rec = doc.get("reconciliation") or {}; comp = doc.get("comparison") or {}
    total_all = len((paper.get("portfolios", {}) or {})) + len(pf)
    if not rec:
        rec_txt = t("no_data", lang)
    elif rec.get("ok"):
        rec_txt = t("aipf_recon_ok", lang)
    else:
        rec_txt = t("aipf_recon_err", lang).format(e="; ".join(str(x) for x in (rec.get("errors") or [])[:2]))
    chips = [(t("aipf_chip_data_date", lang), asof), (t("aipf_chip_portfolios", lang), len(pf)),
             (t("aipf_chip_all", lang), total_all),
             (t("aipf_chip_mode", lang), t("aipf_chip_mode_val", lang)), (t("aipf_chip_eval", lang), t("aipf_chip_eval_val", lang)),
             (t("aipf_chip_recon", lang), rec_txt), (t("aipf_chip_common_start", lang), comp.get("common_start") or t("no_data", lang))]
    out += '<div class="chips">' + "".join(f'<span class="chip"><b>{esc(k)}:</b> {esc(str(v))}</span>' for k, v in chips) + "</div>"
    pc = _load_json(os.path.join(root, "reports", "ai_pc_status.json"), None)
    out += _pc_status_block(pc, doc, lang, demo=demo)
    rows = []
    ordered = [k for k in _AIPF_ORDER if k in pf] + [k for k in pf if k not in _AIPF_ORDER]
    for pid in ordered:
        p = pf[pid]
        w = p.get("weights") or {}; cw = p.get("cash_weight"); days = p.get("days") or 0
        if w:
            w_items = sorted(w.items(), key=lambda kv: (-float(kv[1]), str(kv[0])))
            alloc = (" · ".join(f"{esc(k)} {esc(fmt_pct(v, 1, lang))}" for k, v in w_items)
                     + " · " + esc(t("aipf_cash_part", lang)) + " " + esc(fmt_pct(cw, 1, lang)))
        else:
            alloc = esc(t("aipf_cash_only", lang))
        ret = esc(t("aipf_warmup", lang)) if days < 30 else esc(fmt_pct(p.get("ret_since_start"), 1, lang))
        pnl = p.get("net_pnl_huf")
        pnl = (float(p.get("nav") or 0) - float(p.get("capital") or 0)) if pnl is None else float(pnl)
        pnl_txt = f'<span class="{"pos" if pnl > 0 else ("neg" if pnl < 0 else "")}">{esc(fmt_huf(pnl, lang))}</span>'
        pend = str(p.get("pending_decision_data_asof") or "")
        status = esc(t("aipf_pending", lang).format(d=pend)) if pend else esc(t("aipf_no_pending", lang) + (t("aipf_holds", lang) if p.get("last_decision_data_asof") else ""))
        rj = p.get("last_rejection") if isinstance(p.get("last_rejection"), dict) else None
        if rj and str(rj.get("decision_data_asof") or "") > str(p.get("last_decision_data_asof") or "") and not pend:
            status = esc(t("aipf_rejected_status", lang).format(d=rj.get("decision_data_asof") or t("aipf_none", lang)))
        if p.get("blocked"):
            status = esc(t("aipf_blocked", lang).format(why=str(p.get("blocked"))))
        cost_pct = p.get("cost_pct_of_capital")
        cost_txt = esc(fmt_huf(p.get("cost_total_huf"), lang)) + (f'<br><span class="mut">{esc(t("aipf_cost_of_capital", lang).format(pct=fmt_pct(cost_pct, 2, lang)))}</span>' if cost_pct is not None else "")
        rows.append([f'<span class="pflabel">{esc(_aipf_label(pid, p, lang))}</span><br><span class="pid">{esc(pid)}</span>',
                     f'<div class="wrap">{esc(_aipf_model(p, lang))}</div>', esc(fmt_num(days, 0, lang)), esc(fmt_huf(p.get("nav"), lang)), pnl_txt, ret, esc(fmt_pct(p.get("maxdd"), 1, lang)),
                     esc(fmt_pct(cw, 1, lang)), cost_txt, esc(fmt_num(p.get("trades_count", 0), 0, lang)), f'<div class="wrap">{alloc}<br><span class="mut">{status}</span></div>'])
    out += ("<h3>" + esc(t("aipf_h3_perf", lang)) + "</h3>"
            + _tbl("alt aipf", [t("th_portfolio", lang), t("th_model", lang), t("th_days", lang), t("th_nav_huf", lang), t("th_net_pnl", lang), t("th_return", lang),
                                t("th_maxdd", lang), t("th_cash", lang), t("th_cost_total", lang), t("th_trades", lang), t("th_alloc_status", lang)], rows))
    drows = []
    for pid in ordered:
        p = pf[pid]
        ld = p.get("last_decision") or {}; pd_ = p.get("pending_decision") or {}; le = p.get("last_execution") or {}

        def fmt_dec(d):
            if not d:
                return t("aipf_none", lang)
            prov = d.get("provenance") or {}
            tg = ", ".join(f"{k} {fmt_pct(v, 1, lang)}" for k, v in (d.get("targets") or {}).items()) or t("aipf_cash_only_targets", lang)
            yn = lambda b: t("aipf_yes" if b else "aipf_no", lang)
            txt = t("aipf_dec_line", lang).format(date=esc(str(d.get("data_asof") or t("no_data", lang))), targets=esc(tg), cash=esc(fmt_pct(d.get("cash_weight"), 1, lang)))
            txt += "<br><span class=\"mut\">" + esc(t("aipf_dec_prov", lang).format(
                a=prov.get("attempts", t("no_data", lang)), r=yn(bool(prov.get("repaired"))), n=yn(bool(d.get("normalized"))), h=str(prov.get("raw_sha256", ""))[:10])) + "</span>"
            if d.get("rationale"):
                txt += "<br><span class=\"mut\">" + esc(t("aipf_rationale", lang).format(r=str(d.get("rationale"))[:420])) + "</span>"
            return f'<div class="wrap">{txt}</div>'

        if le:
            ex = (esc(t("aipf_exec_line", lang).format(date=le.get("execution_date", t("no_data", lang)), decision=le.get("decision_data_asof", t("no_data", lang))))
                  + '<br><span class="mut">' + esc(t("aipf_exec_trades", lang).format(t=le.get("trades", 0), c=fmt_huf(le.get("cost_huf"), lang))) + "</span>")
        else:
            ex = esc(t("aipf_no_execution", lang))
        drows.append([f'<span class="pid">{esc(pid)}</span>', ex, fmt_dec(ld), fmt_dec(pd_)])
    out += ("<h3>" + esc(t("aipf_h3_decisions", lang)) + "</h3>"
            + _tbl("alt aipf", [t("th_portfolio", lang), t("th_last_execution", lang), t("th_last_decision", lang), t("th_pending_decision", lang)], drows)
            + '<p class="lead">' + t("aipf_prov_lead", lang) + "</p>")
    rej_rows = [(pid, pf[pid].get("last_rejection")) for pid in ordered if isinstance(pf[pid].get("last_rejection"), dict) and pf[pid].get("last_rejection")]
    if rej_rows:
        out += f"<h3>{esc(t('pc_rejected_title', lang))}</h3>"
        for pid, rj in rej_rows:
            out += '<p class="warn-note">' + t("pc_rejected_note", lang).format(
                pid=f"<b>{esc(pid)}</b>", date=esc(str(rj.get("decision_data_asof") or t("aipf_none", lang))),
                exec=esc(str(rj.get("execution_date") or t("aipf_none", lang))),
                errors=esc("; ".join(str(x) for x in (rj.get("errors") or [])[:3]))) + "</p>"
    cports = comp.get("portfolios") or {}
    if cports:
        cr = []
        for k, v in cports.items():
            kind = t("aipf_kind_ai" if v.get("kind") == "ai" else "aipf_kind_benchmark", lang)
            cr.append([esc(k), esc(kind), esc(str(v.get("start") or t("aipf_no_common_day", lang))), esc(fmt_num(v.get("days", 0), 0, lang)),
                       esc(fmt_pct(v.get("ret"), 1, lang) if v.get("ret") is not None else t("no_data", lang))])
        out += ("<h3>" + esc(t("aipf_cmp_h3", lang).format(date=comp.get("common_start") or t("no_data", lang))) + "</h3>"
                + _tbl("alt aipf", [t("aipf_cmp_pf_bench", lang), t("th_type", lang), t("aipf_cmp_first_day", lang), t("aipf_cmp_days", lang), t("aipf_cmp_ret", lang)], cr)
                + '<p class="lead">' + esc(localize_text(str(comp.get("note", "")), lang)) + " " + esc(t("aipf_cmp_lead_extra", lang)) + "</p>")
    b = (paper.get("portfolios", {}) or {}); brows = []
    for k in ("B_vwce", "B_world_eq_proxy", "B_60_40", "B_cash_HUF"):
        if k in b:
            q = b[k]
            brows.append([esc(k), esc(fmt_num(q.get("days"), 0, lang)), esc(fmt_huf(q.get("nav"), lang)), esc(fmt_pct(q.get("ret_since_start"), 1, lang))])
    if brows:
        reg_dates = sorted(str(p.get("registered_asof_bar")) for p in pf.values() if p.get("registered_asof_bar"))
        reg = reg_dates[0] if reg_dates else asof
        out += (f"<h3>{esc(t('aipf_bench_h3', lang))}</h3>"
                + _tbl("alt", [t("th_benchmark", lang), t("th_days", lang), t("th_nav_huf", lang), t("th_return", lang)], brows)
                + f'<p class="lead">{esc(t("aipf_bench_lead", lang).format(date=fmt_date(reg, lang)))}</p>')
    return out

# ---- Research lab section (deterministic experiments + tax hurdle) -----------------------------------------------------------
def section_lab(root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "labor"
    lab = _load_json(os.path.join(root, "reports", "lab_summary.json"), None)
    out = sec_header(sid, t("labor_title", lang), t("labor_lead", lang))
    if not isinstance(lab, dict) or not lab.get("configs"):
        return out + f'<p class="na-block">{esc(t("labor_na", lang))}</p>'
    c = lab.get("counts", {}) or {}
    chips = [(t("labor_chip_configs", lang), c.get("total", t("no_data", lang))), (t("labor_chip_candidate", lang), c.get("candidate", t("no_data", lang))),
             (t("labor_chip_weak", lang), c.get("weak", t("no_data", lang))), (t("labor_chip_rejected", lang), c.get("rejected", t("no_data", lang))),
             (t("labor_chip_runs", lang), c.get("runs_recorded", t("no_data", lang)))]
    out += '<div class="chips">' + "".join(f'<span class="chip"><b>{esc(k)}</b> {esc(str(v))}</span>' for k, v in chips) + "</div>"
    vmap = {"candidate_for_forward_paper": ("verdict_candidate", "ev-mid"), "weak": ("verdict_weak", "ev-weak"), "rejected": ("verdict_rejected", "ev-na"), "error": ("verdict_error", "ev-weak")}
    def m(x, k, d=2):
        return t("no_data", lang) if not isinstance(x, dict) or x.get(k) is None else esc(fmt_num(x.get(k), d, lang))
    def pc(x, k):
        return t("no_data", lang) if not isinstance(x, dict) or x.get(k) is None else esc(fmt_pct(x.get(k), 1, lang))
    rows = []
    for x in lab.get("configs", []):
        d_, v_, g_ = x.get("discovery") or {}, x.get("validation") or {}, x.get("diagnostic") or {}
        vk, vc = vmap.get(x.get("verdict"), (None, "ev-na"))
        vl = t(vk, lang) if vk else str(x.get("verdict"))
        rows.append([f'<span class="pflabel">{esc(str(pick(x, "label", lang, x.get("id", ""))))}</span><br><span class="pid">{esc(str(x.get("id", "")))}</span>',
                     f'{m(d_, "sharpe")} / {pc(d_, "cagr")}', f'{m(v_, "sharpe")} / {pc(v_, "cagr")} / {pc(v_, "maxdd")}', f'{m(g_, "sharpe")} / {pc(g_, "cagr")}',
                     esc(fmt_pct(x.get("turnover_pa"), 1, lang)), esc(fmt_pct(x.get("cost_drag_pa"), 1, lang)), f'<span class="badge {vc}">{esc(vl)}</span>'])
    out += f"<h3>{esc(t('labor_h3_configs', lang))}</h3>" + _tbl("alt",
        [t("th_config", lang), t("th_disc_sr_cagr", lang), t("th_val_detail", lang), t("th_diag", lang), t("th_turnover", lang), t("th_cost_pa", lang), t("th_verdict", lang)], rows)
    bm = lab.get("benchmarks", {}) or {}
    brows = []
    for k in ("B_world_eq", "B_60_40", "B_spy", "B_gold", "B_cash", "B_perm_static"):
        if k not in bm:
            continue
        d_, v_, g_ = bm[k].get("discovery") or {}, bm[k].get("validation") or {}, bm[k].get("diagnostic") or {}
        brows.append([esc(k), f'{m(d_, "sharpe")} / {pc(d_, "cagr")}', f'{m(v_, "sharpe")} / {pc(v_, "cagr")}', f'{m(g_, "sharpe")} / {pc(g_, "cagr")}'])
    if brows:
        out += f"<h3>{esc(t('labor_h3_bench', lang))}</h3>" + _tbl("alt", [t("th_benchmark", lang), t("th_disc_sr_cagr", lang), t("th_val_sr_cagr", lang), t("th_diag", lang)], brows)
    tx = lab.get("tax", {}) or {}; be = tx.get("breakeven_gross_cagr_to_match_taxfree_gov_bond", {}) or {}; tb = tx.get("tbsz_breakeven_gross_cagr", {}) or {}
    if be:
        trows = [[esc(t("holding_" + k, lang)), esc(fmt_pct(be.get(k), 2, lang)), esc(fmt_pct(tb.get(k), 2, lang))] for k in ("h1", "h3", "h5", "h10", "h20") if k in be]
        out += (f"<h3>{esc(t('labor_h3_tax', lang))}</h3>"
                + _tbl("alt", [t("th_holding", lang), t("th_tax_normal", lang), t("th_tax_tbsz", lang)], trows)
                + f'<p class="lead">{t("labor_tax_lead", lang)}</p>')
    return out

def _th3(t):
    return f"<h3>{esc(t)}</h3>"

def section_method(research, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "modszertan"
    ph = research.get("phases", {}) or {}
    epr = research.get("experiments_recorded")
    ev = research.get("experiments_valid")
    fz = str(research.get("frozen_sha256", ""))[:12]
    share = research.get("grid_share_beating_6040_both_windows")
    out = sec_header(sid, t("method_title", lang), esc(t("method_lead", lang)))
    out += "<p>" + t("method_p1", lang).format(
        disc=esc(localize_text(pick(ph, "discovery", lang, t("no_data", lang)), lang)),
        val=esc(localize_text(pick(ph, "validation", lang, t("no_data", lang)), lang)),
        holdout=esc(localize_text(pick(ph, "holdout", lang, t("no_data", lang)), lang)),
        hash=esc(fz), epr=esc(fmt_num(epr, 0, lang)), ev=esc(fmt_num(ev, 0, lang)), share=esc(fmt_pct(share, 1, lang))) + "</p>"
    out += f"<p>{t('method_p2', lang)}</p>"
    out += f"<p>{t('method_p3', lang)}</p>"
    return out

# ---- page assembly --------------------------------------------------------------------------------
NAV_LINKS = [("attekintes", "nav_attekintes"), ("re", "nav_re"), ("ranglista", "nav_ranglista"), ("nav-chart", "nav_nav_chart"),
             ("tortenet", "nav_tortenet"), ("allokacio", "nav_allokacio"), ("jel", "nav_jel"), ("koltseg", "nav_koltseg"),
             ("alternativak", "nav_alternativak"), ("labor", "nav_labor"), ("figyelo", "nav_figyelo"), ("ai", "nav_ai"), ("ai-portfolio", "nav_ai_portf"),
             ("terv", "nav_terv"), ("vagyon", "nav_vagyon"), ("felfuggesztett", "nav_felfuggesztett"), ("rendszer", "nav_rendszer"),
             ("modszertan", "nav_modszertan")]

NAV_GROUPS = [
    ("navg_core", [("attekintes", "nav_attekintes"), ("ranglista", "nav_ranglista"), ("allokacio", "nav_allokacio"), ("jel", "nav_jel")]),
    ("navg_ai", [("ai-portfolio", "nav_ai_portf"), ("ai", "nav_ai"), ("figyelo", "nav_figyelo"), ("re", "nav_re")]),
    ("navg_performance", [("nav-chart", "nav_nav_chart"), ("tortenet", "nav_tortenet"), ("koltseg", "nav_koltseg"), ("alternativak", "nav_alternativak")]),
    ("navg_research", [("labor", "nav_labor"), ("modszertan", "nav_modszertan"), ("felfuggesztett", "nav_felfuggesztett")]),
    ("navg_risk", [("terv", "nav_terv"), ("vagyon", "nav_vagyon")]),
    ("navg_system", [("rendszer", "nav_rendszer")]),
]

BRAND_MARK = ('<svg class="brand-mark" viewBox="0 0 32 32" width="30" height="30" role="img" aria-label="BIA Engine" focusable="false">'
              '<title>BIA Engine</title>'
              '<rect x="1" y="1" width="30" height="30" rx="8" fill="#0C1525" stroke="#243B5E"/>'
              '<path d="M8.4 22.6V9.4h6.2c3.3 0 5.2 1.5 5.2 3.9 0 1.5-.8 2.6-2.2 3.2 1.8.5 3 1.8 3 3.5 0 2.7-2.1 4.5-5.8 4.5H8.4zm4.1-7.1h2c1.2 0 1.9-.6 1.9-1.5s-.7-1.5-1.9-1.5h-2v3zm0 5.5h2.4c1.3 0 2.1-.6 2.1-1.6s-.8-1.6-2.1-1.6h-2.4v3.2z" fill="#EEF4FF"/>'
              '<path d="M23.4 9.1 27.7 16l-4.3 6.9" fill="none" stroke="#5C9DFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
              '</svg>')

CSS = """
:root{
color-scheme:dark;
--brand-ink:#F1F5FB;--brand-paper:#DCE5F2;--brand-accent:#5C9DFF;--brand-teal:#22D3EE;
--bg:#06080D;--bg-2:#090D15;--surface:#0D131F;--surface-2:#111A29;--panel:#121C2C;--ink:#F1F5FB;--text:#DCE5F2;--muted:#9AA8BD;--faint:#7C8CA3;
--line:#1C2839;--line-strong:#2A3B52;--accent:#5C9DFF;--accent-2:#A78BFA;--accent-soft:rgba(92,157,255,.13);
--pos:#34D399;--neg:#FF7A8A;--warn-bg:#1F1808;--warn-border:#5F4A14;--warn-text:#F5D77A;
--chart-grid:#1B2738;--radius:12px;--radius-sm:8px;
--font-display:"Inter","Segoe UI Variable Display","Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif;
--font-sans:"Inter","Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif;
--font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:auto;-webkit-text-size-adjust:100%;background:var(--bg)}
body{font-family:var(--font-sans);color:var(--text);background:var(--bg);line-height:1.5;max-width:none;margin:0;padding:0;font-feature-settings:"cv02","cv03","cv04","ss01";-webkit-font-smoothing:antialiased}
main{background-color:var(--bg);min-width:0}
body::before{content:"";position:fixed;inset:0;pointer-events:none;background:radial-gradient(900px 420px at 75% -120px,rgba(92,157,255,.12),transparent 70%);z-index:-1}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:2px}
a:focus-visible,button:focus-visible,[tabindex]:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.tbl-scroll:focus-visible{outline-offset:2px}
code{overflow-wrap:anywhere;word-break:break-word;background:var(--surface-2);border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:12.5px;font-family:var(--font-mono);color:#C7D5EA}
h2[id]{scroll-margin-top:86px}
.bilingual h2[id]{scroll-margin-top:84px}
ul,ol{padding-left:1.25em;margin:8px 0}
li{margin:4px 0}
.wrap{min-width:210px;white-space:normal;text-align:left}
.skip{position:absolute;top:0;left:0;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap;background:var(--accent);color:#05070C;z-index:80;border-radius:0 0 6px 0;font-weight:700}
.skip:focus{width:auto;height:auto;overflow:visible;clip:auto;clip-path:none;padding:12px 16px;white-space:normal}
.lang-pane[hidden]{display:none}
.langbar{position:sticky;top:0;z-index:30;display:flex;align-items:center;gap:12px;min-height:62px;background:rgba(6,8,13,.86);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border-bottom:1px solid var(--line);padding:8px 28px}
.langbar .lm{display:flex;align-items:center;gap:10px;min-width:0}
.langbar .lname{font-family:var(--font-display);font-size:17px;font-weight:750;letter-spacing:.02em;color:var(--ink);white-space:nowrap;text-transform:uppercase}
.langbar .ltag{color:var(--muted);font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.langbar .demo-badge{margin-left:2px}
.lang-switch{margin-left:auto;display:inline-flex;border:1px solid var(--line-strong);border-radius:10px;background:var(--surface);padding:3px;gap:3px}
.lang-btn{font:inherit;font-size:12px;font-weight:750;letter-spacing:.06em;min-width:46px;min-height:38px;padding:0 12px;border:0;border-radius:7px;background:transparent;color:var(--muted);cursor:pointer;transition:background .15s ease,color .15s ease}
.lang-btn:hover{color:var(--text)}
.lang-btn[aria-pressed="true"]{background:var(--accent);color:#05070C}
.app{display:grid;grid-template-columns:236px minmax(0,1fr);gap:28px;max-width:1560px;margin:0 auto;padding:0 28px 56px}
.side{position:sticky;top:62px;align-self:start;height:calc(100vh - 62px);overflow-y:auto;padding:20px 0 28px;border-right:1px solid var(--line)}
.side-brand{display:none;align-items:center;gap:9px;padding:0 10px 14px;font-weight:750;letter-spacing:.02em;color:var(--ink);text-transform:uppercase;font-size:14px}
.nav{display:flex;flex-direction:column;gap:2px;background:transparent;border:0;padding:0;position:static;z-index:auto;overflow:visible}
.nav-group{margin-top:16px}
.nav-group:first-child{margin-top:0}
.nav-group-title{padding:0 12px 6px;font-size:10.5px;font-weight:750;letter-spacing:.14em;text-transform:uppercase;color:var(--faint)}
.nav a{display:flex;align-items:center;min-height:38px;padding:0 12px;text-decoration:none;color:var(--muted);white-space:nowrap;font-size:13.5px;font-weight:550;border-radius:8px;border:1px solid transparent;transition:background .15s ease,color .15s ease,border-color .15s ease}
.nav a:hover{background:var(--surface-2);color:var(--ink);text-decoration:none;border-color:var(--line)}
.nav .brand{display:none}
.bilingual .side{top:62px}
.top{padding:30px 0 6px}
.hrow{display:flex;flex-wrap:wrap;justify-content:space-between;gap:14px;align-items:flex-end;margin-bottom:16px}
.brand-wrap{display:flex;align-items:center;gap:14px;min-width:0}
.brand-mark{flex:none;display:block}
.brand-big{font-family:var(--font-display);font-size:34px;font-weight:720;letter-spacing:-.025em;line-height:1.08;color:var(--ink);margin:0}
.brand-big b{font-weight:720;color:var(--accent)}
.eyebrow{font-size:11.5px;font-weight:700;letter-spacing:.13em;text-transform:uppercase;color:var(--accent);margin-bottom:6px}
.asof{color:var(--muted);font-size:12.5px;font-variant-numeric:tabular-nums;padding:7px 11px;border:1px solid var(--line);border-radius:8px;background:var(--surface);white-space:nowrap}
.gen{color:var(--faint);font-size:12px;margin:6px 0 4px;font-variant-numeric:tabular-nums}
.banner,.demo-banner{display:flex;gap:10px;align-items:center;padding:10px 14px;border-radius:10px;font-weight:600;font-size:13px;margin:8px 0}
.banner{background:#1B1014;border:1px solid #4D222C;border-left:4px solid var(--neg);color:#FFC0C8}
.demo-banner{background:#1B1607;border:1px solid #5B4611;color:var(--warn-text);letter-spacing:.02em}
.banner-ic{font-size:15px;font-weight:800;color:var(--neg)}
.demo-badge{display:inline-flex;align-items:center;border:1px solid #7A5C16;background:#2A2008;color:var(--warn-text);border-radius:999px;padding:2px 9px;font-size:10.5px;font-weight:800;letter-spacing:.1em}
h2{font-family:var(--font-display);font-size:22px;font-weight:700;letter-spacing:-.02em;line-height:1.2;margin:40px 0 10px;padding-top:18px;border-top:1px solid var(--line);color:var(--ink);display:flex;align-items:center;gap:10px}
h2::before{content:"";width:4px;height:18px;border-radius:2px;background:var(--accent);flex:none}
h3{font-family:var(--font-display);font-size:15.5px;font-weight:650;letter-spacing:-.01em;margin:24px 0 8px;color:var(--ink)}
p{margin:8px 0}
td .num{white-space:nowrap;font-variant-numeric:tabular-nums}
table.qa td:first-child{min-width:220px;font-weight:600;color:var(--ink)}
.lead{color:var(--muted);font-size:14px;max-width:84ch}
.mut,.pmut{color:var(--muted);font-size:12.5px}
.warn-note{background:var(--warn-bg);border:1px solid var(--warn-border);border-radius:9px;padding:9px 12px;font-size:13.5px;color:var(--warn-text)}
.legend-note{background:var(--surface-2);border:1px solid var(--line);border-radius:10px;padding:12px 14px;font-size:13.5px}
.na-block{color:var(--muted);font-style:normal;background:var(--surface);border:1px dashed var(--line-strong);border-radius:10px;padding:16px;font-size:13.5px}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:10px 0}
.chip{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:12.5px;color:var(--text)}
.chip b{font-weight:650;color:var(--muted)}
.regime-label{margin:10px 0 4px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.regime-note{color:var(--muted);font-size:13px}
.badge{display:inline-flex;align-items:center;border-radius:999px;padding:3px 9px;font-size:11.5px;font-weight:700;white-space:nowrap;letter-spacing:.01em}
.badge.role-challenger{background:#11233F;color:#9DC4FF;border:1px solid #24416A}
.badge.role-benchmark{background:#1A2231;color:#C2CFE1;border:1px solid #2E3C52}
.badge.regime{background:#102A2B;color:#6EE7E0;border:1px solid #1F4A4C}
.badge.ev-strong{background:#0F2A24;color:#6EE7C0;border:1px solid #1E5144}
.badge.ev-mid{background:#231B3F;color:#C4B5FD;border:1px solid #40316E}
.badge.ev-weak{background:#2B141B;color:#FFA3B0;border:1px solid #5A2633}
.badge.ev-na{background:#1A2231;color:#B8C7DB;border:1px solid #2E3C52}
.num{font-variant-numeric:tabular-nums}
.pos{color:var(--pos);font-weight:650}.neg{color:var(--neg);font-weight:650}
.num.na{color:var(--muted)}
.flag{font-size:11.5px;color:#FFB3A6;font-weight:650}
.flag-line{display:inline-block;background:var(--surface-2);border:1px solid var(--line);border-radius:6px;padding:2px 8px;margin:2px 4px 2px 0;font-size:12px}
.tbl-scroll{overflow-x:auto;margin:10px 0 20px;-webkit-overflow-scrolling:touch;border:1px solid var(--line);border-radius:12px;background:var(--surface);box-shadow:0 1px 0 rgba(255,255,255,.02) inset}
table{border-collapse:collapse;min-width:760px;width:100%;font-size:13px}
table th,table td{text-align:right;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}
table tr:last-child td{border-bottom:0}
table th{font-weight:700;color:var(--muted);white-space:nowrap;position:sticky;top:0;background:#111A29;font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;border-bottom:1px solid var(--line-strong)}
table tbody tr:hover td{background:#101827}
table td:first-child,table th:first-child{text-align:left;min-width:220px}
table.alt th{text-transform:none;letter-spacing:.02em;font-size:11px}
.pflabel{font-weight:650;color:var(--ink)}
.pid{font-family:var(--font-mono);font-size:11.5px;color:var(--muted)}
.alloc{margin:8px 0 6px;max-width:760px}
.alloc .bar{height:8px;border-radius:4px;overflow:hidden;width:100%;margin:4px 0;background:#1A2638}
.alloc .seg{display:block;height:100%;border-radius:2px}
.alloc-key{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:var(--muted)}
.kitem{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.sw{width:9px;height:9px;border-radius:50%;display:inline-block}
.allocrow,.sigcard{border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:12px 0;background:var(--surface)}
.alloclab{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline}
.rule{background:var(--surface-2);border:1px solid var(--line);border-left:3px solid var(--accent);padding:10px 13px;margin:8px 0;font-size:13.5px;border-radius:0 8px 8px 0}
.sigcard .tbl-scroll{margin:8px 0 0}
.ev{display:inline-block;margin-top:4px}
.inv{background:#2A141B;border:1px solid #5A2633;border-radius:10px;padding:9px 12px;font-size:13px;margin:8px 0;color:#FFC2CA}
footer{margin-top:48px;color:var(--faint);font-size:12px;border-top:1px solid var(--line);padding-top:18px}
table.cost th,table.cost td{text-align:left;min-width:0}
table.feat th,table.feat td{min-width:0;white-space:nowrap}
table.feat td:first-child,table.feat th:first-child{min-width:110px}
table.alt th,table.alt td{white-space:nowrap;text-align:right}
table.alt th:first-child,table.alt td:first-child{text-align:left;white-space:normal}
table.alt.qa th,table.alt.qa td{text-align:left;white-space:normal}
table.alt.qa{min-width:0}
table.alt.aipf th:nth-child(2),table.alt.aipf td:nth-child(2){text-align:left}
table.alt.aipf th:nth-child(9),table.alt.aipf td:nth-child(9){text-align:left;white-space:normal;min-width:300px}
table.alt.aipf td:first-child{min-width:230px}
table.qa{min-width:0}
table.qa td:first-child,table.qa th:first-child{min-width:140px}
svg{max-width:100%;height:auto}
.kpi-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:18px 0 22px}
.kpi{background:linear-gradient(150deg,#101A2B 0%,#0C121D 100%);border:1px solid var(--line);border-radius:12px;padding:15px 16px;min-width:0}
.kpi:first-child{border-color:#26446E;background:linear-gradient(150deg,#12213A 0%,#0C131F 100%)}
.kpi-label{font-size:10.5px;font-weight:750;letter-spacing:.11em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.kpi-value{font-size:26px;font-weight:720;letter-spacing:-.03em;color:var(--ink);font-variant-numeric:tabular-nums;line-height:1.15;overflow-wrap:anywhere}
.kpi-value.pos{color:var(--pos)}.kpi-value.neg{color:var(--neg)}
.kpi-sub{font-size:12px;color:var(--muted);margin-top:6px;line-height:1.4}
@media(max-width:1100px){
  .app{grid-template-columns:minmax(0,1fr);gap:0;padding:0 16px 44px}
  .app>*{min-width:0}
  .side{position:sticky;min-width:0;max-width:100%;top:62px;z-index:20;height:auto;width:auto;border-right:0;border-bottom:1px solid var(--line);background:rgba(6,8,13,.92);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);margin:0 -16px;padding:6px 16px;overflow-x:auto;overflow-y:hidden}
  .nav{flex-direction:row;align-items:center;gap:4px;padding:2px 0;width:max-content}
  .nav-group{display:contents}
  .nav-group-title{display:none}
  .nav a{min-height:44px;padding:0 12px;font-size:13px}
  .top{padding-top:22px}
  .kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:700px){
  .langbar{padding:8px 14px;min-height:56px;gap:8px}
  .langbar .ltag{display:none}
  .langbar .lname{font-size:15px}
  .app{padding:0 12px 36px}
  .side{top:56px;margin:0 -12px;padding:4px 12px;max-width:none}
  .bilingual .side{top:56px}
  .top{padding-top:18px}
  .brand-big{font-size:26px}
  .eyebrow{font-size:10.5px}
  .hrow{align-items:flex-start;flex-direction:column;gap:10px}
  .asof{font-size:11.5px;white-space:normal}
  h2{font-size:19px;margin-top:32px;padding-top:14px}
  h3{font-size:14.5px}
  .kpi-grid{grid-template-columns:1fr;gap:10px}
  .kpi-value{font-size:23px}
  .nav a{padding:0 10px}
  .tbl-scroll{margin:8px 0 16px}
}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important;animation:none!important}}
@media print{.langbar,.side{display:none}.app{display:block}body{background:#fff;color:#111}}
.bilingual .top .brand-mark{display:none}
.single .side-brand{display:flex}
.demo-banner>span:last-child,.banner>span:last-child{min-width:0;overflow-wrap:anywhere}
.top,.hrow,.brand-wrap{min-width:0}

"""

def _body(root, lang="hu", id_prefix="", demo=False):
    """Body fragment (app shell + terminal content + footer) for one language."""
    lang = _lang(lang)
    paper = load_paper(root); reg = load_regime(root); alt = load_alternatives(root); research = load_research(root)
    series = nav_series(root)
    gen_t = paper.get("generated", t("no_data", lang)); asof = paper.get("data_asof", t("no_data", lang))
    days_max = max([len(s["ys"]) for s in series]) if series else 0
    p = id_prefix
    nav_inner = ""
    for gkey, links in NAV_GROUPS:
        nav_inner += f'<div class="nav-group"><div class="nav-group-title">{esc(t(gkey, lang))}</div>' + "".join(
            f'<a href="#{p}{a}">{esc(t(k, lang))}</a>' for a, k in links) + "</div>"
    nav = (f'<nav class="nav" aria-label="{esc(t("nav_aria", lang))}">' + nav_inner + "</nav>")
    demo_html = f'<div class="demo-banner" role="note"><span class="demo-badge">{esc(t("demo_badge", lang))}</span> <span>{esc(t("demo_banner", lang))}</span></div>' if demo else ""
    banner = f'<div class="banner" role="status"><span class="banner-ic" aria-hidden="true">!</span> <span>{esc(t("banner", lang))}</span></div>'
    header = (f'<header class="top"><div class="hrow"><div class="brand-wrap">{BRAND_MARK}<div><div class="eyebrow">{esc(t("terminal_eyebrow", lang))}</div>'
              f'<h1 class="brand-big">{esc(t("terminal_title", lang))}</h1></div></div>'
              f'<div class="asof">{esc(t("asof_line", lang).format(asof=fmt_date(asof, lang), gen=fmt_datetime(gen_t, lang)))}</div></div>'
              + demo_html + banner + "</header>"
              + f'<div class="gen">{esc(t("version_line", lang).format(version=VERSION, release=pick(paper, "release", lang, RELEASE) or RELEASE))}</div>')

    nav_title = t("nav_chart_title", lang) + (t("nav_chart_title_days", lang).format(days=fmt_num(days_max, 0, lang)) if days_max and days_max > 0 else "")
    secs = []
    secs.append(section_overview(root, paper, lang, p) + section_regime(reg, lang, p))
    secs.append(section_ranklist(paper, research, lang, p))
    secs.append(section_mini("nav-chart", nav_title, series, t("nav_chart_note", lang), lang, p))
    secs.append(section_history(paper, research, root, lang, p))
    secs.append(section_alloc(paper, lang, p))
    secs.append(section_signal(paper, root, lang, p))
    secs.append(section_costs(paper, research, root, lang, p))
    secs.append(section_alternatives(alt, lang, p))
    secs.append(section_lab(root, lang, p))
    secs.append(section_watchlist(root, lang, p))
    secs.append(section_ai(root, lang, p))
    secs.append(section_ai_portfolios(root, lang, p, demo=demo))
    secs.append(section_plan(root, lang, p))
    secs.append(section_wealth(root, lang, p))
    secs.append(section_suspended(paper, research, lang, p))
    secs.append(section_status(root, lang, p, demo=demo))
    secs.append(section_method(research, lang, p))

    foot = f"<footer><p>{esc(t('footer', lang).format(gen=fmt_datetime(gen_t, lang), version=VERSION))}</p></footer>"
    return (f'<a class="skip" href="#{p}attekintes">{esc(t("skip_link", lang))}</a>\n'
            f'<div class="app">\n<aside class="side"><div class="side-brand">{BRAND_MARK}<span>{esc(t("brand_name", lang))}</span></div>{nav}</aside>\n'
            f'<main id="{p}main">\n' + header + "\n" + "\n".join(secs) + "\n" + foot + "\n</main>\n</div>")

def build_page(root, lang="hu", demo=False):
    lang = _lang(lang)
    doc = (f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">'
           f'<link rel="icon" href="{FAVICON}">'
           f'<meta name="generator" content="BIA Engine dashboard">\n<meta name="color-scheme" content="dark">\n'
           f'<title>{esc(t("page_title", lang))}</title>\n<style>{CSS}</style>\n</head>\n<body class="single">\n'
           + _body(root, lang, "", demo)
           + "\n</body>\n</html>\n")
    return doc

BILINGUAL_JS = """
(function(){
  var panes={en:document.getElementById('pane-en'),hu:document.getElementById('pane-hu')};
  var buttons=[].slice.call(document.querySelectorAll('[data-set-lang]'));
  var DEFAULT_LANG=__DEFAULT_LANG__;
  function setLang(l,updateUrl){
    if(!panes[l]){l=DEFAULT_LANG;}
    Object.keys(panes).forEach(function(k){ if(panes[k]){panes[k].hidden=(k!==l);} });
    document.documentElement.lang=l;
    buttons.forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-set-lang')===l));});
    try{localStorage.setItem('bia-lang',l);}catch(e){}
    var m=/^#(en|hu)-(.+)$/.exec(window.location.hash||'');
    if(m){ window.location.hash='#'+l+'-'+m[2]; }
    if(updateUrl){ try{ var u=new URL(window.location.href); u.searchParams.set('lang',l); history.replaceState(null,'',u); }catch(e){} }
  }
  buttons.forEach(function(b){ b.addEventListener('click',function(){ setLang(b.getAttribute('data-set-lang'),true); }); });
  var init=null;
  try{ init=new URLSearchParams(window.location.search).get('lang'); }catch(e){}
  if(init!=='en'&&init!=='hu'){ try{ init=localStorage.getItem('bia-lang'); }catch(e){} }
  if(init!=='en'&&init!=='hu'){ init=DEFAULT_LANG; }
  setLang(init,false);
})();
"""

def render_bilingual(root=None, default_lang="en", demo=False):
    """Single HTML document with EN and HU panes (rendered by the same generator) and an EN/HU selector.
    English is the visible default; the selection persists in URL (?lang=) and localStorage."""
    from .paths import HOME
    root = root or str(HOME)
    default_lang = default_lang if default_lang in LANGS else "en"
    try:
        en_body = _body(root, "en", "en-", demo)
        hu_body = _body(root, "hu", "hu-", demo)
        bar = ('<header class="langbar"><div class="lm">' + BRAND_MARK +
               f'<span class="lname">{esc(t("brand_name", default_lang))}</span><span class="ltag">{esc(t("brand_tagline", default_lang))}</span>'
               + (f'<span class="demo-badge">{esc(t("demo_badge", default_lang))}</span>' if demo else "")
               + f'</div><div class="lang-switch" role="group" aria-label="{esc(t("lang_switch_aria", default_lang))}">'
               f'<button type="button" class="lang-btn" data-set-lang="en" aria-pressed="{"true" if default_lang == "en" else "false"}">EN</button>'
               f'<button type="button" class="lang-btn" data-set-lang="hu" aria-pressed="{"true" if default_lang == "hu" else "false"}">HU</button>'
               '</div></header>')
        return (f'<!DOCTYPE html>\n<html lang="{default_lang}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">'
                f'<link rel="icon" href="{FAVICON}">'
                f'<meta name="generator" content="BIA Engine dashboard (bilingual)">\n<meta name="color-scheme" content="dark">\n'
                f'<title>{esc(t("page_title", default_lang))}</title>\n<style>{CSS}</style>\n</head>\n<body class="bilingual">\n'
                + bar + "\n"
                + f'<div id="pane-en" class="lang-pane" lang="en"{" hidden" if default_lang != "en" else ""}>\n{en_body}\n</div>\n'
                + f'<div id="pane-hu" class="lang-pane" lang="hu"{" hidden" if default_lang != "hu" else ""}>\n{hu_body}\n</div>\n'
                + f"<script>{BILINGUAL_JS.replace('__DEFAULT_LANG__', json.dumps(default_lang))}</script>\n</body>\n</html>\n")
    except Exception:
        msg = t("no_data", default_lang)
        return f'<!DOCTYPE html>\n<html lang="{default_lang}"><head><meta charset="utf-8"><link rel="icon" href="{FAVICON}"><title>BIA Engine – {esc(msg)}</title></head><body><p>{esc(msg)}</p></body></html>'

def render(root=None, lang="hu", demo=False):
    """Full HTML document as a string in one language (Hungarian default preserves Pi production). Never raises."""
    from .paths import HOME
    root = root or str(HOME)
    try:
        return build_page(root, lang, demo)
    except Exception:
        lang = _lang(lang)
        msg = t("no_data", lang)
        return f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"><link rel="icon" href="{FAVICON}"><title>BIA Engine – {esc(msg)}</title></head><body><p>{esc(msg)}</p></body></html>'

def main(argv=None):
    ap = argparse.ArgumentParser(description="Render the static BIA Engine dashboard.")
    ap.add_argument("--home", default=None, help="BIA_V9_HOME data root (default: env BIA_V9_HOME or BIA_V9_HOME path)")
    ap.add_argument("--out", default=None, help="output HTML path (default: <home>/site/index.html)")
    ap.add_argument("--lang", default="hu", choices=["hu", "en", "bilingual"], help="hu (production default), en, or bilingual (EN default + selector)")
    ap.add_argument("--demo", action="store_true", help="show the demonstration-data banner")
    a = ap.parse_args(argv)
    from .paths import HOME
    root = a.home or os.environ.get("BIA_V9_HOME", str(HOME))
    out = a.out or os.path.join(root, "site", "index.html")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    doc = render_bilingual(root, "en", demo=a.demo) if a.lang == "bilingual" else render(root, a.lang, demo=a.demo)
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"BIA Engine dashboard written: {out} ({len(doc)} bytes, lang={a.lang})")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
