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

def _short_label(label, pid=""):
    s = str(label or pid)
    if " – " in s:
        s = s.rsplit(" – ", 1)[-1]
    return s if len(s) <= 38 else s[:35].rstrip() + "…"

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
    """Returns [(date_str, nav_float), ...] from state/<pid>/nav.csv.
    Handles both ',nav' / 'date,nav' headers and headerless files without dropping real rows."""
    try:
        p = os.path.join(root, "state", pid, "nav.csv")
        with open(p, encoding="utf-8") as f:
            rows = []
            for r in csv.reader(f):
                if len(r) < 2:
                    continue
                d = r[0].strip()
                if not d:
                    continue
                try:
                    v = float(r[1])
                except (TypeError, ValueError):
                    continue
                rows.append((d, v))
        return rows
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
    "CSPX.L": "#A78BFA", "EIMI.L": "#2DD4BF", "IDTL.L": "#FBBF24", "IGLN.L": "#F59E0B",
    "ICOM.L": "#FB923C", "IWDP.L": "#60A5FA", "CBU7.L": "#FBBF24", "IMEU.L": "#818CF8",
}
CASH_COLOR = "#64748B"
SERIES_PALETTE = ["#5C9DFF", "#A78BFA", "#2DD4BF", "#FBBF24", "#F472B6", "#34D399", "#FB923C", "#60A5FA",
                  "#C084FC", "#22D3EE", "#FCD34D", "#FF7A8A", "#93C5FD", "#6EE7C0", "#FDBA74", "#E879F9"]

def asset_color(a):
    if a in ASSET_COLORS:
        return ASSET_COLORS[a]
    h = 0
    for ch in str(a):
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return SERIES_PALETTE[h % len(SERIES_PALETTE)]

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
    cash_names = {t("cash_label", lang), t("aipf_cash_part", lang)}
    for name, w in items:
        pct = max(0.0, float(w)) * 100.0
        col = CASH_COLOR if name in cash_names else asset_color(name)
        style = f"background:{col}; "
        title = f"{esc(name)} {esc(fmt_num(pct, 1, lang))}%"
        segs.append(f'<span class="seg" style="{style}width:{pct:.2f}%" title="{title}"></span>')
    out = f'<div class="alloc" role="img" aria-label="{esc(t("alloc_aria", lang))}' + ", ".join(
        f"{esc(name)} {esc(fmt_pct(w, 1, lang))}" for name, w in items) + '"><div class="bar" style="display:flex;gap:2px">' + " ".join(segs) + "</div>"
    legend = '<div class="alloc-key">' + " ".join(
        f'<span class="kitem"><span class="sw" style="background:{CASH_COLOR if name in cash_names else asset_color(name)}"></span>{esc(name)} {esc(fmt_pct(w, 1, lang))}</span>'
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
    """Actual NAV histories: paper portfolios plus AI portfolios. Values stay raw; ys is indexed to 100."""
    out = []
    seen = set()

    def add(pid, p, role, raw_label):
        if pid in seen:
            return
        nav = load_nav(pid, root)
        if not nav:
            nav = [(d, v) for d, v in p.get("nav_tail", []) or []]
        if not nav:
            return
        base = nav[0][1]
        if not base:
            return
        seen.add(pid)
        out.append({"id": pid, "label": raw_label, "role": role,
                    "dates": [str(d) for d, _ in nav], "raw": [float(v) for _, v in nav],
                    "ys": [v / base * 100.0 for _, v in nav]})

    paper = load_paper(root)
    for pid, p in (paper.get("portfolios", {}) or {}).items():
        add(pid, p, p.get("role", ""), p.get("label", pid))
    ai_doc = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}
    for pid, p in (ai_doc.get("portfolios", {}) or {}).items():
        if isinstance(p, dict):
            add(pid, p, "ai_challenger", _aipf_label(pid, p, "hu"))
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

def _sort_th(label, key, lang, numeric=True, default_asc=False):
    return (f'<th data-sort-key="{esc(key)}" data-sort-type="{"num" if numeric else "text"}" aria-sort="none">'
            f'<button type="button" class="sort-btn" data-sort-key="{esc(key)}" aria-label="{esc(t("sort_aria", lang).format(col=t(label, lang)))}">'
            f'{esc(t(label, lang))}<span class="sort-ind" aria-hidden="true"></span></button></th>')

def section_ranklist(paper, research, lang="hu", id_prefix="", root=None):
    lang = _lang(lang); sid = id_prefix + "ranglista"
    portfolios = paper.get("portfolios", {}) or {}
    ho = research.get("holdout", {}) or {}
    ai_pf = {}
    if root is not None:
        ai_doc = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}
        ai_pf = ai_doc.get("portfolios", {}) or {}
    rows = []
    for pid, p in sorted(portfolios.items(), key=lambda kp: (-(kp[1].get("ret_since_start") or 0), kp[0])):
        label = _pf_label(pid, p, lang)
        is_bench = p.get("role") == "benchmark"
        group = "benchmark" if is_bench else "quant"
        ev = ""
        if p.get("role") == "challenger":
            low = ho.get(f"{pid}|low|500000", {})
            cash = ho.get("B_cash_HUF|low|500000", {})
            world = ho.get("B_world_eq_proxy|low|500000", {})
            b, title = evidence_badge(low.get("sharpe"), low.get("cagr"), cash, world.get("sharpe"), world.get("cagr"), lang)
            ev = f'<span class="ev" title="{esc(title)}">{b}</span>'
        role_txt = t("type_bench" if is_bench else "type_quant", lang)
        cell = (f'<span class="type-pill type-{group}">{esc(role_txt)}</span> <span class="pflabel">{esc(label)}</span> <span class="pmut pid">{esc(pid)}</span>'
                f'<div class="pmut">{esc(_pf_hyp(pid, p, lang))}</div>')
        days = p.get("days") or 0
        pnl = float(p.get("nav") or 0) - float(p.get("capital") or 0)
        pnl_html = f'<span class="num {"pos" if pnl > 0 else ("neg" if pnl < 0 else "")}">{esc(("+" if pnl > 0 else "") + fmt_huf(pnl, lang))}</span>'
        cost_drag = p.get("cost_drag_pa")
        cost_html = f'<span class="num">{esc(t("costs_pa_model", lang).format(pct=fmt_pct(cost_drag, 1, lang)))}</span>'
        if p.get("blocked"):
            st_txt = t("status_blocked", lang) + f" · {str(p.get('blocked'))[:80]}"
        elif days < 30:
            st_txt = t("status_warmup_days", lang).format(days=fmt_num(days, 0, lang))
        else:
            st_txt = t("status_active", lang)
        st_html = f'<div class="wrap">{esc(st_txt)}</div>' + (f'<div>{ev}</div>' if ev else "")
        rows.append((group, [
            cell,
            f'<span class="num">{esc(fmt_huf(p.get("nav"), lang))}</span>',
            pnl_html,
            _signed_pct(p.get("ret_since_start"), 1, lang),
            _signed_pct(p.get("maxdd"), 1, lang),
            cost_html,
            f'<span class="num">{esc(fmt_pct(p.get("cash_weight"), 1, lang))}</span>',
            f'<span class="num">{esc(fmt_num(days, 0, lang))}</span>',
            st_html,
        ], {"nav": float(p.get("nav") or 0), "pnl": pnl, "ret": float(p.get("ret_since_start") or 0),
            "maxdd": float(p.get("maxdd") or 0), "costs": float(cost_drag or 0), "cash": float(p.get("cash_weight") or 0), "days": float(days),
            "portfolio": f"{label} {pid}".lower(), "type": role_txt.lower(), "status": st_txt.lower()}))
    for pid, p in sorted(ai_pf.items(), key=lambda kp: (-(kp[1].get("ret_since_start") or 0), kp[0])):
        if not isinstance(p, dict):
            continue
        label = _aipf_label(pid, p, lang)
        group = "ai"
        days = p.get("days") or 0
        pnl = float(p.get("nav") or 0) - float(p.get("capital") or 0)
        w = p.get("weights") or {}
        alloc = " · ".join(f"{k} {fmt_pct(v, 0, lang)}" for k, v in sorted(w.items(), key=lambda kv: (-float(kv[1]), str(kv[0])))[:4])
        sub = (alloc + " · " + t("aipf_cash_part", lang) + " " + fmt_pct(p.get("cash_weight"), 0, lang)) if w else t("aipf_cash_only", lang)
        cell = (f'<span class="type-pill type-ai">{esc(t("type_ai", lang))}</span> <span class="pflabel">{esc(label)}</span> <span class="pmut pid">{esc(pid)}</span>'
                f'<div class="pmut">{esc(_aipf_model(p, lang))} · {esc(sub)}</div>')
        cost_huf = p.get("cost_total_huf")
        cost_pct = float(cost_huf) / float(p.get("capital") or 500000) if not _is_missing(cost_huf) and p.get("capital") else None
        cost_html = (f'<span class="num">{esc(fmt_huf(cost_huf, lang))}</span><div class="pmut">{esc(fmt_pct(cost_pct, 2, lang))}</div>'
                     if cost_pct is not None else esc(t("no_data", lang)))
        pend = str(p.get("pending_decision_data_asof") or "")
        if p.get("blocked"):
            st_txt = t("aipf_blocked", lang).format(why=str(p.get("blocked")))
        elif pend:
            st_txt = t("status_pending", lang).format(date=pend)
        elif days < 30:
            st_txt = t("status_warmup_days", lang).format(days=fmt_num(days, 0, lang))
        else:
            st_txt = t("status_held", lang)
        rows.append((group, [
            cell,
            f'<span class="num">{esc(fmt_huf(p.get("nav"), lang))}</span>',
            f'<span class="num {"pos" if pnl > 0 else ("neg" if pnl < 0 else "")}">{esc(("+" if pnl > 0 else "") + fmt_huf(pnl, lang))}</span>',
            _signed_pct(p.get("ret_since_start"), 2, lang),
            _signed_pct(p.get("maxdd"), 2, lang),
            cost_html,
            f'<span class="num">{esc(fmt_pct(p.get("cash_weight"), 1, lang))}</span>',
            f'<span class="num">{esc(fmt_num(days, 0, lang))}</span>',
            f'<div class="wrap">{esc(st_txt)}</div>',
        ], {"nav": float(p.get("nav") or 0), "pnl": pnl, "ret": float(p.get("ret_since_start") or 0),
            "maxdd": float(p.get("maxdd") or 0), "costs": float(cost_pct or 0), "cash": float(p.get("cash_weight") or 0), "days": float(days),
            "portfolio": f"{label} {pid}".lower(), "type": t("type_ai", lang).lower(), "status": st_txt.lower()}))
    if not rows:
        return sec_header(sid, t("rank_title", lang)) + _na(lang)
    counts = {"all": len(rows), "ai": sum(1 for g, _, _ in rows if g == "ai"), "quant": sum(1 for g, _, _ in rows if g == "quant"),
              "benchmark": sum(1 for g, _, _ in rows if g == "benchmark")}
    fkey = {"all": "rank_filter_all", "ai": "rank_filter_ai", "quant": "rank_filter_quant", "benchmark": "rank_filter_bench"}
    filters = (f'<div class="filters" role="group" aria-label="{esc(t("rank_filter_aria", lang))}">'
               + "".join(f'<button type="button" class="filter-btn" data-filter="{k}" aria-pressed="{"true" if k == "all" else "false"}">'
                         f'{esc(t(fkey[k], lang))}'
                         f'<span class="fcount">{fmt_num(counts[k], 0, lang)}</span></button>'
                         for k in ("all", "ai", "quant", "benchmark"))
               + "</div>")
    body = []
    for group, cells, vals in rows:
        ds = " ".join(f'data-sort-{k}="{esc(v)}"' for k, v in vals.items())
        tds = "".join(f"<td>{c}</td>" for c in cells)
        body.append(f'<tr data-group="{esc(group)}" {ds}>{tds}</tr>')
    head = (_sort_th("th_portfolio", "portfolio", lang, numeric=False)
            + _sort_th("th_nav_huf", "nav", lang)
            + _sort_th("col_pnl", "pnl", lang)
            + _sort_th("th_ret_since", "ret", lang)
            + _sort_th("th_maxdd", "maxdd", lang)
            + _sort_th("col_costs", "costs", lang)
            + _sort_th("th_cash", "cash", lang)
            + _sort_th("th_days", "days", lang)
            + _sort_th("col_status", "status", lang, numeric=False))
    table = (f'<div class="tbl-scroll" tabindex="0"><table class="rank sortable" data-sortable>'
             f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')
    out = sec_header(sid, t("rank_title", lang), esc(t("rank_lead", lang)))
    out += f'<p class="legend-note">{esc(t("rank_scope_note", lang))}</p>'
    out += filters + table
    out += f'<details class="disclose"><summary>{esc(t("rank_legend_summary", lang))}</summary><div class="legend-note">{t("rank_legend_html", lang)}</div></details>'
    return out

def _chart_series_payload(root, series, lang):
    """Localized, self-contained chart data. No missing values are synthesized."""
    paper = load_paper(root)
    ai_doc = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}
    pf = paper.get("portfolios", {}) or {}
    aipf = ai_doc.get("portfolios", {}) or {}
    items = []
    for i, s in enumerate(series):
        pid = s["id"]
        if pid in aipf and isinstance(aipf[pid], dict):
            label = _aipf_label(pid, aipf[pid], lang)
            kind = "ai"
        else:
            label = _pf_label(pid, pf.get(pid, {}), lang)
            kind = "benchmark" if s.get("role") == "benchmark" else "quant"
        items.append({"id": pid, "label": label, "role": s.get("role", ""), "kind": kind,
                      "color": SERIES_PALETTE[i % len(SERIES_PALETTE)],
                      "dates": s["dates"], "nav": s["raw"]})

    def ret(s):
        return (s["raw"][-1] / s["raw"][0] - 1.0) if s.get("raw") and s["raw"][0] else -9.0

    ai = [s for s in series if s.get("role") == "ai_challenger"]
    bench = [s for s in series if s.get("role") == "benchmark"]
    quant = [s for s in series if s.get("role") not in ("benchmark", "ai_challenger")]
    chosen = []
    if any(len(s["raw"]) >= 5 for s in ai):
        chosen += [s["id"] for s in ai]
        chosen += [b for b in ("B_vwce", "B_60_40", "B_world_eq_proxy") if b in {x["id"] for x in bench}]
    else:
        top_q = sorted(quant, key=lambda s: (-(len(s["raw"])), -ret(s), s["id"]))[:3]
        chosen += [s["id"] for s in top_q]
        for b in ("B_world_eq_proxy", "B_vwce", "B_60_40"):
            if b in {x["id"] for x in bench} and b not in chosen:
                chosen.append(b)
                break
        for b in ("B_60_40", "B_cash_HUF"):
            if b in {x["id"] for x in bench} and b not in chosen:
                chosen.append(b)
                break
    for s in series:
        if len(chosen) >= min(5, len(series)):
            break
        if s["id"] not in chosen:
            chosen.append(s["id"])
    chosen = [s["id"] for s in series if s["id"] in set(chosen)]
    return {
        "lang": lang,
        "series": items,
        "default_selected": chosen,
        "metric_labels": {"return": t("perf_metric_return", lang), "nav": t("perf_metric_nav", lang), "dd": t("perf_metric_dd", lang)},
        "range_labels": {"10D": t("perf_range_10", lang), "30D": t("perf_range_30", lang), "60D": t("perf_range_60", lang), "all": t("perf_range_all", lang)},
        "range_unavailable": t("perf_range_unavailable", lang),
        "chart_title": t("perf_chart_title", lang),
        "obs_range": t("perf_obs_range", lang),
        "no_data": t("perf_no_data", lang),
        "bench_note": t("perf_bench_dashed", lang),
        "date_prefix": "date_",
    }

def section_performance(root, series, lang="hu", id_prefix=""):
    """Interactive performance chart rendered as SVG in the browser, with a static server-rendered fallback."""
    lang = _lang(lang); sid = id_prefix + "nav-chart"; p = id_prefix
    out = sec_header(sid, t("perf_title", lang), esc(t("perf_lead", lang)))
    if not series:
        return out + '<div class="chart-card">' + build_nav_svg(series, lang) + f"<p class=\"mut\">{esc(t('perf_no_data', lang))}</p></div>"
    payload = _chart_series_payload(root, series, lang)
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    max_days = max(len(s["dates"]) for s in series)
    default_set = set(payload["default_selected"])
    default_series = [it for it in payload["series"] if it["id"] in default_set]
    default_dates = sorted({d for it in default_series for d in it["dates"]})
    first_date, last_date = (default_dates[0], default_dates[-1]) if default_dates else ("", "")
    date_count = len(default_dates)
    series_count = len(default_series)
    metric_btns = "".join(
        f'<button type="button" class="seg-btn" data-metric="{k}" aria-pressed="{"true" if k == "return" else "false"}">{esc(t("perf_metric_" + k, lang))}</button>'
        for k in ("return", "nav", "dd"))
    range_btns = "".join(
        f'<button type="button" class="seg-btn" data-range="{r}" aria-pressed="{"true" if r == "all" else "false"}">{esc(t({"10D": "perf_range_10", "30D": "perf_range_30", "60D": "perf_range_60", "all": "perf_range_all"}[r], lang))}</button>'
        for r in ("10D", "30D", "60D", "all"))
    preset_btns = "".join(
        f'<button type="button" class="seg-btn" data-preset="{k}" aria-pressed="{"true" if k == "featured" else "false"}">{esc(t("perf_preset_" + k, lang))}</button>'
        for k in ("featured", "ai", "bench", "all"))
    legend_btns = "".join(
        f'<button type="button" class="legend-btn" data-series="{esc(it["id"])}" aria-pressed="true"><span class="lg-line" style="background:{esc(it["color"])}"></span>{esc(it["label"])}</button>'
        for it in payload["series"])
    note = ""
    if max_days < 60:
        note = f'<p class="warn-note">{esc(t("nav_chart_short_warn", lang).format(days=fmt_num(max_days, 0, lang)))}</p>'
    out += (
        f'<div class="chart-card" data-chart-card data-prefix="{esc(p)}">'
        f'<div class="chart-toolbar">'
        f'<div class="chart-control"><span class="ctl-label" id="{p}metric-label">{esc(t("perf_metric_aria", lang))}</span>'
        f'<div class="seg" role="group" aria-labelledby="{p}metric-label">{metric_btns}</div></div>'
        f'<div class="chart-control"><span class="ctl-label" id="{p}range-label">{esc(t("perf_range_aria", lang))}</span>'
        f'<div class="seg" role="group" aria-labelledby="{p}range-label">{range_btns}</div></div>'
        f'<div class="chart-control"><span class="ctl-label" id="{p}preset-label">{esc(t("perf_preset_aria", lang))}</span>'
        f'<div class="seg" role="group" aria-labelledby="{p}preset-label">{preset_btns}</div></div>'
        f'</div>'
        f'<div class="chart-legend" role="group" aria-label="{esc(t("perf_legend_aria", lang))}">{legend_btns}</div>'
        f'<div class="chart-wrap" id="{p}chart-wrap" tabindex="0" role="group" aria-label="{esc(t("perf_chart_title", lang).format(metric=t("perf_metric_return", lang), range=t("perf_range_all", lang)))}">'
        f'<div class="chart-tooltip" id="{p}chart-tooltip" hidden></div>'
        f'<div class="chart-svg" id="{p}chart-svg">{build_nav_svg(series, lang)}</div>'
        f'</div>'
        f'<div class="chart-foot"><span id="{p}chart-meta">{esc(t("perf_obs_range", lang).format(dates=fmt_num(date_count, 0, lang), series=fmt_num(series_count, 0, lang), start=fmt_date(first_date, lang), end=fmt_date(last_date, lang)))}</span>'
        f'<span>{esc(t("perf_bench_dashed", lang))}</span><span>{esc(t("perf_hover_hint", lang))}</span></div>'
        + note +
        f'<script type="application/json" id="{p}chart-data">{blob}</script>'
        f'</div>'
    )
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

def _risk_viz(paper, root, lang):
    """Compact, real-data risk and cost visual panels for the Risk & Costs view."""
    ai_doc = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}
    pf = dict(paper.get("portfolios", {}) or {})
    aipf = ai_doc.get("portfolios", {}) or {}
    rows = []
    for pid, q in pf.items():
        if not isinstance(q, dict):
            continue
        targets = q.get("current_targets") or {}
        largest = max([(float(v), str(k)) for k, v in targets.items() if not _is_missing(v)] or [(0.0, "")])
        rows.append({"id": pid, "label": _short_label(_pf_label(pid, q, lang), pid),
                     "cost": float(q.get("cost_drag_pa") or 0), "dd": float(q.get("maxdd") or 0),
                     "cash": float(q.get("cash_weight") or 0), "conc": largest[0], "asset": largest[1]})
    for pid, q in aipf.items():
        if not isinstance(q, dict):
            continue
        cap = float(q.get("capital") or 0)
        cost = (float(q.get("cost_total_huf") or 0) / cap) if cap else 0.0
        targets = q.get("weights") or {}
        largest = max([(float(v), str(k)) for k, v in targets.items() if not _is_missing(v)] or [(0.0, "")])
        rows.append({"id": pid, "label": _short_label(_aipf_label(pid, q, lang), pid),
                     "cost": cost, "dd": float(q.get("maxdd") or 0), "cash": float(q.get("cash_weight") or 0),
                     "conc": largest[0], "asset": largest[1]})
    if not rows:
        return ""

    def panel(title, key, fmt, color, width_fn):
        data = sorted(rows, key=lambda r: (-abs(float(r[key] or 0)), r["id"]))[:8]
        mx = max([abs(float(r[key] or 0)) for r in data] or [1.0]) or 1.0
        items = []
        for r in data:
            v = float(r[key] or 0)
            w = max(2.0, min(100.0, width_fn(v, mx)))
            text = fmt(r)
            items.append(f'<li class="viz-row"><span class="viz-label">{esc(r["label"])}</span>'
                         f'<span class="viz-track"><span class="viz-bar" style="width:{w:.1f}%;background:{color}"></span></span>'
                         f'<span class="viz-val num">{esc(text)}</span></li>')
        return (f'<div class="viz-card"><h3 class="viz-title">{esc(t(title, lang))}</h3>'
                f'<ul class="viz-list">{"".join(items)}</ul></div>')

    pct1 = lambda v: fmt_pct(v, 1, lang)
    return ('<div class="viz-grid" role="group" aria-label="' + esc(t("risk_viz_aria", lang)) + '">'
            + panel("risk_viz_costs", "cost", lambda r: fmt_pct(r["cost"], 1, lang), "var(--accent)", lambda v, mx: abs(v) / mx * 100)
            + panel("risk_viz_dd", "dd", lambda r: fmt_pct(r["dd"], 1, lang), "var(--neg)", lambda v, mx: abs(v) / mx * 100)
            + panel("risk_viz_cash", "cash", lambda r: t("risk_viz_cash_txt", lang).format(pct=fmt_pct(r["cash"], 1, lang)), "var(--accent-2)", lambda v, mx: max(0.0, v) * 100)
            + panel("risk_viz_conc", "conc", lambda r: t("risk_viz_conc_txt", lang).format(asset=r["asset"] or t("no_data", lang), pct=fmt_pct(r["conc"], 1, lang)), "var(--pos)", lambda v, mx: max(0.0, v) * 100)
            + "</div>")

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
    out += _risk_viz(paper, root, lang)
    rk = _load_json(os.path.join(root, "reports", "risk_summary.json"), None)
    aipf = (_load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}).get("portfolios", {}) or {}
    if isinstance(rk, dict) and isinstance(rk.get("portfolios"), dict) and rk["portfolios"]:
        stale = rk.get("stale_since_failure")
        stale_html = ""
        if isinstance(stale, dict) and stale:
            stale_html = f'<p class="warn-note">{esc(t("risk_stale_warn", lang).format(at=stale.get("failed_at", ""), err=stale.get("error", "")))}</p>'
        rrows = []
        for pid in sorted(rk["portfolios"]):
            q = rk["portfolios"][pid]
            if not isinstance(q, dict): continue
            if pid in portfolios: label = _pf_label(pid, portfolios[pid], lang)
            elif pid in aipf: label = _aipf_label(pid, aipf[pid], lang)
            else: label = pid
            lab = f'<span class="pflabel">{esc(_short_label(label, pid))}</span>'
            if q.get("status") == "ok":
                tr = q.get("top_risk") or {}
                tr_txt = esc(t("risk_top_txt", lang).format(sym=tr.get("symbol", t("no_data", lang)), pct=fmt_pct(tr.get("share"), 0, lang))) if tr else esc(t("no_data", lang))
                rrows.append([lab, esc(fmt_pct(q.get("exposure"), 0, lang)), esc(fmt_pct(q.get("vol_ann"), 1, lang)),
                              esc(fmt_pct(q.get("var95_1d"), 2, lang)), esc(fmt_pct(q.get("cvar95_1d"), 2, lang)), tr_txt,
                              esc(fmt_num(q.get("hhi"), 2, lang)), esc(fmt_num(q.get("diversification"), 2, lang))])
            else:
                msg = t("risk_cash_only", lang) if q.get("status") == "all_cash" else t("risk_insufficient", lang)
                rrows.append([lab, esc(msg)] + [esc(t("no_data", lang))] * 6)
        if rrows:
            out += (f"<h3>{esc(t('risk_h3_portfolio', lang))}</h3>"
                    + stale_html
                    + f'<p class="lead">{t("risk_lead_portfolio", lang)}</p>'
                    + _tbl("alt", [t("th_portfolio", lang), t("th_exposure", lang), t("th_vol_ann", lang), t("th_var95", lang),
                                   t("th_cvar95", lang), t("th_top_risk", lang), t("th_hhi", lang), t("th_div", lang)], rrows))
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
    lang = _lang(lang); sid = id_prefix + "attekintes"; p = id_prefix
    pf = paper.get("portfolios", {}) or {}
    ai_doc = _load_json(os.path.join(root, "reports", "ai_portfolios.json"), {}) or {}
    ai_pf = ai_doc.get("portfolios", {}) or {}
    all_pf = list(pf.values()) + list(ai_pf.values())
    total_nav = sum(float(q.get("nav") or 0) for q in all_pf)
    total_cap = sum(float(q.get("capital") or 0) for q in all_pf)
    pnl = total_nav - total_cap
    total_ret = (pnl / total_cap) if total_cap else None
    n_all = len(all_pf) or len(pf)
    models = len([q for q in ai_pf.values() if not str(q.get("model", "")).lower().startswith("committee")])
    pending_ai = sum(1 for q in ai_pf.values() if q.get("pending_decision_data_asof"))
    validated_ai = len(ai_pf)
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
    ret_cls = "pos" if (total_ret or 0) > 0 else ("neg" if (total_ret or 0) < 0 else "")
    # Best non-benchmark portfolio across paper and AI portfolios.
    cands = []
    for k, q in pf.items():
        if q.get("role") != "benchmark" and q.get("ret_since_start") is not None:
            cands.append((float(q.get("ret_since_start") or 0), k, _short_label(_pf_label(k, q, lang), k), int(q.get("days") or 0)))
    for k, q in ai_pf.items():
        if q.get("ret_since_start") is not None:
            lbl = _aipf_model_short(q, lang) if str(q.get("model", "")).lower().startswith("committee") else _short_label(_aipf_label(k, q, lang), k)
            cands.append((float(q.get("ret_since_start") or 0), k, lbl, int(q.get("days") or 0)))
    if cands:
        b_ret, b_pid, b_label, b_days = max(cands, key=lambda x: (x[0], x[3], x[1]))
        best_val = fmt_pct(b_ret, 2, lang)
        best_state = t("ov_status_warmup", lang) if b_days < 30 else t("ov_status_experimental", lang)
        best_ans = t("ov_a2_best", lang).format(label=b_label, ret=fmt_pct(b_ret, 2, lang), days=fmt_num(b_days, 0, lang), status=best_state)
        best_sub = b_label + " · " + (t("kpi_best_warmup", lang).format(days=fmt_num(b_days, 0, lang)) if b_days < 30 else t("kpi_best_sub", lang))
        best_cls = "pos" if b_ret > 0 else ("neg" if b_ret < 0 else "")
    else:
        best_val, best_sub, best_cls, best_ans = t("no_data", lang), "", "", t("ov_a2_none", lang)
    # Recorded AI execution costs (paper legacy portfolios have no explicit cost ledger in the summary).
    cost_vals = [(k, float(q.get("cost_total_huf"))) for k, q in ai_pf.items() if not _is_missing(q.get("cost_total_huf"))]
    total_cost = sum(v for _, v in cost_vals) if cost_vals else None
    if total_cost is not None and total_cap:
        cost_ans = t("ov_a4_cost", lang).format(cost=fmt_huf(total_cost, lang), pct=fmt_pct(total_cost / total_cap, 2, lang))
    else:
        cost_ans = t("ov_a4_cost_none", lang)
    # Deepest individual drawdown.
    dd_vals = []
    for k, q in pf.items():
        if not _is_missing(q.get("maxdd")):
            dd_vals.append((float(q.get("maxdd")), k, _pf_label(k, q, lang)))
    for k, q in ai_pf.items():
        if not _is_missing(q.get("maxdd")):
            dd_vals.append((float(q.get("maxdd")), k, _aipf_label(k, q, lang)))
    if dd_vals:
        worst_dd, worst_dd_pid, worst_dd_label = min(dd_vals, key=lambda x: (x[0], x[1]))
        dd_val, dd_cls = fmt_pct(worst_dd, 1, lang), ("neg" if worst_dd < 0 else "")
        dd_sub = t("kpi_maxdd_sub", lang) + " · " + worst_dd_pid
        risk_ans = t("ov_a5", lang).format(dd=fmt_pct(worst_dd, 1, lang), label=worst_dd_label)
    else:
        dd_val, dd_sub, dd_cls, risk_ans = t("no_data", lang), "", "", t("ov_a5_none", lang)
    if ai_pf:
        ai_val = t("kpi_ai_status_val", lang).format(pending=fmt_num(pending_ai, 0, lang), validated=fmt_num(validated_ai, 0, lang))
        ai_sub = t("kpi_ai_status_sub", lang).format(n=fmt_num(models, 0, lang))
        ai_cls = "warn" if pending_ai else "pos"
        ai_ans = t("ov_a3", lang).format(pending=fmt_num(pending_ai, 0, lang), validated=fmt_num(validated_ai, 0, lang))
    else:
        ai_val, ai_sub, ai_cls, ai_ans = t("no_data", lang), "", "", t("ov_a3_none", lang)
    pc = _load_json(os.path.join(root, "reports", "ai_pc_status.json"), None)
    if isinstance(pc, dict) and pc.get("schema_version") == "bia.ai_pc_status/1":
        pc_txt = f"{_pc_outcome_label(pc.get('outcome'), lang)} · {fmt_datetime(str(pc.get('generated_utc') or ''), lang)}"
    else:
        pc_txt = t("pc_no_status", lang)
    sys_ans = t("ov_a6_sys", lang).format(sys=sys_val, sub=sys_sub, pc=pc_txt)
    proof_ans = t("ov_a7", lang).format(n=fmt_num(n_all, 0, lang))
    kpis = [
        (t("kpi_total_nav_label", lang), esc(fmt_huf(total_nav, lang)), t("kpi_total_nav_sub2", lang).format(n=fmt_num(n_all, 0, lang), capital=fmt_huf(total_cap, lang)), "accent"),
        (t("kpi_pnl2", lang), esc(("+" if pnl > 0 else "") + fmt_huf(pnl, lang)), t("kpi_pnl_sub2", lang), pnl_cls),
        (t("kpi_return", lang), esc(fmt_pct(total_ret, 2, lang)), t("kpi_return_sub", lang), ret_cls),
        (t("kpi_best", lang), esc(best_val), esc(best_sub), best_cls),
        (t("kpi_costs", lang), esc(fmt_huf(total_cost, lang) if total_cost is not None else t("no_data", lang)), esc(t("kpi_costs_sub", lang)), ""),
        (t("kpi_maxdd", lang), esc(dd_val), esc(dd_sub), dd_cls),
        (t("kpi_ai_status", lang), esc(ai_val), esc(ai_sub), ai_cls),
    ]
    kpi_html = (f'<div class="kpi-grid kpi-grid-7" role="group" aria-label="{esc(t("kpi_aria", lang))}">' + "".join(
        f'<div class="kpi kpi-{cls}"><div class="kpi-label">{esc(lbl)}</div><div class="kpi-value {cls}">{val}</div><div class="kpi-sub">{sub}</div></div>'
        for lbl, val, sub, cls in kpis) + "</div>"
        + f'<p class="aggregate-note">{esc(t("note_aggregate", lang))}</p>')
    # Compact latest-AI strip for immediate visibility; full details remain in the AI Arena view.
    ai_strip = ""
    if ai_pf:
        ordered = [k for k in _AIPF_ORDER if k in ai_pf] + [k for k in ai_pf if k not in _AIPF_ORDER]
        cards = []
        for k in ordered[:4]:
            q = ai_pf[k]
            pend = str(q.get("pending_decision_data_asof") or "")
            last = str(q.get("last_decision_data_asof") or "")
            st = t("ov_ai_pending", lang).format(date=pend) if pend else (t("ov_ai_last", lang).format(date=last) if last else t("ov_ai_none", lang))
            qpnl = (float(q.get("nav") or 0) - float(q.get("capital") or 0)) if q.get("net_pnl_huf") is None else float(q.get("net_pnl_huf") or 0)
            cls = "pos" if qpnl > 0 else ("neg" if qpnl < 0 else "")
            cards.append(
                f'<a class="ai-mini" href="#{p}ai-portfolio"><span class="ai-mini-model">{esc(_aipf_model_short(q, lang))}</span>'
                f'<span class="ai-mini-nav">{esc(fmt_huf(q.get("nav"), lang))}</span>'
                f'<span class="ai-mini-pnl {cls}">{esc(("+" if qpnl > 0 else "") + fmt_huf(qpnl, lang))}</span>'
                f'<span class="ai-mini-status">{esc(st)}</span></a>')
        ai_strip = (f'<div class="ov-ai-head"><h3>{esc(t("ov_ai_strip", lang))}</h3>'
                    f'<a class="text-link" href="#{p}ai-portfolio">{esc(t("ov_ai_open", lang))} →</a></div>'
                    f'<div class="ai-strip">{"".join(cards)}</div>')
    rows = [
        [esc(t("ov_q1", lang)), esc(t("ov_a1", lang).format(pnl=("+" if pnl > 0 else "") + fmt_huf(pnl, lang), ret=fmt_pct(total_ret, 2, lang), capital=fmt_huf(total_cap, lang), n=fmt_num(n_all, 0, lang)))],
        [esc(t("ov_q2", lang)), esc(best_ans)],
        [esc(t("ov_q3", lang)), esc(ai_ans)],
        [esc(t("ov_q4", lang)), esc(cost_ans)],
        [esc(t("ov_q5", lang)), esc(risk_ans)],
        [esc(t("ov_q6", lang)), esc(sys_ans)],
        [esc(t("ov_q7", lang)), esc(proof_ans)],
    ]
    return (sec_header(sid, t("ov_title", lang), esc(t("ov_lead", lang))) + kpi_html + ai_strip
            + f"<h3>{esc(t('ov_h3_questions', lang))}</h3>" + _tbl("alt qa", [t("th_question", lang), t("th_answer", lang)], rows))

def section_watchlist(root, lang="hu", id_prefix=""):
    lang = _lang(lang); sid = id_prefix + "figyelo"
    w = _load_json(os.path.join(root, "reports", "watchlist.json"), {}) or {}
    out = sec_header(sid, t("wl_title", lang), t("wl_lead", lang))
    items = w.get("items", {}) or {}
    if not items:
        return out + _na(lang)
    out += f'<p class="legend-note">{esc(t("wl_research_note", lang))}</p>'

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
        kind = str(v.get("kind") or "stock")
        kkey = {"etf": "wl_kind_etf", "stock": "wl_kind_stock", "private": "wl_kind_private"}.get(kind, "wl_kind_stock")
        kcls = {"etf": "type-benchmark", "stock": "type-quant", "private": "type-private"}.get(kind, "type-quant")
        kpill = f'<span class="type-pill {kcls}">{esc(t(kkey, lang))}</span> '
        rows.append([kpill + esc(k), esc(price_txt), _signed_pct(pm.get("ret_1d"), 1, lang), _signed_pct(pm.get("ret_1m"), 1, lang), _signed_pct(pm.get("ret_3m"), 1, lang),
                     _signed_pct(pm.get("ret_12m_huf"), 1, lang), esc(fmt_pct(pm.get("dd_from_52w_high"), 1, lang)), esc(fmt_pct(pm.get("vol_60d"), 1, lang)), esc(last), '<div class="wrap">' + esc(st_txt) + "</div>"])
    out += _tbl("alt wl", [t("th_asset", lang), t("th_price", lang), t("th_1d", lang), t("th_1m", lang), t("th_3m", lang), t("th_12m_huf", lang),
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

def _aipf_model_short(p, lang):
    m = str((p or {}).get("model", "") or t("no_data", lang))
    if m.lower().startswith("committee"):
        return t("aipf_committee_short", lang)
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
    ordered = [k for k in _AIPF_ORDER if k in pf] + [k for k in pf if k not in _AIPF_ORDER]

    def yn(b):
        return t("aipf_yes" if b else "aipf_no", lang)

    def dec_targets(d):
        tg = ", ".join(f"{k} {fmt_pct(v, 1, lang)}" for k, v in (d.get("targets") or {}).items())
        return tg or t("aipf_cash_only_targets", lang)

    def dec_detail(d, heading):
        if not isinstance(d, dict) or not d:
            return f'<div class="ai-dec"><div class="ai-k">{esc(heading)}</div><p class="pmut">{esc(t("aipf_card_no_decision", lang))}</p></div>'
        prov = d.get("provenance") or {}
        lines = [
            f'<div class="ai-dec-date">{esc(str(d.get("data_asof") or t("no_data", lang)))}</div>',
            f'<div>{esc(dec_targets(d))} · {esc(t("aipf_cash_part", lang))} {esc(fmt_pct(d.get("cash_weight"), 1, lang))}</div>',
            f'<div class="pmut">{esc(t("aipf_card_attempts", lang).format(a=prov.get("attempts", t("no_data", lang)), r=yn(bool(prov.get("repaired"))), n=yn(bool(d.get("normalized")))))}</div>',
        ]
        if prov.get("raw_sha256"):
            lines.append(f'<div class="pmut mono-break">{esc(t("aipf_card_hash", lang).format(h=str(prov.get("raw_sha256"))))}</div>')
        if d.get("rationale"):
            lines.append(f'<div class="pmut">{esc(t("aipf_rationale", lang).format(r=str(d.get("rationale"))[:520]))}</div>')
        return f'<div class="ai-dec"><div class="ai-k">{esc(heading)}</div>' + "".join(lines) + "</div>"

    cards = []
    for pid in ordered:
        p = pf[pid]; w = p.get("weights") or {}; cw = p.get("cash_weight"); days = int(p.get("days") or 0)
        pnl = p.get("net_pnl_huf")
        pnl = (float(p.get("nav") or 0) - float(p.get("capital") or 0)) if pnl is None else float(pnl)
        pnl_cls = "pos" if pnl > 0 else ("neg" if pnl < 0 else "")
        ret_raw = p.get("ret_since_start")
        ret_txt = fmt_pct(ret_raw, 2, lang) if days >= 30 else fmt_pct(ret_raw, 2, lang) + " · " + t("aipf_warmup", lang)
        items = _fmt_target_table(w, cw, lang)
        alloc_html = alloc_bar(items, lang) if items else f'<p class="pmut">{esc(t("aipf_cash_only", lang))}</p>'
        pend = str(p.get("pending_decision_data_asof") or "")
        status = t("aipf_pending", lang).format(d=pend) if pend else (t("aipf_no_pending", lang) + (t("aipf_holds", lang) if p.get("last_decision_data_asof") else ""))
        rj = p.get("last_rejection") if isinstance(p.get("last_rejection"), dict) else None
        if rj and str(rj.get("decision_data_asof") or "") > str(p.get("last_decision_data_asof") or "") and not pend:
            status = t("aipf_rejected_status", lang).format(d=rj.get("decision_data_asof") or t("aipf_none", lang))
        if p.get("blocked"):
            status = t("aipf_blocked", lang).format(why=str(p.get("blocked")))
        le = p.get("last_execution") or {}
        if le:
            exec_html = (esc(t("aipf_card_exec_line", lang).format(date=le.get("execution_date", t("no_data", lang)), decision=le.get("decision_data_asof", t("no_data", lang))))
                         + "<br><span class=\"mut\">" + esc(t("aipf_exec_trades", lang).format(t=le.get("trades", 0), c=fmt_huf(le.get("cost_huf"), lang))) + "</span>")
        else:
            exec_html = esc(t("aipf_no_execution", lang))
        cost_huf = p.get("cost_total_huf")
        cost_pct = p.get("cost_pct_of_capital")
        if cost_pct is None and cost_huf is not None and p.get("capital"):
            cost_pct = float(cost_huf) / float(p.get("capital"))
        cost_txt = esc(fmt_huf(cost_huf, lang) + (" · " + fmt_pct(cost_pct, 2, lang) if cost_pct is not None else "")) if cost_huf is not None else esc(t("no_data", lang))
        recon_badge = (f'<span class="badge recon-ok">{esc(t("aipf_card_recon_ok", lang))}</span>' if rec.get("ok")
                       else f'<span class="badge recon-err">{esc(t("aipf_card_recon_err", lang))}</span>')
        gate_txt = t("aipf_card_normalized", lang) if (p.get("last_decision") or {}).get("normalized") else t("aipf_card_not_normalized", lang)
        cards.append(
            f'<article class="ai-card">'
            f'<div class="ai-head"><div class="ai-id"><div class="ai-model">{esc(_aipf_model(p, lang))}</div>'
            f'<div class="ai-name">{esc(_aipf_label(pid, p, lang))}</div><div class="pid">{esc(pid)}</div></div>'
            f'<div class="ai-badges">{recon_badge}<span class="badge gate-ok">{esc(t("aipf_card_validated", lang))}</span></div></div>'
            f'<div class="ai-navrow"><div><div class="ai-k">{esc(t("aipf_card_nav", lang))}</div><div class="ai-nav">{esc(fmt_huf(p.get("nav"), lang))}</div></div>'
            f'<div class="ai-pnl-box"><div class="ai-k">{esc(t("aipf_card_pnl", lang))}</div><div class="ai-pnl {pnl_cls}">{esc(("+" if pnl > 0 else "") + fmt_huf(pnl, lang))}</div></div></div>'
            f'<div class="ai-metrics">'
            f'<div><div class="ai-k">{esc(t("aipf_card_return", lang))}</div><div class="ai-mv">{esc(ret_txt)}</div></div>'
            f'<div><div class="ai-k">{esc(t("th_maxdd", lang))}</div><div class="ai-mv neg">{esc(fmt_pct(p.get("maxdd"), 2, lang))}</div></div>'
            f'<div><div class="ai-k">{esc(t("aipf_card_cash", lang))}</div><div class="ai-mv">{esc(fmt_pct(cw, 1, lang))}</div></div>'
            f'<div><div class="ai-k">{esc(t("col_costs", lang))}</div><div class="ai-mv">{cost_txt}</div></div>'
            f'<div><div class="ai-k">{esc(t("aipf_card_days", lang))}</div><div class="ai-mv">{esc(fmt_num(days, 0, lang))}</div></div>'
            f'<div><div class="ai-k">{esc(t("aipf_card_trades", lang))}</div><div class="ai-mv">{esc(fmt_num(p.get("trades_count", 0), 0, lang))}</div></div>'
            f'</div>'
            f'<div class="ai-alloc"><div class="ai-k">{esc(t("aipf_card_holdings", lang))}</div>{alloc_html}</div>'
            f'<div class="ai-status"><div class="ai-status-main">{esc(status)}</div>'
            f'<div class="pmut">{exec_html}</div>'
            f'<div class="pmut">{esc(t("aipf_card_validation", lang))}: {esc(gate_txt)}</div></div>'
            f'<details class="disclose ai-details"><summary>{esc(t("aipf_card_decision_details", lang))}</summary>'
            f'{dec_detail(p.get("last_decision"), t("aipf_card_last_exec", lang))}'
            f'{dec_detail(p.get("pending_decision"), t("aipf_card_pending", lang))}'
            f'</details></article>')
    out += ('<h3>' + esc(t("aipf_h3_perf", lang)) + '</h3><p class="lead">' + esc(t("ai_arena_note", lang)) + '</p>'
            + f'<div class="ai-grid" aria-label="{esc(t("aipf_cards_aria", lang))}">' + "".join(cards) + '</div>')

    # Detailed audit tables remain available through progressive disclosure.
    drows = []
    for pid in ordered:
        p = pf[pid]
        ld = p.get("last_decision") or {}; pd_ = p.get("pending_decision") or {}; le = p.get("last_execution") or {}

        def fmt_dec(d):
            if not d:
                return t("aipf_none", lang)
            prov = d.get("provenance") or {}
            tg = dec_targets(d)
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
            + '<details class="disclose"><summary>' + esc(t("aipf_card_open_table", lang)) + '</summary>'
            + '<p class="mut">' + esc(t("aipf_card_table_hint", lang)) + '</p>'
            + _tbl("alt aipf", [t("th_portfolio", lang), t("th_last_execution", lang), t("th_last_decision", lang), t("th_pending_decision", lang)], drows)
            + '</details>'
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
        dsr = x.get("dsr_validation")
        rows.append([f'<span class="pflabel">{esc(str(pick(x, "label", lang, x.get("id", ""))))}</span><br><span class="pid">{esc(str(x.get("id", "")))}</span>',
                     f'{m(d_, "sharpe")} / {pc(d_, "cagr")}', f'{m(v_, "sharpe")} / {pc(v_, "cagr")} / {pc(v_, "maxdd")}', f'{m(g_, "sharpe")} / {pc(g_, "cagr")}',
                     esc(t("no_data", lang)) if dsr is None else esc(fmt_num(dsr, 2, lang)),
                     esc(fmt_pct(x.get("turnover_pa"), 1, lang)), esc(fmt_pct(x.get("cost_drag_pa"), 1, lang)), f'<span class="badge {vc}">{esc(vl)}</span>'])
    out += f"<h3>{esc(t('labor_h3_configs', lang))}</h3>" + _tbl("alt",
        [t("th_config", lang), t("th_disc_sr_cagr", lang), t("th_val_detail", lang), t("th_diag", lang), t("th_dsr", lang), t("th_turnover", lang), t("th_cost_pa", lang), t("th_verdict", lang)], rows)
    rb = lab.get("robustness") or {}
    if isinstance(rb, dict) and rb.get("pbo_cscv") is not None:
        out += f'<p class="lead">{t("labor_robust_lead", lang).format(blocks=esc(str(rb.get("pbo_blocks", ""))), trials=esc(str(rb.get("pbo_trials", ""))), pbo=esc(fmt_num(rb.get("pbo_cscv"), 2, lang)))}</p>'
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
VIEWS = [
    ("overview", "view_overview", "view_desc_overview", [("attekintes", "nav_attekintes"), ("nav-chart", "nav_nav_chart")]),
    ("portfolio", "view_portfolio", "view_desc_portfolio", [("ranglista", "nav_ranglista"), ("tortenet", "nav_tortenet"), ("allokacio", "nav_allokacio"), ("jel", "nav_jel")]),
    ("ai", "view_ai", "view_desc_ai", [("ai-portfolio", "nav_ai_portf"), ("ai", "nav_ai")]),
    ("radar", "view_radar", "view_desc_radar", [("figyelo", "nav_figyelo"), ("re", "nav_re")]),
    ("research", "view_research", "view_desc_research", [("labor", "nav_labor")]),
    ("risk", "view_risk", "view_desc_risk", [("koltseg", "nav_koltseg"), ("alternativak", "nav_alternativak"), ("terv", "nav_terv"), ("vagyon", "nav_vagyon")]),
    ("reports", "view_reports", "view_desc_reports", [("modszertan", "nav_modszertan"), ("felfuggesztett", "nav_felfuggesztett")]),
    ("system", "view_system", "view_desc_system", [("rendszer", "nav_rendszer")]),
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
--bg:#07090F;--bg-2:#0A0E16;--surface:#0E131D;--surface-2:#121A27;--panel:#111926;--panel-2:#162132;
--ink:#F3F6FC;--text:#D9E2EF;--muted:#98A7BC;--faint:#7A8AA0;
--line:#1D2839;--line-strong:#2B3B54;--accent:#6EA0FF;--accent-2:#A78BFA;--accent-soft:rgba(110,160,255,.13);
--pos:#36D399;--neg:#FF7A8A;--warn-bg:#1D1708;--warn-border:#5E4914;--warn-text:#F5D77A;
--chart-grid:#1A2536;--radius:12px;--radius-sm:8px;--topbar-h:60px;
--font-display:"Inter","Segoe UI Variable Display","Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif;
--font-sans:"Inter","Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif;
--font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
--shadow-card:0 16px 40px rgba(0,0,0,.22);
--ease:cubic-bezier(.2,.7,.2,1)}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:auto;-webkit-text-size-adjust:100%;background:var(--bg)}
body{font-family:var(--font-sans);color:var(--text);background:var(--bg);line-height:1.5;max-width:none;margin:0;padding:0;font-feature-settings:"cv02","cv03","cv04","ss01";-webkit-font-smoothing:antialiased}
main{background-color:var(--bg);min-width:0}
body::before{content:"";position:fixed;inset:0;pointer-events:none;background:radial-gradient(900px 440px at 78% -140px,rgba(110,160,255,.13),transparent 70%),radial-gradient(700px 340px at 4% 34%,rgba(167,139,250,.05),transparent 72%);z-index:-1}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:2px}
a:focus-visible,button:focus-visible,[tabindex]:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.tbl-scroll:focus-visible{outline-offset:2px}
code{overflow-wrap:anywhere;word-break:break-word;background:var(--surface-2);border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:12.5px;font-family:var(--font-mono);color:#C7D5EA}
h2[id]{scroll-margin-top:82px}
ul,ol{padding-left:1.25em;margin:8px 0}
li{margin:4px 0}
.wrap{min-width:210px;white-space:normal;text-align:left}
.skip{position:absolute;top:0;left:0;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap;background:var(--accent);color:#05070C;z-index:90;border-radius:0 0 8px 0;font-weight:700}
.skip:focus{width:auto;height:auto;overflow:visible;clip:auto;clip-path:none;padding:12px 16px;white-space:normal}
.lang-pane[hidden]{display:none}

/* shared top bar */
.topbar{position:sticky;top:0;z-index:40;display:flex;align-items:center;gap:16px;min-height:var(--topbar-h);padding:8px 24px;background:rgba(7,9,15,.88);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);border-bottom:1px solid var(--line)}
.tb-brand{display:flex;align-items:center;gap:10px;min-width:0}
.tb-brand .brand-mark{flex:none;display:block}
.tb-name{font-family:var(--font-display);font-size:15px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--ink);white-space:nowrap}
.tb-tag{color:var(--muted);font-size:11px;letter-spacing:.14em;text-transform:uppercase;white-space:nowrap;padding-left:10px;border-left:1px solid var(--line-strong)}
.tb-meta{margin-left:auto;display:flex;align-items:center;gap:12px;min-width:0}
.tb-status{display:inline-flex;align-items:center;gap:7px;font-size:12px;font-weight:650;padding:5px 10px;border-radius:999px;border:1px solid var(--line);background:var(--surface);white-space:nowrap}
.tb-status .dot{width:7px;height:7px;border-radius:50%;background:var(--muted);display:inline-block;flex:none}
.tb-status.ok{color:#8EF0C8;border-color:#1E5144;background:#0D2620}.tb-status.ok .dot{background:var(--pos);box-shadow:0 0 0 3px rgba(54,211,153,.15)}
.tb-status.degraded{color:var(--warn-text);border-color:#5E4914;background:#211A08}.tb-status.degraded .dot{background:var(--warn-text)}
.tb-status.down{color:#FFB3C0;border-color:#5A2633;background:#2A141B}.tb-status.down .dot{background:var(--neg)}
.tb-data{display:inline-flex;align-items:center;gap:7px;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums;white-space:nowrap}
.tb-sep{color:var(--faint)}
.lang-switch{display:inline-flex;border:1px solid var(--line-strong);border-radius:10px;background:var(--surface);padding:3px;gap:3px;flex:none}
.lang-btn{font:inherit;font-size:11.5px;font-weight:750;letter-spacing:.06em;min-width:44px;min-height:40px;padding:0 10px;border:0;border-radius:7px;background:transparent;color:var(--muted);cursor:pointer;transition:background .15s ease,color .15s ease}
.lang-btn:hover{color:var(--ink)}
.lang-btn[aria-pressed="true"]{background:var(--accent);color:#05070C}

/* app shell */
.app{display:grid;grid-template-columns:232px minmax(0,1fr);gap:28px;max-width:1600px;margin:0 auto;padding:24px 28px 56px}
.app>*{min-width:0}
.side{position:sticky;top:calc(var(--topbar-h) + 22px);align-self:start;max-height:calc(100vh - var(--topbar-h) - 36px);overflow-y:auto;padding:2px 14px 18px 0;border-right:1px solid var(--line);display:flex;flex-direction:column;gap:14px;scrollbar-width:thin}
.side-brand{display:none}
.side-kicker{font-size:10px;font-weight:750;letter-spacing:.16em;text-transform:uppercase;color:var(--faint);padding:0 10px}
.nav{display:flex;flex-direction:column;gap:3px;background:transparent;border:0;padding:0;position:static;z-index:auto;overflow:visible}
.nav a.nav-view{display:flex;align-items:center;gap:10px;min-height:38px;padding:0 11px;text-decoration:none;color:var(--muted);white-space:nowrap;font-size:13.5px;font-weight:560;border-radius:9px;border:1px solid transparent;transition:background .15s ease,color .15s ease,border-color .15s ease}
.nav a.nav-view .ni{font-family:var(--font-mono);font-size:10px;color:var(--faint);min-width:16px}
.nav a.nav-view:hover{background:var(--surface-2);color:var(--ink);text-decoration:none;border-color:var(--line)}
.nav a.nav-view.is-active{background:linear-gradient(90deg,rgba(110,160,255,.16),rgba(110,160,255,.04));color:var(--ink);border-color:#2A4773;box-shadow:inset 2px 0 0 var(--accent)}
.nav a.nav-view.is-active .ni{color:var(--accent)}
.side-foot{margin-top:auto;padding:12px 10px 0;border-top:1px solid var(--line);display:grid;gap:6px}
.side-foot .sf-badge{align-self:flex-start;display:inline-flex;align-items:center;gap:6px;font-size:10px;font-weight:750;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:3px 8px}
.side-foot .sf-badge::before{content:"";width:5px;height:5px;border-radius:50%;background:var(--pos)}
.side-foot .sf-note{font-size:11px;color:var(--faint);line-height:1.4}

/* page header */
.top{padding:2px 0 4px}
.hrow{display:flex;flex-wrap:wrap;justify-content:space-between;gap:14px;align-items:flex-end;margin-bottom:12px}
.brand-wrap{display:flex;align-items:center;gap:12px;min-width:0}
.brand-wrap .brand-mark{display:none}
.brand-big{font-family:var(--font-display);font-size:30px;font-weight:740;letter-spacing:-.03em;line-height:1.08;color:var(--ink);margin:0}
.eyebrow{font-size:10.5px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin-bottom:6px}
.asof{color:var(--muted);font-size:12px;font-variant-numeric:tabular-nums;padding:6px 10px;border:1px solid var(--line);border-radius:8px;background:var(--surface);white-space:nowrap}
.gen{color:var(--faint);font-size:11.5px;margin:6px 0 2px;font-variant-numeric:tabular-nums}
.banner,.demo-banner{display:flex;gap:9px;align-items:flex-start;padding:9px 12px;border-radius:9px;font-weight:600;font-size:12.5px;margin:7px 0}
.banner{background:#1B1014;border:1px solid #4D222C;border-left:3px solid var(--neg);color:#FFC0C8}
.demo-banner{background:#1B1607;border:1px solid #5B4611;color:var(--warn-text);letter-spacing:.01em}
.banner-ic{font-size:13px;font-weight:800;color:var(--neg);line-height:1.3}
.demo-badge{display:inline-flex;align-items:center;border:1px solid #7A5C16;background:#2A2008;color:var(--warn-text);border-radius:999px;padding:2px 8px;font-size:10px;font-weight:800;letter-spacing:.1em;white-space:nowrap}
.demo-banner>span:last-child,.banner>span:last-child{min-width:0;overflow-wrap:anywhere}

/* views and sections */
.view-pane{animation:paneIn .18s var(--ease)}
.view-pane[hidden]{display:none}
@keyframes paneIn{from{opacity:0;transform:translateY(3px)}to{opacity:1;transform:none}}
.view-intro{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline;margin:14px 0 0;padding-top:14px;border-top:1px solid var(--line)}
.view-kicker{font-size:10px;font-weight:750;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);white-space:nowrap}
.view-desc{color:var(--muted);font-size:13px;max-width:82ch}
.subnav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0 2px}
.subnav a{display:inline-flex;align-items:center;min-height:32px;padding:0 11px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--muted);font-size:12px;font-weight:600}
.subnav a:hover{color:var(--ink);border-color:var(--line-strong);text-decoration:none}
.subnav a[aria-current="location"]{color:var(--ink);border-color:#2A4773;background:var(--accent-soft)}
.section-block{margin-top:8px}
h2{font-family:var(--font-display);font-size:21px;font-weight:710;letter-spacing:-.02em;line-height:1.22;margin:34px 0 8px;padding-top:16px;border-top:1px solid var(--line);color:var(--ink);display:flex;align-items:center;gap:9px}
.view-pane>.view-intro+h2,.view-pane>.view-body>.section-block:first-child h2{border-top:0}
h2::before{content:"";width:3px;height:17px;border-radius:2px;background:var(--accent);flex:none}
h3{font-family:var(--font-display);font-size:14.5px;font-weight:660;letter-spacing:-.01em;margin:22px 0 7px;color:var(--ink)}
h4{font-family:var(--font-display);font-size:13px;font-weight:650;color:var(--ink)}
p{margin:7px 0}
td .num{white-space:nowrap;font-variant-numeric:tabular-nums}
table.qa td:first-child{min-width:220px;font-weight:600;color:var(--ink)}
.lead{color:var(--muted);font-size:13.5px;max-width:88ch;margin:6px 0 10px}
.mut,.pmut{color:var(--muted);font-size:12px}
.warn-note{background:var(--warn-bg);border:1px solid var(--warn-border);border-radius:9px;padding:8px 11px;font-size:12.5px;color:var(--warn-text);margin:8px 0}
.legend-note{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:11px 13px;font-size:12.5px;color:var(--muted);margin:8px 0}
.legend-note b{color:var(--text)}
.aggregate-note{color:var(--faint);font-size:11.5px;margin:8px 0 2px;max-width:110ch}
.na-block{color:var(--muted);font-style:normal;background:var(--surface);border:1px dashed var(--line-strong);border-radius:10px;padding:14px;font-size:13px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:9px 0}
.chip{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:5px 9px;font-size:11.5px;color:var(--text)}
.chip b{font-weight:650;color:var(--muted)}
.regime-label{margin:10px 0 4px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.regime-note{color:var(--muted);font-size:13px}
.badge{display:inline-flex;align-items:center;border-radius:999px;padding:2px 8px;font-size:10.5px;font-weight:700;white-space:nowrap;letter-spacing:.01em;border:1px solid transparent}
.badge.role-challenger{background:#11233F;color:#9DC4FF;border-color:#24416A}
.badge.role-benchmark{background:#1A2231;color:#C2CFE1;border-color:#2E3C52}
.badge.regime{background:#102A2B;color:#6EE7E0;border-color:#1F4A4C}
.badge.ev-strong{background:#0F2A24;color:#6EE7C0;border-color:#1E5144}
.badge.ev-mid{background:#231B3F;color:#C4B5FD;border-color:#40316E}
.badge.ev-weak{background:#2B141B;color:#FFA3B0;border-color:#5A2633}
.badge.ev-na{background:#1A2231;color:#B8C7DB;border-color:#2E3C52}
.badge.recon-ok{background:#0F2A24;color:#6EE7C0;border-color:#1E5144}
.badge.recon-err{background:#2B141B;color:#FFA3B0;border-color:#5A2633}
.badge.gate-ok{background:#11233F;color:#9DC4FF;border-color:#24416A}
.num{font-variant-numeric:tabular-nums}
.pos{color:var(--pos);font-weight:650}.neg{color:var(--neg);font-weight:650}
.num.na{color:var(--muted)}
.flag{font-size:11.5px;color:#FFB3A6;font-weight:650}
.flag-line{display:inline-block;background:var(--surface-2);border:1px solid var(--line);border-radius:6px;padding:2px 8px;margin:2px 4px 2px 0;font-size:12px}
.type-pill{display:inline-flex;align-items:center;border-radius:6px;padding:2px 7px;font-size:10px;font-weight:750;letter-spacing:.05em;text-transform:uppercase;white-space:nowrap;border:1px solid var(--line)}
.type-ai{color:#C4B5FD;background:#1E1836;border-color:#3D2F6C}
.type-quant{color:#9DC4FF;background:#11233F;border-color:#24416A}
.type-benchmark{color:#C2CFE1;background:#182130;border-color:#2E3C52}
.type-private{color:var(--warn-text);background:#231B08;border-color:#5B4611}

/* KPI band */
.kpi-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:14px 0 8px}
.kpi{background:linear-gradient(155deg,#111B2C 0%,#0C121C 100%);border:1px solid var(--line);border-radius:12px;padding:13px 14px;min-width:0;position:relative;overflow:hidden}
.kpi.accent{border-color:#2A4773;background:linear-gradient(155deg,#13233E 0%,#0C131F 100%)}
.kpi.accent::after{content:"";position:absolute;right:-30px;top:-40px;width:120px;height:120px;border-radius:50%;background:radial-gradient(circle,rgba(110,160,255,.16),transparent 70%);pointer-events:none}
.kpi-label{font-size:10px;font-weight:750;letter-spacing:.11em;text-transform:uppercase;color:var(--muted);margin-bottom:7px}
.kpi-value{font-size:23px;font-weight:730;letter-spacing:-.03em;color:var(--ink);font-variant-numeric:tabular-nums;line-height:1.15;overflow-wrap:anywhere}
.kpi-value.pos{color:var(--pos)}.kpi-value.neg{color:var(--neg)}.kpi-value.warn{color:var(--warn-text)}
.kpi-sub{font-size:11px;color:var(--muted);margin-top:5px;line-height:1.4}

/* overview AI strip */
.ov-ai-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}
.ov-ai-head h3{margin-bottom:4px}
.text-link{display:inline-flex;align-items:center;min-height:28px;font-size:12px;font-weight:650}
.ai-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:4px 0 12px}
.ai-mini{display:grid;gap:2px;padding:10px 11px;border:1px solid var(--line);border-radius:10px;background:var(--surface);text-decoration:none;color:var(--text);transition:border-color .15s ease,background .15s ease}
.ai-mini:hover{text-decoration:none;border-color:#2A4773;background:var(--surface-2)}
.ai-mini-model{font-family:var(--font-mono);font-size:10.5px;color:var(--accent);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ai-mini-nav{font-size:14px;font-weight:700;font-variant-numeric:tabular-nums;color:var(--ink)}
.ai-mini-pnl{font-size:11.5px;font-weight:650;font-variant-numeric:tabular-nums}
.ai-mini-status{font-size:10.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* performance chart */
.chart-card{background:linear-gradient(170deg,#0F1623 0%,#0B1019 100%);border:1px solid var(--line);border-radius:14px;padding:14px;margin:10px 0 14px;box-shadow:var(--shadow-card)}
.chart-toolbar{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;margin-bottom:10px}
.chart-control{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.ctl-label{font-size:10px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--faint);white-space:nowrap}
.seg{display:inline-flex;border:1px solid var(--line-strong);border-radius:8px;background:var(--bg-2);padding:2px;gap:2px}
.seg-btn{font:inherit;font-size:11.5px;font-weight:650;min-height:30px;padding:0 9px;border:0;border-radius:6px;background:transparent;color:var(--muted);cursor:pointer;white-space:nowrap}
.seg-btn:hover{color:var(--ink)}
.seg-btn[aria-pressed="true"]{background:var(--surface-2);color:var(--ink);box-shadow:0 0 0 1px var(--line-strong) inset}
.seg-btn:disabled{opacity:.36;cursor:not-allowed}
.chart-legend{display:flex;flex-wrap:wrap;gap:4px 6px;margin:2px 0 8px}
.legend-btn{display:inline-flex;align-items:center;gap:6px;min-height:28px;padding:0 8px;border:1px solid transparent;border-radius:6px;background:transparent;color:var(--faint);font:inherit;font-size:11px;cursor:pointer;white-space:nowrap}
.legend-btn:hover{border-color:var(--line);color:var(--text)}
.legend-btn[aria-pressed="true"]{color:var(--text);background:var(--surface);border-color:var(--line)}
.lg-line{width:14px;height:3px;border-radius:2px;display:inline-block;opacity:.35}
.legend-btn[aria-pressed="true"] .lg-line{opacity:1}
.chart-wrap{position:relative;border:1px solid var(--line);border-radius:10px;background:#0A0F18;overflow:hidden;touch-action:pan-y}
.chart-wrap:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.chart-svg{background:#0A0F18}
.chart-svg svg{display:block;width:100%;height:auto}
.chart-tooltip{position:absolute;z-index:5;pointer-events:none;min-width:170px;max-width:290px;background:rgba(12,18,29,.97);border:1px solid var(--line-strong);border-radius:9px;padding:8px 10px;box-shadow:0 14px 34px rgba(0,0,0,.45);font-size:11.5px;color:var(--text)}
.chart-tooltip .tt-date{font-weight:700;color:var(--ink);margin-bottom:4px;font-variant-numeric:tabular-nums}
.chart-tooltip .tt-row{display:flex;align-items:center;gap:6px;white-space:nowrap;line-height:1.55}
.chart-tooltip .tt-sw{width:8px;height:8px;border-radius:2px;flex:none}
.chart-tooltip .tt-name{color:var(--muted);overflow:hidden;text-overflow:ellipsis;max-width:170px}
.chart-tooltip .tt-val{margin-left:auto;font-weight:650;font-variant-numeric:tabular-nums;color:var(--ink);padding-left:8px}
.chart-foot{display:flex;flex-wrap:wrap;gap:4px 14px;justify-content:space-between;color:var(--faint);font-size:11px;margin-top:8px}
.chart-foot span:first-child{color:var(--muted)}

/* filters and sortable tables */
.filters{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.filter-btn{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:0 10px;border:1px solid var(--line);border-radius:999px;background:var(--surface);color:var(--muted);font:inherit;font-size:12px;font-weight:600;cursor:pointer}
.filter-btn:hover{color:var(--ink);border-color:var(--line-strong)}
.filter-btn[aria-pressed="true"]{color:var(--ink);border-color:#2A4773;background:var(--accent-soft)}
.fcount{font-family:var(--font-mono);font-size:10px;color:var(--faint)}
.tbl-scroll{overflow-x:auto;margin:8px 0 16px;-webkit-overflow-scrolling:touch;border:1px solid var(--line);border-radius:12px;background:var(--surface);box-shadow:0 1px 0 rgba(255,255,255,.02) inset}
table{border-collapse:collapse;min-width:760px;width:100%;font-size:12.5px}
table th,table td{text-align:right;padding:9px 11px;border-bottom:1px solid var(--line);vertical-align:top}
table tr:last-child td{border-bottom:0}
table th{font-weight:700;color:var(--muted);white-space:nowrap;position:sticky;top:0;background:#101825;font-size:10px;letter-spacing:.08em;text-transform:uppercase;border-bottom:1px solid var(--line-strong);z-index:1}
table tbody tr:hover td{background:#0F1826}
table td[hidden],table tr[hidden]{display:none}
table td:first-child,table th:first-child{text-align:left;min-width:220px}
table.alt th{text-transform:none;letter-spacing:.02em;font-size:11px}
.sort-btn{display:inline-flex;align-items:center;gap:5px;min-height:24px;font:inherit;font-size:inherit;letter-spacing:inherit;text-transform:inherit;color:inherit;background:transparent;border:0;cursor:pointer;padding:0;white-space:nowrap}
.sort-btn:hover{color:var(--ink)}
.sort-ind{display:inline-block;width:8px;height:10px;position:relative;opacity:.55}
.sort-ind::before,.sort-ind::after{content:"";position:absolute;left:0;border-left:4px solid transparent;border-right:4px solid transparent}
.sort-ind::before{top:0;border-bottom:4px solid currentColor}
.sort-ind::after{bottom:0;border-top:4px solid currentColor}
th[aria-sort="ascending"] .sort-ind::before{opacity:.35} th[aria-sort="ascending"] .sort-ind::after{opacity:1}
th[aria-sort="descending"] .sort-ind::after{opacity:.35} th[aria-sort="descending"] .sort-ind::before{opacity:1}
th[aria-sort="ascending"],th[aria-sort="descending"]{color:var(--ink)}
.pflabel{font-weight:650;color:var(--ink)}
.pid{font-family:var(--font-mono);font-size:10.5px;color:var(--muted)}
.alloc{margin:7px 0 6px;max-width:760px}
.alloc .bar{height:8px;border-radius:4px;overflow:hidden;width:100%;margin:4px 0;background:#1A2638}
.alloc .seg{display:block;height:100%;border-radius:2px}
.alloc-key{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:11.5px;color:var(--muted)}
.kitem{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.sw{width:8px;height:8px;border-radius:50%;display:inline-block;flex:none}
.allocrow,.sigcard{border:1px solid var(--line);border-radius:12px;padding:13px 15px;margin:11px 0;background:var(--surface)}
.alloclab{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline}
.rule{background:var(--surface-2);border:1px solid var(--line);border-left:3px solid var(--accent);padding:10px 12px;margin:8px 0;font-size:13px;border-radius:0 8px 8px 0}
.sigcard .tbl-scroll{margin:8px 0 0}
.ev{display:inline-block;margin-top:3px}
.inv{background:#2A141B;border:1px solid #5A2633;border-radius:10px;padding:9px 12px;font-size:12.5px;margin:8px 0;color:#FFC2CA}
footer{margin-top:40px;color:var(--faint);font-size:11.5px;border-top:1px solid var(--line);padding-top:15px}
table.cost th,table.cost td{text-align:left;min-width:0}
table.feat th,table.feat td{min-width:0;white-space:nowrap}
table.feat td:first-child,table.feat th:first-child{min-width:110px}
table.alt th,table.alt td{white-space:nowrap;text-align:right}
table.alt th:first-child,table.alt td:first-child{text-align:left;white-space:normal}
table.alt.qa th,table.alt.qa td{text-align:left;white-space:normal}
table.alt.qa{min-width:0}
table.wl{min-width:920px;font-size:11.5px}
table.wl th,table.wl td{padding:8px 7px}
table.wl td:first-child{min-width:130px}
table.wl .wrap{min-width:170px;max-width:240px}
table.rank{min-width:900px;font-size:11.5px}
table.rank th,table.rank td{padding:7px 6px}
table.rank td:first-child{min-width:190px;max-width:230px}
table.rank td:first-child .pmut{display:-webkit-box;-webkit-line-clamp:1;-webkit-box-orient:vertical;overflow:hidden}
table.rank td:last-child{min-width:96px;white-space:normal}
table.rank td:last-child .badge{white-space:normal;line-height:1.25;text-align:left}
table.rank td:nth-child(2){text-align:left}
table.rank .pflabel{font-size:11.5px}
table.alt.aipf th:nth-child(2),table.alt.aipf td:nth-child(2){text-align:left}
table.alt.aipf th:nth-child(9),table.alt.aipf td:nth-child(9){text-align:left;white-space:normal;min-width:300px}
table.alt.aipf td:first-child{min-width:230px}
table.qa{min-width:0}
table.qa td:first-child,table.qa th:first-child{min-width:140px}
svg{max-width:100%;height:auto}

/* disclosures */
details.disclose{border:1px solid var(--line);border-radius:10px;background:var(--surface);margin:10px 0;padding:0}
details.disclose>summary{cursor:pointer;list-style:none;padding:10px 12px;font-size:12.5px;font-weight:650;color:var(--text);display:flex;align-items:center;gap:8px;min-height:40px}
details.disclose>summary::-webkit-details-marker{display:none}
details.disclose>summary::before{content:"+";font-family:var(--font-mono);color:var(--accent);font-size:14px;width:12px;text-align:center}
details.disclose[open]>summary::before{content:"–"}
details.disclose>summary:hover{color:var(--ink)}
details.disclose>*:not(summary){padding-left:13px;padding-right:13px}
details.disclose>.legend-note{margin:0 12px 12px;padding:10px 12px}
details.disclose>.tbl-scroll{margin:0 12px 12px;width:auto}

/* AI Arena cards */
.ai-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:10px 0 14px}
.ai-card{background:linear-gradient(165deg,#111A2A 0%,#0C111A 100%);border:1px solid var(--line);border-radius:14px;padding:15px;min-width:0;box-shadow:var(--shadow-card);display:flex;flex-direction:column;gap:11px}
.ai-head{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.ai-model{font-family:var(--font-mono);font-size:10.5px;font-weight:650;letter-spacing:.05em;color:var(--accent);text-transform:uppercase;margin-bottom:3px}
.ai-name{font-family:var(--font-display);font-size:15.5px;font-weight:700;letter-spacing:-.015em;color:var(--ink);line-height:1.25}
.ai-badges{display:flex;flex-wrap:wrap;gap:4px;justify-content:flex-end}
.ai-navrow{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;padding:10px 0 2px;border-top:1px solid var(--line)}
.ai-k{font-size:9.5px;font-weight:750;letter-spacing:.11em;text-transform:uppercase;color:var(--faint);margin-bottom:3px}
.ai-nav{font-size:25px;font-weight:740;letter-spacing:-.03em;line-height:1.1;color:var(--ink);font-variant-numeric:tabular-nums}
.ai-pnl{font-size:18px;font-weight:720;letter-spacing:-.02em;font-variant-numeric:tabular-nums;line-height:1.2;text-align:right}
.ai-pnl-box{text-align:right}
.ai-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px 10px;padding:10px 11px;border:1px solid var(--line);border-radius:10px;background:rgba(8,12,20,.55)}
.ai-mv{font-size:12px;font-weight:650;color:var(--text);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.ai-alloc{padding-top:1px}
.ai-alloc .alloc{max-width:none;margin:5px 0 0}
.ai-alloc .alloc-key{font-size:11px}
.ai-status{border-top:1px solid var(--line);padding-top:10px;display:grid;gap:3px}
.ai-status-main{font-size:12.5px;font-weight:650;color:var(--ink)}
.ai-details{margin:0;background:rgba(8,12,20,.5)}
.ai-dec{padding:9px 0 4px;border-top:1px dashed var(--line);font-size:12px;display:grid;gap:3px}
.ai-dec:first-of-type{border-top:0}
.ai-dec-date{font-family:var(--font-mono);font-size:11px;color:var(--accent)}
.mono-break{overflow-wrap:anywhere;font-family:var(--font-mono);font-size:10.5px}

/* risk visual panels */
.viz-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0 16px}
.viz-card{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 13px;min-width:0}
.viz-title{font-size:12px;font-weight:700;letter-spacing:0;color:var(--ink);margin:0 0 9px}
.viz-list{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.viz-row{display:grid;grid-template-columns:minmax(95px,1.05fr) minmax(60px,1fr) minmax(76px,auto);gap:8px;align-items:center;margin:0;font-size:11px}
.viz-label{color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.viz-track{height:6px;border-radius:3px;background:#192435;overflow:hidden}
.viz-bar{display:block;height:100%;border-radius:3px;min-width:2px}
.viz-val{color:var(--text);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}

/* responsive */
@media(max-width:1180px){
  .app{grid-template-columns:minmax(0,1fr);gap:0;padding:0 18px 44px}
  .side{position:sticky;top:var(--topbar-h);z-index:30;max-height:none;height:auto;border-right:0;border-bottom:1px solid var(--line);background:rgba(7,9,15,.92);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);margin:0 -18px;padding:6px 18px;overflow-x:auto;overflow-y:hidden;flex-direction:row;align-items:center;gap:10px}
  .side-kicker,.side-foot{display:none}
  .nav{flex-direction:row;align-items:center;gap:4px;width:max-content}
  .nav a.nav-view{min-height:42px;padding:0 11px;border-radius:8px}
  .nav a.nav-view .ni{display:none}
  .nav a.nav-view.is-active{box-shadow:none}
  .view-pane .view-intro{margin-top:10px}
  .ai-grid{grid-template-columns:1fr}
}
@media(max-width:900px){
  .tb-tag{display:none}
  .tb-gen{display:none}
  .kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .ai-strip{grid-template-columns:repeat(2,minmax(0,1fr))}
  .viz-grid{grid-template-columns:1fr}
}
@media(max-width:700px){
  :root{--topbar-h:56px}
  .topbar{padding:8px 12px;gap:8px}
  .tb-name{font-size:13.5px;letter-spacing:.06em}
  .tb-brand .brand-mark{width:26px;height:26px}
  .tb-meta{gap:6px}
  .tb-status{font-size:11px;padding:4px 8px}
  .tb-data{display:none}
  .lang-btn{min-width:40px;min-height:40px;padding:0 8px}
  .app{padding:0 12px 36px}
  .side{margin:0 -12px;padding:5px 12px}
  .top{padding-top:12px}
  .brand-big{font-size:25px}
  .eyebrow{font-size:9.5px}
  .hrow{align-items:flex-start;flex-direction:column;gap:7px}
  .asof{font-size:11px;white-space:normal}
  .banner,.demo-banner{font-size:11.5px;padding:8px 10px}
  .view-intro{margin-top:8px;padding-top:11px}
  .subnav{flex-wrap:nowrap;overflow-x:auto;padding-bottom:3px;margin-right:-12px;padding-right:12px}
  .subnav a{white-space:nowrap}
  h2{font-size:18.5px;margin-top:28px;padding-top:13px}
  h3{font-size:13.5px}
  .kpi-grid{grid-template-columns:1fr;gap:8px}
  .kpi{padding:12px 13px}
  .kpi-value{font-size:22px}
  .ai-strip{grid-template-columns:1fr 1fr}
  .ai-mini{padding:9px}
  .ai-mini-nav{font-size:13px}
  .chart-card{padding:10px}
  .chart-toolbar{gap:8px 10px}
  .chart-control{gap:5px}
  .ctl-label{width:100%}
  .seg-btn{min-height:34px;padding:0 9px;font-size:11px}
  .legend-btn{min-height:32px}
  .ai-grid{grid-template-columns:1fr}
  .ai-card{padding:13px}
  .ai-nav{font-size:22px}
  .ai-metrics{grid-template-columns:repeat(2,minmax(0,1fr))}
  .tbl-scroll{margin:8px 0 14px}
  .chart-foot{font-size:10.5px}
  .viz-row{grid-template-columns:minmax(80px,1.1fr) minmax(48px,1fr) minmax(64px,auto);font-size:10.5px}
}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important;animation:none!important}}
@media print{.topbar,.side{display:none}.app{display:block}body{background:#fff;color:#111}.view-pane[hidden]{display:block}}
"""

APP_JS = r"""
(function(){
  // Interactive performance chart
  [].forEach.call(document.querySelectorAll('[data-chart-card]'), function(card){
    var prefix=card.getAttribute('data-prefix')||'';
    var dataEl=document.getElementById(prefix+'chart-data');
    if(!dataEl) return;
    var data; try{ data=JSON.parse(dataEl.textContent); }catch(e){ return; }
    var svgBox=document.getElementById(prefix+'chart-svg');
    var wrap=document.getElementById(prefix+'chart-wrap');
    var tip=document.getElementById(prefix+'chart-tooltip');
    var meta=document.getElementById(prefix+'chart-meta');
    if(!svgBox||!wrap) return;
    var lang=data.lang||'en';
    var state={metric:'return', range:'all', selected:{}, hover:-1};
    (data.default_selected||[]).forEach(function(id){ state.selected[id]=true; });
    var metricBtns=[].slice.call(card.querySelectorAll('[data-metric]'));
    var rangeBtns=[].slice.call(card.querySelectorAll('[data-range]'));
    var presetBtns=[].slice.call(card.querySelectorAll('[data-preset]'));
    var legendBtns=[].slice.call(card.querySelectorAll('.legend-btn'));
    var layout=null;
    var W=920,H=340,ML=58,MR=18,MT=16,MB=34;
    function day(iso){ var p=String(iso).split('-'); return Date.UTC(+p[0], (+p[1]||1)-1, +p[2]||1)/86400000; }
    function fmtDate(iso){
      var p=String(iso).split('-'); if(p.length<3) return iso;
      if(lang==='hu') return p[0]+'. '+p[1]+'. '+p[2]+'.';
      var m=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
      return m[Math.max(0,Math.min(11,(+p[1])-1))]+' '+(+p[2])+', '+p[0];
    }
    function fmtNum(v,dec){
      var neg=v<0; var s=Math.abs(v).toFixed(dec); var p=s.split('.');
      if(lang==='hu'){ p[0]=p[0].replace(/\B(?=(\d{3})+(?!\d))/g,' '); return (neg?'-':'')+p[0]+(p[1]?','+p[1]:''); }
      p[0]=p[0].replace(/\B(?=(\d{3})+(?!\d))/g,','); return (neg?'-':'')+p[0]+(p[1]?'.'+p[1]:'');
    }
    function fmtValue(v,metric){
      if(v===null||v===undefined||isNaN(v)) return '—';
      if(metric==='nav') return (lang==='hu'?'':'HUF ')+fmtNum(v,0);
      if(metric==='dd') return fmtNum(v,2)+'%';
      return (v>0?'+':'')+fmtNum(v,2)+'%';
    }
    function selectedSeries(){ return data.series.filter(function(s){ return state.selected[s.id]; }); }
    function spanDays(list){
      var lo=Infinity, hi=-Infinity;
      list.forEach(function(s){ if(s.dates.length){ lo=Math.min(lo,day(s.dates[0])); hi=Math.max(hi,day(s.dates[s.dates.length-1])); } });
      return hi>lo ? hi-lo : 0;
    }
    function rangeCutoff(latest, range){
      var d={'10D':10,'30D':30,'60D':60}[range];
      return d ? latest-d : -Infinity;
    }
    function setPressed(btns, attr, value){
      btns.forEach(function(b){ b.setAttribute('aria-pressed', String(b.getAttribute(attr)===value)); });
    }
    function clearPresets(){ presetBtns.forEach(function(b){ b.setAttribute('aria-pressed','false'); }); }
    function applyPreset(key){
      var ids=[];
      if(key==='featured') ids=data.default_selected||[];
      else if(key==='ai') ids=data.series.filter(function(s){ return s.kind==='ai'; }).map(function(s){ return s.id; });
      else if(key==='bench') ids=data.series.filter(function(s){ return s.kind==='benchmark'; }).map(function(s){ return s.id; });
      else ids=data.series.map(function(s){ return s.id; });
      if(!ids.length) return;
      state.selected={}; ids.forEach(function(id){ state.selected[id]=true; });
      setPressed(presetBtns,'data-preset',key);
      renderChart();
    }
    function updateRanges(sel){
      var span=spanDays(sel);
      var need={'10D':7,'30D':25,'60D':50};
      rangeBtns.forEach(function(b){
        var r=b.getAttribute('data-range'); var ok=(r==='all')||(span>=need[r]);
        b.disabled=!ok; if(!ok) b.title=data.range_unavailable; else b.removeAttribute('title');
        if(!ok && state.range===r) state.range='all';
      });
      setPressed(rangeBtns,'data-range',state.range);
    }
    function renderChart(){
      var sel=selectedSeries(); if(!sel.length){ sel=[data.series[0]]; state.selected[sel[0].id]=true; }
      updateRanges(sel);
      legendBtns.forEach(function(b){ b.setAttribute('aria-pressed',String(!!state.selected[b.getAttribute('data-series')])); });
      var latest=-Infinity; sel.forEach(function(s){ if(s.dates.length) latest=Math.max(latest,day(s.dates[s.dates.length-1])); });
      var cutoff=rangeCutoff(latest,state.range);
      var vis=[], allDates={};
      sel.forEach(function(s){
        var pts=[]; var peak=null;
        for(var i=0;i<s.dates.length;i++){
          var t=day(s.dates[i]); if(t<cutoff) continue;
          var nav=s.nav[i]; if(nav===null||nav===undefined||isNaN(nav)) continue;
          if(peak===null||nav>peak) peak=nav;
          pts.push({date:s.dates[i], t:t, nav:nav, peak:peak});
        }
        if(!pts.length) return;
        var base=pts[0].nav;
        pts.forEach(function(p){
          if(state.metric==='return') p.v=(p.nav/base-1)*100;
          else if(state.metric==='nav') p.v=p.nav;
          else p.v=(p.nav/p.peak-1)*100;
          allDates[p.date]=true;
        });
        vis.push({s:s, pts:pts});
      });
      var dates=Object.keys(allDates).sort();
      if(!dates.length||!vis.length){ svgBox.innerHTML='<p class="na-block">'+data.no_data+'</p>'; layout=null; if(tip) tip.hidden=true; return; }
      var x0=day(dates[0]), x1=day(dates[dates.length-1]); if(x1<=x0) x1=x0+1;
      var vals=[]; vis.forEach(function(o){ o.pts.forEach(function(p){ vals.push(p.v); }); });
      var vmin=Math.min.apply(null,vals), vmax=Math.max.apply(null,vals);
      if(state.metric!=='nav'){ vmin=Math.min(vmin,0); vmax=Math.max(vmax,0); }
      if(vmax-vmin<1e-9){ var pad=Math.max(Math.abs(vmax)*0.02,1); vmin-=pad; vmax+=pad; }
      var rg=vmax-vmin; vmin-=rg*0.08; vmax+=rg*0.08;
      if(state.metric==='nav') vmin=Math.max(0,vmin);
      function stepFor(range,n){ var raw=range/n; var mag=Math.pow(10,Math.floor(Math.log(raw)/Math.LN10)); var norm=raw/mag; var st=norm<=1?1:(norm<=2?2:(norm<=2.5?2.5:(norm<=5?5:10))); return st*mag; }
      var yStep=stepFor(vmax-vmin,4); var yLo=Math.floor(vmin/yStep)*yStep; var yHi=Math.ceil(vmax/yStep)*yStep; if(yHi<=yLo) yHi=yLo+yStep;
      var iw=W-ML-MR, ih=H-MT-MB;
      function X(t){ return ML + iw*(t-x0)/(x1-x0); }
      function Y(v){ return MT + ih*(1-(v-yLo)/(yHi-yLo)); }
      var grid='';
      for(var yv=yLo; yv<=yHi+yStep/2; yv+=yStep){
        var yy=Y(yv);
        grid+='<line x1="'+ML+'" y1="'+yy.toFixed(1)+'" x2="'+(W-MR)+'" y2="'+yy.toFixed(1)+'" stroke="var(--chart-grid)" stroke-width="1"/>';
        var lab = state.metric==='nav' ? fmtNum(yv/1000,0)+'k' : fmtNum(yv,1)+'%';
        grid+='<text x="'+(ML-7)+'" y="'+(yy+3.5).toFixed(1)+'" text-anchor="end" font-size="10.5" fill="var(--muted)">'+lab+'</text>';
      }
      if(state.metric!=='nav' && yLo<0 && yHi>0){
        grid+='<line x1="'+ML+'" y1="'+Y(0).toFixed(1)+'" x2="'+(W-MR)+'" y2="'+Y(0).toFixed(1)+'" stroke="var(--line-strong)" stroke-width="1" stroke-dasharray="4 4"/>';
      }
      var nt=Math.min(5,dates.length);
      for(var k=0;k<nt;k++){
        var idx = nt===1?0:Math.round(k*(dates.length-1)/(nt-1));
        var dt=dates[idx]; var xx=X(day(dt));
        grid+='<line x1="'+xx.toFixed(1)+'" y1="'+(H-MB)+'" x2="'+xx.toFixed(1)+'" y2="'+(H-MB+4)+'" stroke="var(--line-strong)" stroke-width="1"/>';
        grid+='<text x="'+xx.toFixed(1)+'" y="'+(H-12)+'" text-anchor="'+(k===0?'start':(k===nt-1?'end':'middle'))+'" font-size="10.5" fill="var(--muted)">'+fmtDate(dt)+'</text>';
      }
      var paths='';
      vis.forEach(function(o){
        var sp=o.pts;
        if(sp.length===1){
          paths+='<circle cx="'+X(sp[0].t).toFixed(1)+'" cy="'+Y(sp[0].v).toFixed(1)+'" r="3.5" fill="'+o.s.color+'" stroke="#0A0F18" stroke-width="1.5"/>';
          return;
        }
        var d=''; sp.forEach(function(p,i){ d+=(i?'L':'M')+X(p.t).toFixed(1)+' '+Y(p.v).toFixed(1)+' '; });
        var dash=(o.s.kind==='benchmark')?' stroke-dasharray="6 4"':'';
        paths+='<path d="'+d.trim()+'" fill="none" stroke="'+o.s.color+'" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'+dash+'/>';
        var last=sp[sp.length-1];
        paths+='<circle cx="'+X(last.t).toFixed(1)+'" cy="'+Y(last.v).toFixed(1)+'" r="3" fill="'+o.s.color+'" stroke="#0A0F18" stroke-width="1.5"/>';
      });
      var title=data.chart_title.replace('{metric}', data.metric_labels[state.metric]).replace('{range}', data.range_labels[state.range]);
      var svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+title.replace(/"/g,'&quot;')+'" preserveAspectRatio="xMidYMid meet"><title>'+title.replace(/</g,'&lt;')+'</title>'+'<rect x="0" y="0" width="'+W+'" height="'+H+'" fill="#0A0F18"/>'+grid+paths+'</svg>';
      svgBox.innerHTML=svg;
      if(meta){
        meta.textContent=data.obs_range.replace('{dates}',fmtNum(dates.length,0)).replace('{series}',fmtNum(vis.length,0)).replace('{start}',fmtDate(dates[0])).replace('{end}',fmtDate(dates[dates.length-1]));
      }
      layout={vis:vis, dates:dates, X:X, Y:Y, W:W, H:H};
      if(state.hover>=dates.length) state.hover=dates.length-1;
      if(state.hover>=0) showTip(state.hover);
      wrap.setAttribute('aria-label',title);
    }
    function valueAt(o, date){
      if(!o||!o.pts) return null;
      for(var i=0;i<o.pts.length;i++){ if(o.pts[i].date===date) return o.pts[i].v; }
      return null;
    }
    function showTip(idx){
      if(!layout||!tip||idx<0||idx>=layout.dates.length) return;
      var date=layout.dates[idx];
      var html='<div class="tt-date">'+fmtDate(date)+'</div>';
      layout.vis.forEach(function(o){
        var v=valueAt(o,date);
        html+='<div class="tt-row"><span class="tt-sw" style="background:'+o.s.color+'"></span><span class="tt-name">'+o.s.label.replace(/</g,'&lt;')+'</span><span class="tt-val">'+fmtValue(v,state.metric)+'</span></div>';
      });
      tip.innerHTML=html; tip.hidden=false;
      var xx=layout.X(day(date));
      var tw=tip.offsetWidth||190; var leftPx=(xx/layout.W)*wrap.clientWidth + 12;
      if(leftPx+tw>wrap.clientWidth-6) leftPx=(xx/layout.W)*wrap.clientWidth - tw - 12;
      tip.style.left=Math.max(4,leftPx)+'px'; tip.style.top='10px';
      state.hover=idx;
    }
    function nearestDate(clientX){
      if(!layout) return;
      var rect=wrap.getBoundingClientRect(); if(!rect.width) return;
      var x=(clientX-rect.left)/rect.width*layout.W;
      var best=0, bd=Infinity;
      for(var i=0;i<layout.dates.length;i++){ var d=Math.abs(layout.X(day(layout.dates[i]))-x); if(d<bd){bd=d;best=i;} }
      showTip(best);
    }
    wrap.addEventListener('pointermove', function(ev){ nearestDate(ev.clientX); });
    wrap.addEventListener('pointerleave', function(){ if(tip) tip.hidden=true; state.hover=-1; });
    wrap.addEventListener('focus', function(){ if(layout){ showTip(state.hover>=0?state.hover:layout.dates.length-1); } });
    wrap.addEventListener('blur', function(){ if(tip) tip.hidden=true; });
    wrap.addEventListener('keydown', function(ev){
      if(!layout) return;
      if(ev.key==='ArrowLeft'||ev.key==='ArrowRight'){
        ev.preventDefault();
        var i=state.hover<0?(ev.key==='ArrowLeft'?layout.dates.length-1:0):state.hover+(ev.key==='ArrowRight'?1:-1);
        i=Math.max(0,Math.min(layout.dates.length-1,i)); showTip(i);
      } else if(ev.key==='Escape'){ if(tip) tip.hidden=true; }
    });
    metricBtns.forEach(function(b){ b.addEventListener('click', function(){ state.metric=b.getAttribute('data-metric'); setPressed(metricBtns,'data-metric',state.metric); renderChart(); }); });
    rangeBtns.forEach(function(b){ b.addEventListener('click', function(){ if(b.disabled) return; state.range=b.getAttribute('data-range'); setPressed(rangeBtns,'data-range',state.range); renderChart(); }); });
    presetBtns.forEach(function(b){ b.addEventListener('click', function(){ applyPreset(b.getAttribute('data-preset')); }); });
    legendBtns.forEach(function(b){ b.addEventListener('click', function(){
      var id=b.getAttribute('data-series'); var count=Object.keys(state.selected).length;
      if(state.selected[id] && count<=1) return;
      if(state.selected[id]) delete state.selected[id]; else state.selected[id]=true;
      clearPresets(); renderChart();
    }); });
    legendBtns.forEach(function(b){ b.setAttribute('aria-pressed', String(!!state.selected[b.getAttribute('data-series')])); });
    renderChart();
  });

  // Sortable Portfolio Arena tables
  [].forEach.call(document.querySelectorAll('table[data-sortable]'), function(table){
    var tbody=table.querySelector('tbody'); if(!tbody) return;
    var ths=[].slice.call(table.querySelectorAll('th[data-sort-key]'));
    function getVal(row,key,type){ var raw=row.getAttribute('data-sort-'+key)||''; if(type==='num'){ var n=parseFloat(raw); return isNaN(n)?-Infinity:n; } return raw; }
    function sortBy(key, dir){
      var th=ths.filter(function(x){ return x.getAttribute('data-sort-key')===key; })[0];
      var type=th?th.getAttribute('data-sort-type'):'text';
      ths.forEach(function(x){ x.setAttribute('aria-sort', x===th ? (dir>0?'ascending':'descending') : 'none'); });
      var rows=[].slice.call(tbody.querySelectorAll('tr'));
      rows.sort(function(a,b){
        var va=getVal(a,key,type), vb=getVal(b,key,type);
        var c = type==='num' ? (va-vb) : String(va).localeCompare(String(vb));
        return c*dir || String(a.getAttribute('data-sort-portfolio')||'').localeCompare(String(b.getAttribute('data-sort-portfolio')||''));
      });
      rows.forEach(function(r){ tbody.appendChild(r); });
    }
    ths.forEach(function(th){
      var btn=th.querySelector('button'); if(!btn) return;
      btn.addEventListener('click', function(){
        var key=th.getAttribute('data-sort-key');
        var dir=th.getAttribute('aria-sort')==='descending'?1:-1;
        sortBy(key,dir);
      });
    });
  });

  // Portfolio Arena type filters
  [].forEach.call(document.querySelectorAll('.filters'), function(group){
    var scope=group.closest('.section-block')||document;
    var table=scope.querySelector('table[data-sortable]'); if(!table) return;
    var btns=[].slice.call(group.querySelectorAll('.filter-btn'));
    btns.forEach(function(b){
      b.addEventListener('click', function(){
        var f=b.getAttribute('data-filter');
        btns.forEach(function(x){ x.setAttribute('aria-pressed', String(x===b)); });
        [].forEach.call(table.querySelectorAll('tbody tr'), function(tr){
          tr.hidden = (f!=='all' && tr.getAttribute('data-group')!==f);
        });
      });
    });
  });
})();
"""

BILINGUAL_JS = r"""
(function(){
  var panes={en:document.getElementById('pane-en'),hu:document.getElementById('pane-hu')};
  var buttons=[].slice.call(document.querySelectorAll('[data-set-lang]'));
  var DEFAULT_LANG=__DEFAULT_LANG__;
  var currentView='overview';
  function applyLocale(l){
    [].forEach.call(document.querySelectorAll('[data-en][data-hu]'), function(el){
      var v=el.getAttribute('data-'+l); if(v!==null) el.textContent=v;
    });
  }
  function viewOfId(id){
    var el=document.getElementById(id); if(!el) return null;
    var vp=el.closest ? el.closest('.view-pane') : null;
    return vp ? vp.getAttribute('data-view') : null;
  }
  function showView(v, focusId){
    if(!v) v='overview';
    currentView=v;
    Object.keys(panes).forEach(function(l){
      var p=panes[l]; if(!p) return;
      [].forEach.call(p.querySelectorAll('.view-pane'), function(el){ el.hidden = el.getAttribute('data-view')!==v; });
      [].forEach.call(p.querySelectorAll('.nav-view'), function(a){
        var on=a.getAttribute('data-view')===v;
        a.classList.toggle('is-active', on);
        if(on){ a.setAttribute('aria-current','page'); } else { a.removeAttribute('aria-current'); }
      });
      [].forEach.call(p.querySelectorAll('.subnav a'), function(a){
        var on = focusId && a.getAttribute('href')==='#'+focusId;
        if(on){ a.setAttribute('aria-current','location'); } else { a.removeAttribute('aria-current'); }
      });
    });
  }
  function scrollToId(id){
    if(!id) return;
    var el=document.getElementById(id); if(!el) return;
    window.requestAnimationFrame(function(){
      try{ el.scrollIntoView({block:'start'}); }catch(e){ el.scrollIntoView(); }
    });
  }
  function onAnchorClick(e){
    var a=e.currentTarget; var href=a.getAttribute('href')||'';
    if(href.charAt(0)!=='#') return;
    e.preventDefault();
    var id=href.slice(1); var l=document.documentElement.lang;
    if(!document.getElementById(id)){ id=l+'-'+id; }
    if(!document.getElementById(id)){ return; }
    var v=viewOfId(id)||'overview';
    showView(v, id); scrollToId(id);
    try{ history.replaceState(null,'','#'+id); }catch(err){ window.location.hash=id; }
  }
  function route(){
    var h=decodeURIComponent((window.location.hash||'').replace(/^#/,''));
    if(!h){ var l0=document.documentElement.lang; showView(currentView, l0+'-attekintes'); return; }
    var m=/^(en|hu)-(.+)$/.exec(h);
    var l=m?m[1]:document.documentElement.lang;
    var id=(m?h:l+'-'+h);
    if(!document.getElementById(id)){ id=l+'-'+h; }
    var v=viewOfId(id);
    if(v){ showView(v, id); scrollToId(id); }
  }
  function setLang(l, updateUrl){
    if(!panes[l]) l=DEFAULT_LANG;
    Object.keys(panes).forEach(function(k){ if(panes[k]) panes[k].hidden=(k!==l); });
    document.documentElement.lang=l;
    buttons.forEach(function(b){ b.setAttribute('aria-pressed', String(b.getAttribute('data-set-lang')===l)); });
    applyLocale(l);
    try{ localStorage.setItem('bia-lang', l); }catch(e){}
    var m=/^#(?:en|hu)-(.+)$/.exec(window.location.hash||'');
    if(m){
      var target=l+'-'+m[1];
      if(document.getElementById(target) && viewOfId(target)){
        showView(viewOfId(target), target);
        try{ history.replaceState(null,'','#'+target); }catch(e){}
      } else { showView(currentView, null); }
    } else { showView(currentView, null); }
    if(updateUrl){
      try{ var u=new URL(window.location.href); u.searchParams.set('lang',l); history.replaceState(null,'',u); }catch(e){}
    }
  }
  buttons.forEach(function(b){ b.addEventListener('click', function(){ setLang(b.getAttribute('data-set-lang'), true); }); });
  [].forEach.call(document.querySelectorAll('.app a[href^="#"]'), function(a){ a.addEventListener('click', onAnchorClick); });
  window.addEventListener('hashchange', route);
  var init=null; try{ init=new URLSearchParams(window.location.search).get('lang'); }catch(e){}
  var hm=/^#(en|hu)-/.exec(window.location.hash||''); if(!init && hm){ init=hm[1]; }
  if(init!=='en'&&init!=='hu'){ try{ init=localStorage.getItem('bia-lang'); }catch(e){} }
  if(init!=='en'&&init!=='hu'){ init=DEFAULT_LANG; }
  setLang(init, false);
  route();
})();
"""

SINGLE_JS = r"""
(function(){
  function viewOfId(id){
    var el=document.getElementById(id); if(!el) return null;
    var vp=el.closest ? el.closest('.view-pane') : null;
    return vp ? vp.getAttribute('data-view') : null;
  }
  function showView(v, focusId){
    if(!v) v='overview';
    [].forEach.call(document.querySelectorAll('.view-pane'), function(el){ el.hidden = el.getAttribute('data-view')!==v; });
    [].forEach.call(document.querySelectorAll('.nav-view'), function(a){
      var on=a.getAttribute('data-view')===v;
      a.classList.toggle('is-active', on);
      if(on){ a.setAttribute('aria-current','page'); } else { a.removeAttribute('aria-current'); }
    });
    [].forEach.call(document.querySelectorAll('.subnav a'), function(a){
      if(focusId && a.getAttribute('href')==='#'+focusId){ a.setAttribute('aria-current','location'); } else { a.removeAttribute('aria-current'); }
    });
  }
  function go(id, doScroll){
    if(!document.getElementById(id)) return;
    var v=viewOfId(id)||'overview';
    showView(v, id);
    if(doScroll){ var el=document.getElementById(id); if(el){ window.requestAnimationFrame(function(){ try{ el.scrollIntoView({block:'start'}); }catch(e){ el.scrollIntoView(); } }); } }
  }
  [].forEach.call(document.querySelectorAll('.app a[href^="#"]'), function(a){
    a.addEventListener('click', function(e){
      var href=a.getAttribute('href')||''; if(href.charAt(0)!=='#') return; e.preventDefault();
      var id=href.slice(1); go(id, true);
      try{ history.replaceState(null,'','#'+id); }catch(err){ window.location.hash=id; }
    });
  });
  window.addEventListener('hashchange', function(){ go(decodeURIComponent((window.location.hash||'').replace(/^#/,'')), true); });
  var h=decodeURIComponent((window.location.hash||'').replace(/^#/,''));
  if(h && document.getElementById(h)){ go(h, true); } else { showView('overview', null); }
})();
"""

def _system_state(root, paper, lang):
    lr = _load_json(os.path.join(root, "reports", "last_run.json"), {}) or {}
    if lr and lr.get("ok") is True:
        issues = []
        if lr.get("macro_stale_series"): issues.append("macro stale" if lang == "en" else "makró elavult")
        if lr.get("macro_fallback_series"): issues.append("fallback" if lang == "en" else "tartalék")
        if lr.get("degraded") and not issues: issues.append(t("kpi_degraded_flag", lang))
        if issues:
            return t("kpi_sys_degraded", lang), "degraded", t("kpi_system_degraded", lang).format(issues=", ".join(issues))
        return t("kpi_sys_ok", lang), "ok", t("kpi_system_ok", lang).format(date=fmt_date(paper.get("data_asof"), lang))
    return t("kpi_sys_down", lang), "down", t("kpi_system_fail", lang)

def _topbar(root, paper, lang="hu", demo=False, bilingual=False, default_lang=None):
    init_lang = default_lang if bilingual and default_lang in LANGS else _lang(lang)
    asof = paper.get("data_asof") or t("no_data", init_lang)
    gen = paper.get("generated") or t("no_data", init_lang)
    vals = {}
    for l in LANGS:
        st, cls, _ = _system_state(root, paper, l)
        vals[l] = {"tag": t("brand_tagline", l), "status": st, "cls": cls,
                   "data": t("topbar_data", l).format(asof=fmt_date(asof, l)),
                   "gen": t("topbar_generated", l).format(gen=fmt_datetime(gen, l)),
                   "paper": t("topbar_paper", l), "aria": t("topbar_status_aria", l)}
    def dual(key):
        return f'data-en="{esc(vals["en"][key])}" data-hu="{esc(vals["hu"][key])}"'
    cls = vals[init_lang]["cls"]
    demo_badge = f'<span class="demo-badge">{esc(t("demo_badge", init_lang))}</span>' if demo else ""
    status = (f'<span class="tb-status {cls}" role="status" aria-label="{esc(vals[init_lang]["aria"])}" {dual("status")}>'
              f'<span class="dot" aria-hidden="true"></span><span>{esc(vals[init_lang]["status"])}</span></span>')
    data_el = (f'<span class="tb-data"><span {dual("data")}>{esc(vals[init_lang]["data"])}</span>'
               f'<span class="tb-sep" aria-hidden="true">·</span><span class="tb-gen" {dual("gen")}>{esc(vals[init_lang]["gen"])}</span></span>')
    lang_sw = ""
    if bilingual:
        lang_sw = ('<div class="lang-switch" role="group" aria-label="Language">'
                   f'<button type="button" class="lang-btn" data-set-lang="en" aria-pressed="{"true" if init_lang == "en" else "false"}">EN</button>'
                   f'<button type="button" class="lang-btn" data-set-lang="hu" aria-pressed="{"true" if init_lang == "hu" else "false"}">HU</button></div>')
    return ('<header class="topbar"><div class="tb-brand">' + BRAND_MARK
            + f'<span class="tb-name">{esc(t("brand_name", init_lang))}</span>'
            + f'<span class="tb-tag" {dual("tag")}>{esc(vals[init_lang]["tag"])}</span>{demo_badge}</div>'
            + f'<div class="tb-meta">{status}{data_el}{lang_sw}</div></header>')

def _body(root, lang="hu", id_prefix="", demo=False):
    """Body fragment: sidebar view navigation + top content for one language."""
    lang = _lang(lang)
    paper = load_paper(root); reg = load_regime(root); alt = load_alternatives(root); research = load_research(root)
    series = nav_series(root)
    gen_t = paper.get("generated", t("no_data", lang)); asof = paper.get("data_asof", t("no_data", lang))
    p = id_prefix
    sections = {
        "attekintes": section_overview(root, paper, lang, p),
        "nav-chart": section_performance(root, series, lang, p),
        "ranglista": section_ranklist(paper, research, lang, p, root=root),
        "tortenet": section_history(paper, research, root, lang, p),
        "allokacio": section_alloc(paper, lang, p),
        "jel": section_signal(paper, root, lang, p),
        "koltseg": section_costs(paper, research, root, lang, p),
        "alternativak": section_alternatives(alt, lang, p),
        "labor": section_lab(root, lang, p),
        "figyelo": section_watchlist(root, lang, p),
        "ai": section_ai(root, lang, p),
        "ai-portfolio": section_ai_portfolios(root, lang, p, demo=demo),
        "terv": section_plan(root, lang, p),
        "vagyon": section_wealth(root, lang, p),
        "felfuggesztett": section_suspended(paper, research, lang, p),
        "rendszer": section_status(root, lang, p, demo=demo),
        "modszertan": section_method(research, lang, p),
        "re": section_regime(reg, lang, p),
    }
    nav_inner = ""
    for idx, (vid, key, _desc, links) in enumerate(VIEWS, 1):
        first_sid = links[0][0]
        active = ' is-active' if vid == 'overview' else ''
        cur = ' aria-current="page"' if vid == 'overview' else ''
        nav_inner += (f'<a class="nav-view{active}" data-view="{vid}" id="{p}nav-{vid}" '
                      f'href="#{p}{first_sid}" aria-controls="{p}view-{vid}"{cur}>'
                      f'<span class="ni" aria-hidden="true">{idx:02d}</span><span>{esc(t(key, lang))}</span></a>')
    nav = f'<nav class="nav" aria-label="{esc(t("nav_aria", lang))}">{nav_inner}</nav>'
    side_foot = (f'<div class="side-foot"><span class="sf-badge">{esc(t("sidebar_paper_only", lang))}</span>'
                 f'<span class="sf-note">{esc(t("sidebar_footer", lang))} · {esc(t("brand_name", lang))}</span></div>')
    demo_html = f'<div class="demo-banner" role="note"><span class="demo-badge">{esc(t("demo_badge", lang))}</span> <span>{esc(t("demo_banner", lang))}</span></div>' if demo else ""
    banner = f'<div class="banner" role="status"><span class="banner-ic" aria-hidden="true">!</span> <span>{esc(t("banner", lang))}</span></div>'
    header = (f'<header class="top"><div class="hrow"><div class="brand-wrap"><div><div class="eyebrow">{esc(t("terminal_eyebrow", lang))}</div>'
              f'<h1 class="brand-big">{esc(t("terminal_title", lang))}</h1></div></div>'
              f'<div class="asof">{esc(t("asof_line", lang).format(asof=fmt_date(asof, lang), gen=fmt_datetime(gen_t, lang)))}</div></div>'
              + demo_html + banner + "</header>"
              + f'<div class="gen">{esc(t("version_line", lang).format(version=VERSION, release=pick(paper, "release", lang, RELEASE) or RELEASE))}</div>')
    panes = ""
    for vid, key, desc, links in VIEWS:
        sub = ""
        if len(links) > 1:
            sub = f'<nav class="subnav" aria-label="{esc(t("view_subnav_aria", lang))}">' + "".join(
                f'<a href="#{p}{sid}">{esc(t(nav_key, lang))}</a>' for sid, nav_key in links) + "</nav>"
        blocks = "".join(f'<div class="section-block" data-section="{p}{sid}">{sections[sid]}</div>' for sid, _ in links)
        hidden = "" if vid == "overview" else " hidden"
        panes += (f'<div class="view-pane" id="{p}view-{vid}" data-view="{vid}" role="tabpanel" aria-labelledby="{p}nav-{vid}"{hidden}>'
                  f'<div class="view-intro"><span class="view-kicker">{esc(t(key, lang))}</span><span class="view-desc">{esc(t(desc, lang))}</span></div>'
                  + sub + f'<div class="view-body">{blocks}</div></div>')
    foot = f"<footer><p>{esc(t('footer', lang).format(gen=fmt_datetime(gen_t, lang), version=VERSION))}</p></footer>"
    return (f'<a class="skip" href="#{p}attekintes">{esc(t("skip_link", lang))}</a>\n'
            f'<div class="app">\n<aside class="side"><div class="side-brand">{BRAND_MARK}<span>{esc(t("brand_name", lang))}</span></div>'
            f'<div class="side-kicker">{esc(t("nav_aria", lang))}</div>{nav}{side_foot}</aside>\n'
            f'<main id="{p}main">\n' + header + "\n" + panes + "\n" + foot + "\n</main>\n</div>")

def build_page(root, lang="hu", demo=False):
    lang = _lang(lang)
    paper = load_paper(root)
    doc = (f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">'
           f'<link rel="icon" href="{FAVICON}">'
           f'<meta name="generator" content="BIA Engine dashboard">\n<meta name="color-scheme" content="dark">\n'
           f'<title>{esc(t("page_title", lang))}</title>\n<style>{CSS}</style>\n</head>\n<body class="single">\n'
           + _topbar(root, paper, lang, demo=demo, bilingual=False) + "\n"
           + _body(root, lang, "", demo)
           + f'\n<script>{SINGLE_JS}</script>\n<script>{APP_JS}</script>\n</body>\n</html>\n')
    return doc

def render_bilingual(root=None, default_lang="en", demo=False):
    """Single HTML document with EN and HU panes (rendered by the same generator) and an EN/HU selector.
    Default language is configurable (Pi production uses Hungarian); selection persists in URL and localStorage."""
    from .paths import HOME
    root = root or str(HOME)
    default_lang = default_lang if default_lang in LANGS else "en"
    try:
        paper = load_paper(root)
        en_body = _body(root, "en", "en-", demo)
        hu_body = _body(root, "hu", "hu-", demo)
        return (f'<!DOCTYPE html>\n<html lang="{default_lang}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">'
                f'<link rel="icon" href="{FAVICON}">'
                f'<meta name="generator" content="BIA Engine dashboard (bilingual)">\n<meta name="color-scheme" content="dark">\n'
                f'<title>{esc(t("page_title", default_lang))}</title>\n<style>{CSS}</style>\n</head>\n<body class="bilingual">\n'
                + _topbar(root, paper, default_lang, demo=demo, bilingual=True, default_lang=default_lang) + "\n"
                + f'<div id="pane-en" class="lang-pane" lang="en"{" hidden" if default_lang != "en" else ""}>\n{en_body}\n</div>\n'
                + f'<div id="pane-hu" class="lang-pane" lang="hu"{" hidden" if default_lang != "hu" else ""}>\n{hu_body}\n</div>\n'
                + f"<script>{BILINGUAL_JS.replace('__DEFAULT_LANG__', json.dumps(default_lang))}</script>\n<script>{APP_JS}</script>\n</body>\n</html>\n")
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
