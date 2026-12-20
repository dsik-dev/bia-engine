#!/usr/bin/env python3
"""Build the self-contained BIA demonstration dashboard with clearly labelled SYNTHETIC data.

Deterministic: fixed seed and fixed dates, so repeated builds are byte-identical.
Output (default ./demo):
  index.html                 bilingual EN (default) / HU static dashboard, no external assets
  data/reports/*.json        synthetic report inputs (same schemas as the real engine outputs)
  data/state/...             synthetic virtual portfolio NAV/signals
  data/ledger/experiments.jsonl  synthetic discovery/validation rows matching frozen candidates
  README.md                  explains that all numbers are synthetic
No private keys, personal details, real account data, network calls or original research results are used.
Usage: python scripts/build_demo.py [--out DIR]
"""
import argparse, csv, hashlib, json, os, random, sys, math
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from v9 import dashboard as D  # noqa: E402

ASOF = "2026-12-18"
GENERATED = "2026-12-19T12:00:00Z"


def _w(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(obj, str):
        path.write_text(obj, encoding="utf-8")
    else:
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _business_days(end, n):
    d = date.fromisoformat(end)
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return list(reversed(out))


def _nav_series(seed, end_value, drift, noise, n=60):
    rng = random.Random(seed)
    dates = _business_days(ASOF, n)
    vals = [500000.0]
    for _ in range(n - 1):
        r = drift + rng.gauss(0, noise)
        vals.append(vals[-1] * (1 + r))
    scale = end_value / vals[-1]
    vals = [v * scale for v in vals]
    # keep the first point anchored to the starting capital
    shift = 500000.0 - vals[0]
    vals = [v + shift * (1 - i / (n - 1)) for i, v in enumerate(vals)]
    return list(zip(dates, [round(v, 2) for v in vals]))


def _maxdd_of(vals):
    peak = None
    dd = 0.0
    for v in vals:
        if peak is None or v > peak:
            peak = v
        if peak:
            dd = min(dd, v / peak - 1.0)
    return round(dd, 6)


def _holdout(cagr, sharpe, maxdd, final, plus, mid_cagr, mid_final, final2m):
    return {"low|500000": dict(cagr=cagr, sharpe=sharpe, maxdd=maxdd, final_huf=final, final_huf_with_50k_monthly=plus),
            "mid|500000": dict(cagr=mid_cagr, sharpe=round(sharpe * 0.9, 2), maxdd=round(maxdd * 1.05, 3), final_huf=mid_final, final_huf_with_50k_monthly=plus * 0.95),
            "low|2000000": dict(cagr=cagr, sharpe=sharpe, maxdd=maxdd, final_huf=final2m, final_huf_with_50k_monthly=plus * 4)}


def build(out_dir):
    out = Path(out_dir)
    home = out / "data"
    rdir = home / "reports"
    sdir = home / "state"
    ldir = home / "ledger"

    # ---- portfolios (synthetic) ----
    specs = [
        ("C1_crypto_trend_vt10", "challenger", 512400, dict(r=0.0012, n=0.011), 0.0248, -0.042, 0.031, 1.8,
         {"BTC-USD": 0.35, "ETH-USD": 0.20}, 0.45, "2026-12-18",
         {"BTC-USD": ["BTC-USD", "native"], "ETH-USD": ["ETH-USD", "native"]}),
        ("C3_core6_dual_mom", "challenger", 491800, dict(r=0.0009, n=0.008), 0.0178, -0.031, 0.024, 1.2,
         {"SPY": 0.3333, "EFA": 0.3333, "EEM": 0.3333}, 0.0001, "2026-12-18",
         {"SPY": ["CSPX.L", "exact"], "EFA": ["IMEU.L", "approx: Europe only instead of EAFE"], "EEM": ["EIMI.L", "exact"]}),
        ("C4_gtaa5_sma200", "challenger", 505200, dict(r=0.0006, n=0.006), 0.0104, -0.019, 0.018, 0.8,
         {"SPY": 0.25, "IEF": 0.25, "GLD": 0.25}, 0.25, "2026-12-18",
         {"SPY": ["CSPX.L", "exact"], "IEF": ["CBU7.L", "approx: 3-7y Treasury instead of 7-10y"], "GLD": ["IGLN.L", "exact"]}),
        ("AI1_infra_eqw", "challenger", 487000, dict(r=0.0007, n=0.009), 0.0075, -0.028, 0.020, 1.0,
         {"VRT": 0.3333, "ETN": 0.3333, "VST": 0.3333}, 0.0001, "2026-12-18", {"VRT": ["VRT", "native"], "ETN": ["ETN", "native"], "VST": ["VST", "native"]}),
        ("C5_riskparity_aw_vt10", "challenger", 504100, dict(r=0.0005, n=0.005), 0.0082, -0.016, 0.015, 0.6,
         {"SPY": 0.15, "TLT": 0.23, "IEF": 0.30, "GLD": 0.11, "DBC": 0.12}, 0.09, "2026-12-18",
         {"SPY": ["CSPX.L", "exact"], "TLT": ["IDTL.L", "exact"], "IEF": ["CBU7.L", "approx: 3-7y Treasury instead of 7-10y"], "GLD": ["IGLN.L", "exact"], "DBC": ["ICOM.L", "approx: different commodity index"]}),
        ("E1_spy_sma200", "challenger", 495500, dict(r=0.0008, n=0.007), 0.0154, -0.018, 0.012, 0.5,
         {"SPY": 1.0}, 0.0, "2026-12-18", {"SPY": ["CSPX.L", "exact"]}),
        ("E2_blend_C1_C3", "challenger", 509600, dict(r=0.0010, n=0.009), 0.0192, -0.024, 0.019, 1.1,
         {"SPY": 0.2, "EFA": 0.2, "EEM": 0.2, "BTC-USD": 0.1, "ETH-USD": 0.1}, 0.2, "2026-12-18",
         {"SPY": ["CSPX.L", "exact"], "EFA": ["IMEU.L", "approx: Europe only instead of EAFE"], "EEM": ["EIMI.L", "exact"], "BTC-USD": ["BTC-USD", "native"], "ETH-USD": ["ETH-USD", "native"]}),
        ("B_vwce", "benchmark", 505900, dict(r=0.0007, n=0.007), 0.0118, -0.020, 0.0, 0.0,
         {"VWCE.DE": 1.0}, 0.0, "2026-12-18", {"VWCE.DE": ["VWCE.DE", "exact"]}),
        ("B_60_40", "benchmark", 496500, dict(r=0.00055, n=0.005), 0.0096, -0.013, 0.0, 0.0,
         {"SPY": 0.6, "IEF": 0.4}, 0.0, "2026-12-18", {"SPY": ["CSPX.L", "exact"], "IEF": ["CBU7.L", "approx: 3-7y Treasury instead of 7-10y"]}),
        ("B_btc", "benchmark", 483000, dict(r=0.0014, n=0.016), 0.0224, -0.058, 0.0, 0.0,
         {"BTC-USD": 1.0}, 0.0, "2026-12-18", {"BTC-USD": ["BTC-USD", "native"]}),
        ("B_world_eq_proxy", "benchmark", 506300, dict(r=0.0007, n=0.007), 0.0126, -0.021, 0.0, 0.0,
         {"SPY": 0.6, "EFA": 0.3, "EEM": 0.1}, 0.0, "2026-12-18",
         {"SPY": ["CSPX.L", "exact"], "EFA": ["IMEU.L", "approx: Europe only instead of EAFE"], "EEM": ["EIMI.L", "exact"]}),
        ("B_cash_HUF", "benchmark", 500900, dict(r=0.00003, n=0.0001), 0.0018, 0.0, 0.0, 0.0,
         {}, 1.0, "2026-12-18", {}),
    ]
    labels_hu = {
        "C1_crypto_trend_vt10": "Kriptó trend (SMA200, 10% célvol)",
        "C3_core6_dual_mom": "Kettős momentum (6 eszközosztály)",
        "C4_gtaa5_sma200": "GTAA-5 trend (SMA200)",
        "C5_riskparity_aw_vt10": "Kockázatparitás (All-Weather)",
        "E1_spy_sma200": "[Kísérleti] S&P 500 trendszűrő (SMA200)",
        "E2_blend_C1_C3": "[Kísérleti] Kriptó trend + kettős momentum keverék",
        "AI1_infra_eqw": "[Kísérleti] AI-infrastruktúra (VRT/ETN/VST egyenlő súly)",
        "B_vwce": "VWCE (Vanguard FTSE All-World UCITS acc) vétel és tartás",
        "B_world_eq_proxy": "Passzív globális részvény (60/30/10)",
        "B_60_40": "Passzív 60/40",
        "B_btc": "BTC vétel és tartás",
        "B_cash_HUF": "HUF készpénz (3 hónapos bankközi)",
    }
    hyp_hu = {
        "C1_crypto_trend_vt10": "BTC/ETH/SOL idősor-trend, 10% célvolatilitás, hó végi újrasúlyozás",
        "C3_core6_dual_mom": "Top-3 relatív momentum 189 napon, abszolút szűrővel",
        "C4_gtaa5_sma200": "Faber GTAA: 5 eszközosztály, csak SMA200 felett",
        "C5_riskparity_aw_vt10": "Inverz-volatilitású súlyok, 10% célvol, negyedéves újrasúlyozás",
        "E1_spy_sma200": "Kísérleti, a zárolt holdout után definiálva: SPY csak SMA200 felett, különben HUF készpénz. Hosszú távú (1971–2022) USD kutatás támogatja, de zárolt teszt nincs.",
        "E2_blend_C1_C3": "Kísérleti, a holdout után definiálva: C1 és C3 50/50 keveréke; zárolt teszt nincs.",
        "AI1_infra_eqw": "Kísérleti, 2026-12-17-től: VRT/ETN/VST egyenlő súly, negyedéves újrasúlyozás, 8% sáv, alacsony költség. Nincs bizonyított előny; benchmark: VWCE.",
        "B_vwce": "A tematikus AI-portfólió benchmarkja és hosszú távú magreferencia",
        "B_world_eq_proxy": "Benchmark",
        "B_60_40": "Benchmark",
        "B_btc": "Benchmark",
        "B_cash_HUF": "Benchmark: kockázatmentes hozamküszöb",
    }
    portfolios = {}
    seeded_series = {}
    for i, (pid, role, endv, rp, ret, mdd, drag, turn, targets, cash, dec, emap) in enumerate(specs):
        nav = _nav_series(100 + i, endv, rp["r"], rp["n"])
        seeded_series[pid] = nav
        sdir.joinpath(pid).mkdir(parents=True, exist_ok=True)
        with open(sdir / pid / "nav.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["", "nav"])
            for d, v in nav:
                w.writerow([d, v])
        en_label, en_hyp = D.PORTFOLIO_EN[pid]
        portfolios[pid] = dict(id=pid, role=role, family="demo", nav=nav[-1][1], capital=500000,
                               label_en=en_label, label_hu=labels_hu[pid], hypothesis_en=en_hyp, hypothesis_hu=hyp_hu[pid],
                               ret_since_start=round(nav[-1][1] / 500000 - 1, 6), maxdd=_maxdd_of([v for _, v in nav]), days=len(nav),
                               cost_drag_pa=drag, turnover_pa=turn, current_targets=targets, last_decision=dec,
                               cash_weight=cash, exec_map=emap, nav_tail=[[d, v] for d, v in nav[-10:]],
                               blocked=False)
    suspended = {
        "C2_sector_mom_abs": "Zárolt holdout: Sharpe 0,02 (HUF-készpénz 8,7%/év felett csak 7,8%); költségérzékeny (mid költségnél negatív).",
        "C6_regime_spy_ief": "Zárolt holdout: Sharpe -0,06, nem verte a készpénzt; validációban is gyenge volt (0,20).",
        "C7_ensemble_C1_C2_C5": "Zárolt holdout: Sharpe -0,31; a C2 komponens rontotta; nem előnyösebb mint a komponensek külön.",
    }
    paper = dict(generated=GENERATED, data_asof=ASOF, release="demo-synthetic-2026.12", portfolios=portfolios, suspended=suspended)
    _w(rdir / "paper_summary.json", paper)

    # ---- regime ----
    regime = dict(label="vegyes", label_rule="pontszám: SPY>SMA200, VIX<25, USA hozamgörbe(10y-3m)>0, +0,5 BTC>SMA200, +0,5 arany>SMA200; >=3 kockázatvállaló, >=2 vegyes, különben védekező",
                  spy_above_sma200=True, spy_vs_sma200_pct=0.021, spy_drawdown_from_high=-0.043, vix=17.9, vix_1y_percentile=0.52,
                  btc_above_sma200=False, btc_vs_sma200_pct=-0.12, us_curve_10y_3m=0.28, us10y=4.21, usdhuf=352.4, usdhuf_3m_change=0.012,
                  huf_3m_interbank_pct=6.5, asof=ASOF, score=2.0)
    _w(rdir / "regime.json", regime)

    # ---- alternatives (synthetic) ----
    alt = [
        dict(name="Globális részvény (60/30/10 SPY/EFA/EEM)", name_en="Global equity (60/30/10 SPY/EFA/EEM)", name_hu="Globális részvény (60/30/10 SPY/EFA/EEM)", start="2004-01-02", end=ASOF, cagr=0.095, vol=0.185, maxdd=-0.321, sharpe=0.41, final_500k=3_120_000, final_500k_plus_50k_month=12_400_000),
        dict(name="USA részvény (SPY)", name_en="US equity (SPY)", name_hu="USA részvény (SPY)", start="2004-01-02", end=ASOF, cagr=0.112, vol=0.198, maxdd=-0.342, sharpe=0.46, final_500k=3_950_000, final_500k_plus_50k_month=15_100_000),
        dict(name="Arany (GLD)", name_en="Gold (GLD)", name_hu="Arany (GLD)", start="2004-11-18", end=ASOF, cagr=0.074, vol=0.172, maxdd=-0.301, sharpe=0.38, final_500k=2_400_000, final_500k_plus_50k_month=9_800_000),
        dict(name="60/40 (SPY/IEF)", name_en="60/40 (SPY/IEF)", name_hu="60/40 (SPY/IEF)", start="2004-01-02", end=ASOF, cagr=0.081, vol=0.112, maxdd=-0.213, sharpe=0.47, final_500k=2_620_000, final_500k_plus_50k_month=10_500_000),
        dict(name="Bitcoin (BTC-USD)", name_en="Bitcoin (BTC-USD)", name_hu="Bitcoin (BTC-USD)", start="2015-01-02", end=ASOF, cagr=0.285, vol=0.548, maxdd=-0.582, sharpe=0.59, final_500k=18_200_000, final_500k_plus_50k_month=31_000_000),
    ]
    _w(rdir / "alternatives.json", alt)

    # ---- frozen candidates + ledger (synthetic) ----
    fams = {
        "C1_crypto_trend_vt10": ["trend", {"assets": "crypto3", "lookback": 200, "kind": "sma", "vt": 0.1}],
        "C3_core6_dual_mom": ["xsmom", {"assets": "core6", "lookback": 189, "k": 3}],
        "C4_gtaa5_sma200": ["gtaa", {"assets": "gtaa5", "lookback": 200}],
        "AI1_infra_eqw": ["static_eqw", {"assets": "infra3", "rebal": "Q"}],
        "E1_spy_sma200": ["trend", {"assets": "spy", "lookback": 200}],
        "E2_blend_C1_C3": ["blend", {"a": "C1", "b": "C3", "w": 0.5}],
        "B_world_eq_proxy": ["static", {"weights": {"SPY": 0.6, "EFA": 0.3, "EEM": 0.1}}],
        "B_cash_HUF": ["cash", {"rate": "huf_3m"}],
        "C5_riskparity_aw_vt10": ["riskparity", {"assets": "allweather", "vt": 0.1, "rebal": "Q"}],
        "B_vwce": ["static", {"weights": {"VWCE.DE": 1.0}}],
        "B_60_40": ["static", {"weights": {"SPY": 0.6, "IEF": 0.4}}],
        "B_btc": ["static", {"weights": {"BTC-USD": 1.0}}],
    }
    frozen = {"frozen_at": "2026-01-15T00:00:00Z", "explore_end": "2022-12-31", "candidates": {}, "benchmarks": {}, "settings": {"demo": True}}
    ledger_rows = []
    disc_metrics = {"C1_crypto_trend_vt10": (0.11, 0.14), "C3_core6_dual_mom": (0.08, 0.10), "C4_gtaa5_sma200": (0.07, 0.09),
                    "AI1_infra_eqw": (None, None), "E1_spy_sma200": (None, None), "E2_blend_C1_C3": (None, None),
                    "B_world_eq_proxy": (0.10, 0.20), "B_cash_HUF": (0.05, None),
                    "C5_riskparity_aw_vt10": (0.09, 0.12), "B_vwce": (0.09, 0.19), "B_60_40": (0.08, 0.18), "B_btc": (0.15, 0.28)}
    for pid, (fam, params) in fams.items():
        if pid.startswith("B_"):
            frozen["benchmarks"][pid] = [fam, params]
        else:
            frozen["candidates"][pid] = [fam, params]
        h = hashlib.sha1(json.dumps([fam, params], sort_keys=True, default=str).encode()).hexdigest()[:12]
        dc, ds = disc_metrics[pid]
        vc = None if dc is None else round(dc * 1.15, 3)
        vs = None if ds is None else round(ds * 1.1, 2)
        ledger_rows.append(dict(id=f"demo:{h}", tag="demo_synthetic", family=fam, discovery_cagr=dc, discovery_sharpe=ds, validation_cagr=vc, validation_sharpe=vs))
    frozen["sha256"] = "demo" + "0" * 60
    _w(rdir / "frozen_candidates.json", frozen)
    ldir.mkdir(parents=True, exist_ok=True)
    (ldir / "experiments.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in ledger_rows), encoding="utf-8")

    # ---- holdout + research summary (synthetic) ----
    ho = {
        "C1_crypto_trend_vt10|low|500000": dict(cagr=0.18, sharpe=0.62, maxdd=-0.17, final_huf=942_000, final_huf_with_50k_monthly=1_180_000),
        "C1_crypto_trend_vt10|mid|500000": dict(cagr=0.155, sharpe=0.55, maxdd=-0.18, final_huf=860_000, final_huf_with_50k_monthly=1_100_000),
        "C1_crypto_trend_vt10|low|2000000": dict(cagr=0.18, sharpe=0.62, maxdd=-0.17, final_huf=3_820_000, final_huf_with_50k_monthly=4_650_000),
        "C3_core6_dual_mom|low|500000": dict(cagr=0.135, sharpe=0.44, maxdd=-0.15, final_huf=810_000, final_huf_with_50k_monthly=1_020_000),
        "C3_core6_dual_mom|mid|500000": dict(cagr=0.118, sharpe=0.39, maxdd=-0.16, final_huf=765_000, final_huf_with_50k_monthly=970_000),
        "C3_core6_dual_mom|low|2000000": dict(cagr=0.135, sharpe=0.44, maxdd=-0.15, final_huf=3_260_000, final_huf_with_50k_monthly=4_050_000),
        "C4_gtaa5_sma200|low|500000": dict(cagr=0.09, sharpe=0.31, maxdd=-0.19, final_huf=690_000, final_huf_with_50k_monthly=870_000),
        "C4_gtaa5_sma200|mid|500000": dict(cagr=0.075, sharpe=0.26, maxdd=-0.20, final_huf=650_000, final_huf_with_50k_monthly=820_000),
        "C4_gtaa5_sma200|low|2000000": dict(cagr=0.09, sharpe=0.31, maxdd=-0.19, final_huf=2_780_000, final_huf_with_50k_monthly=3_460_000),
        "AI1_infra_eqw|low|500000": dict(cagr=0.05, sharpe=0.18, maxdd=-0.24, final_huf=600_000, final_huf_with_50k_monthly=760_000),
        "AI1_infra_eqw|mid|500000": dict(cagr=0.04, sharpe=0.14, maxdd=-0.25, final_huf=580_000, final_huf_with_50k_monthly=730_000),
        "AI1_infra_eqw|low|2000000": dict(cagr=0.05, sharpe=0.18, maxdd=-0.24, final_huf=2_420_000, final_huf_with_50k_monthly=3_040_000),
        "E1_spy_sma200|low|500000": dict(cagr=0.12, sharpe=0.40, maxdd=-0.16, final_huf=780_000, final_huf_with_50k_monthly=980_000),
        "E1_spy_sma200|mid|500000": dict(cagr=0.105, sharpe=0.35, maxdd=-0.17, final_huf=740_000, final_huf_with_50k_monthly=930_000),
        "E1_spy_sma200|low|2000000": dict(cagr=0.12, sharpe=0.40, maxdd=-0.16, final_huf=3_140_000, final_huf_with_50k_monthly=3_900_000),
        "E2_blend_C1_C3|low|500000": dict(cagr=0.14, sharpe=0.45, maxdd=-0.16, final_huf=820_000, final_huf_with_50k_monthly=1_030_000),
        "E2_blend_C1_C3|mid|500000": dict(cagr=0.12, sharpe=0.39, maxdd=-0.17, final_huf=770_000, final_huf_with_50k_monthly=970_000),
        "E2_blend_C1_C3|low|2000000": dict(cagr=0.14, sharpe=0.45, maxdd=-0.16, final_huf=3_320_000, final_huf_with_50k_monthly=4_120_000),
        "B_world_eq_proxy|low|500000": dict(cagr=0.14, sharpe=0.44, maxdd=-0.17, final_huf=826_000, final_huf_with_50k_monthly=1_040_000),
        "B_world_eq_proxy|mid|500000": dict(cagr=0.125, sharpe=0.40, maxdd=-0.18, final_huf=790_000, final_huf_with_50k_monthly=995_000),
        "B_world_eq_proxy|low|2000000": dict(cagr=0.14, sharpe=0.44, maxdd=-0.17, final_huf=3_360_000, final_huf_with_50k_monthly=4_160_000),
        "B_cash_HUF|low|500000": dict(cagr=0.075, sharpe=0.0, maxdd=0.0, final_huf=670_000, final_huf_with_50k_monthly=855_000),
        "B_cash_HUF|mid|500000": dict(cagr=0.075, sharpe=0.0, maxdd=0.0, final_huf=670_000, final_huf_with_50k_monthly=855_000),
        "B_cash_HUF|low|2000000": dict(cagr=0.075, sharpe=0.0, maxdd=0.0, final_huf=2_680_000, final_huf_with_50k_monthly=3_340_000),
        "C5_riskparity_aw_vt10|low|500000": dict(cagr=0.087, sharpe=0.33, maxdd=-0.14, final_huf=682_000, final_huf_with_50k_monthly=862_000),
        "C5_riskparity_aw_vt10|mid|500000": dict(cagr=0.072, sharpe=0.29, maxdd=-0.15, final_huf=640_000, final_huf_with_50k_monthly=815_000),
        "C5_riskparity_aw_vt10|low|2000000": dict(cagr=0.087, sharpe=0.33, maxdd=-0.14, final_huf=2_740_000, final_huf_with_50k_monthly=3_410_000),
        "B_vwce|low|500000": dict(cagr=0.135, sharpe=0.42, maxdd=-0.17, final_huf=814_000, final_huf_with_50k_monthly=1_028_000),
        "B_vwce|mid|500000": dict(cagr=0.12, sharpe=0.38, maxdd=-0.18, final_huf=780_000, final_huf_with_50k_monthly=985_000),
        "B_vwce|low|2000000": dict(cagr=0.135, sharpe=0.42, maxdd=-0.17, final_huf=3_300_000, final_huf_with_50k_monthly=4_100_000),
        "B_60_40|low|500000": dict(cagr=0.10, sharpe=0.38, maxdd=-0.13, final_huf=731_000, final_huf_with_50k_monthly=940_000),
        "B_60_40|mid|500000": dict(cagr=0.088, sharpe=0.34, maxdd=-0.14, final_huf=700_000, final_huf_with_50k_monthly=905_000),
        "B_60_40|low|2000000": dict(cagr=0.10, sharpe=0.38, maxdd=-0.13, final_huf=2_950_000, final_huf_with_50k_monthly=3_700_000),
        "B_btc|low|500000": dict(cagr=0.21, sharpe=0.55, maxdd=-0.28, final_huf=1_050_000, final_huf_with_50k_monthly=1_320_000),
        "B_btc|mid|500000": dict(cagr=0.19, sharpe=0.50, maxdd=-0.30, final_huf=980_000, final_huf_with_50k_monthly=1_240_000),
        "B_btc|low|2000000": dict(cagr=0.21, sharpe=0.55, maxdd=-0.28, final_huf=4_220_000, final_huf_with_50k_monthly=5_220_000),
        "C2_sector_mom_abs|low|500000": dict(cagr=0.051, sharpe=0.02, maxdd=-0.21, final_huf=610_000, final_huf_with_50k_monthly=780_000),
        "C6_regime_spy_ief|low|500000": dict(cagr=0.045, sharpe=-0.06, maxdd=-0.18, final_huf=598_000, final_huf_with_50k_monthly=765_000),
        "C7_ensemble_C1_C2_C5|low|500000": dict(cagr=0.035, sharpe=-0.31, maxdd=-0.22, final_huf=570_000, final_huf_with_50k_monthly=730_000),
    }
    research = dict(experiments_recorded=1200, experiments_valid=860, invalidated_tags=["demo_grid_old"],
                    invalidation_reasons_hu=["demó: egy korábbi kísérlet-rács belső ellenőrzési hibával készült, ezért érvénytelen; csak a példa kedvéért szerepel."],
                    invalidation_reasons_en=["demo: an earlier experiment grid failed an internal check and is invalid; shown for illustration only."],
                    frozen_sha256="demo" + "0" * 60, frozen_at="2026-01-15T00:00:00Z",
                    phases=dict(discovery="2004-12..2018-12", validation="2019-01..2022-12",
                                holdout_hu="2023-01..jelen (egyszeri futtatás)", holdout_en="2023-01..present (one-time run)"),
                    grid_share_beating_6040_both_windows=0.081, holdout=ho)
    _w(rdir / "research_summary.json", research)

    # ---- signals ----
    asset_feats = {
        "C1_crypto_trend_vt10": {"BTC-USD": (0.12, 0.34, True, 0.42), "ETH-USD": (0.09, 0.31, True, 0.46)},
        "C3_core6_dual_mom": {"SPY": (0.05, 0.11, True, 0.14), "EFA": (0.04, 0.09, True, 0.16), "EEM": (0.03, 0.07, False, 0.19)},
        "C4_gtaa5_sma200": {"SPY": (0.05, 0.11, True, 0.14), "IEF": (0.01, 0.02, False, 0.07), "GLD": (0.04, 0.08, True, 0.13)},
        "AI1_infra_eqw": {"VRT": (-0.06, 0.05, False, 0.44), "ETN": (0.02, 0.12, True, 0.25), "VST": (0.01, 0.09, True, 0.31)},
        "B_world_eq_proxy": {"SPY": (0.05, 0.11, True, 0.14), "EFA": (0.04, 0.09, True, 0.16), "EEM": (0.03, 0.07, False, 0.19)},
        "C5_riskparity_aw_vt10": {"SPY": (0.05, 0.11, True, 0.14), "TLT": (0.01, 0.03, False, 0.12), "IEF": (0.01, 0.02, False, 0.07), "GLD": (0.04, 0.08, True, 0.13), "DBC": (0.02, 0.05, True, 0.16)},
        "E1_spy_sma200": {"SPY": (0.05, 0.11, True, 0.14)},
        "E2_blend_C1_C3": {"SPY": (0.05, 0.11, True, 0.14), "EFA": (0.04, 0.09, True, 0.16), "EEM": (0.03, 0.07, False, 0.19), "BTC-USD": (0.12, 0.34, True, 0.42), "ETH-USD": (0.09, 0.31, True, 0.46)},
        "B_vwce": {"VWCE.DE": (0.04, 0.10, True, 0.14)},
        "B_60_40": {"SPY": (0.05, 0.11, True, 0.14), "IEF": (0.01, 0.02, False, 0.07)},
        "B_btc": {"BTC-USD": (0.12, 0.34, True, 0.42)},
    }
    rules = {
        "C1_crypto_trend_vt10": ("BTC/ETH/SOL time-series trend, 10% target volatility, month-end rebalancing", "BTC/ETH/SOL időszeriális trend, 10% célvolatilitás, hó végi újrasúlyozás"),
        "C3_core6_dual_mom": ("Top-3 relative momentum over 189 days, with absolute filter", "Top-3 relatív momentum 189 nap, abszolút szűrővel"),
        "C4_gtaa5_sma200": ("Faber GTAA: 5 asset classes, only above SMA200", "Faber GTAA: 5 eszközosztály, csak SMA200 felett"),
        "AI1_infra_eqw": ("Equal-weight AI infrastructure, quarterly rebalance, 8% band", "Egyenlő súlyú AI-infrastruktúra, negyedéves újrasúlyozás, 8% sáv"),
        "B_world_eq_proxy": ("Static 60/30/10 SPY/EFA/EEM buy-and-hold", "Statikus 60/30/10 SPY/EFA/EEM vétel-és-tartás"),
        "B_cash_HUF": ("HUF 3-month interbank cash", "HUF 3 hónapos bankközi készpénz"),
        "C5_riskparity_aw_vt10": ("Inverse-volatility weights, 10% target vol, quarterly", "Inverz-volatilitású súlyok, 10% célvol, negyedéves"),
        "E1_spy_sma200": ("SPY only above SMA200, otherwise HUF cash", "Csak SPY SMA200 felett, különben HUF készpénz"),
        "E2_blend_C1_C3": ("50/50 blend of C1 and C3", "C1 és C3 50/50 keveréke"),
        "B_vwce": ("VWCE buy-and-hold benchmark", "VWCE vétel-és-tartás benchmark"),
        "B_60_40": ("Static 60/40 SPY/IEF buy-and-hold", "Statikus 60/40 SPY/IEF vétel-és-tartás"),
        "B_btc": ("BTC buy-and-hold benchmark", "BTC vétel-és-tartás benchmark"),
    }
    for pid in portfolios:
        sig = dict(decision_date=ASOF, executes="next bar close", targets=portfolios[pid]["current_targets"], cash=portfolios[pid]["cash_weight"],
                   rule_en=rules[pid][0], rule_hu=rules[pid][1], features={})
        for a, (r126, r252, above, vol) in asset_feats.get(pid, {}).items():
            sig["features"][a] = dict(ret_126d=r126, ret_252d=r252, above_sma200=above, vol_60d_ann=vol)
        (sdir / pid / "signals.jsonl").write_text(json.dumps(sig, ensure_ascii=False) + "\n", encoding="utf-8")

    # ---- watchlist (synthetic) ----
    pm = lambda px, d1, m1, m3, y12, dd, vol, stale=False: dict(last_date=ASOF, stale=stale, price=px, ret_1d=d1, ret_1m=m1, ret_3m=m3, ret_12m_huf=y12, dd_from_52w_high=dd, vol_60d=vol)
    items = {
        "VWCE": dict(sym="VWCE.DE", kind="etf", name="Vanguard FTSE All-World UCITS ETF (USD) Acc", isin="IE00BK5BQT80", ccy="EUR",
                     listing="Xetra (VWCE), EUR", note="Passive global equity reference; TER 0.14%, accumulating (justETF, 2026-12-17).",
                     note_en="Passive global equity reference; TER 0.14%, accumulating (justETF, 2026-12-17).",
                     note_hu="Passzív globális részvény-referencia; TER 0,14%, akkumuláló (justETF, 2026-12-17).",
                     price_metrics=pm(142.50, 0.004, 0.021, 0.034, 0.098, -0.032, 0.11),
                     status="Megfigyelés (passzív referencia)", status_reasons=["hosszú távú globális részvény-benchmark; nem kereskedési jel"]),
        "VRT": dict(sym="VRT", kind="stock", name="Vertiv Holdings Co", ccy="USD",
                    theme="data-centre infrastructure: power management and air/liquid thermal management, AI rack-scale computing",
                    theme_en="data-centre infrastructure: power management and air/liquid thermal management, AI rack-scale computing",
                    theme_hu="adatközpont-infrastruktúra: áram-menedzsment és léghűtéses/folyadékhűtéses termikus menedzsment, AI rack-méretű számítás",
                    status="Emelt lefelé-kockázat és értékeltségi kockázat",
                    status_en="Elevated downside and valuation risk", status_hu="Emelt lefelé-kockázat és értékeltségi kockázat",
                    status_reasons_en=["elevated valuation (P/E 28, P/FCF 31)", "below SMA200, -18% from the 52-week high"],
                    status_reasons_hu=["emelt értékeltség (P/E 28, P/FCF 31)", "az SMA200 alatt, a 52 hetes csúcstól -18%"],
                    price_metrics=pm(88.40, -0.006, 0.012, 0.045, 0.071, -0.18, 0.39),
                    sec=dict(facts_en=["Demo facts: data-centre power and cooling products.", "Demo facts: quarterly revenue grew double digits."],
                             facts_hu=["Demó tények: adatközponti áramellátási és hűtési termékek.", "Demó tények: a negyedéves árbevétel kétszámjegyű ütemben nőtt."],
                             risks_en=["Demo risks: customer concentration and valuation.", "Demo risks: supply-chain constraints."],
                             risks_hu=["Demó kockázatok: vevőkoncentráció és értékeltség.", "Demó kockázatok: ellátásilánc-korlátok."],
                             url="https://www.sec.gov/Archives/edgar/data/0000000000/demo-10k.htm"),
                    fundamentals=dict(available=True, fiscal_year_end="2025-12-31", filed="2026-02-14", revenue=8.1e9, revenue_growth=0.14, op_margin=0.19, fcf=1.1e9),
                    valuation=dict(net_debt=1.2e9, pe=28.4, p_fcf=31.2, p_sales=3.8, market_cap_usd=33.5e9),
                    vwce_overlap_est=dict(approx_weight_pct=0.08, assumption="demo estimate", assumption_en="demo estimate", assumption_hu="demó becslés")),
        "ETN": dict(sym="ETN", kind="stock", name="Eaton Corp plc", ccy="USD",
                    theme="electrical power distribution and management; data-centre electrification; Aerospace, Vehicle, eMobility segments too",
                    theme_en="electrical power distribution and management; data-centre electrification; Aerospace, Vehicle, eMobility segments too",
                    theme_hu="villamos energia-elosztás és -menedzsment; adatközpont-villamosítás; Aerospace, Vehicle, eMobility üzletágak is",
                    status="Emelt lefelé-kockázat", status_en="Elevated downside risk", status_hu="Emelt lefelé-kockázat",
                    status_reasons_en=["below SMA200, -7% from the 52-week high"], status_reasons_hu=["az SMA200 alatt, a 52 hetes csúcstól -7%"],
                    price_metrics=pm(284.10, 0.002, 0.026, 0.051, 0.112, -0.07, 0.24),
                    sec=dict(facts_en=["Demo facts: diversified electrical equipment maker."], facts_hu=["Demó tények: diverzifikált elektromos berendezésgyártó."],
                             risks_en=["Demo risks: cyclical industrial demand."], risks_hu=["Demó kockázatok: ciklikus ipari kereslet."],
                             url="https://www.sec.gov/Archives/edgar/data/0000000001/demo-10k.htm"),
                    fundamentals=dict(available=True, fiscal_year_end="2025-12-31", filed="2026-02-20", revenue=26.4e9, revenue_growth=0.08, op_margin=0.18, fcf=3.4e9),
                    valuation=dict(net_debt=7.8e9, pe=31.5, p_fcf=35.0, p_sales=4.5, market_cap_usd=112.0e9),
                    vwce_overlap_est=dict(approx_weight_pct=0.09, assumption="demo estimate", assumption_en="demo estimate", assumption_hu="demó becslés")),
        "VST": dict(sym="VST", kind="stock", name="Vistra Corp", ccy="USD",
                    theme="power generation and retail/wholesale supply (ERCOT, PJM); nuclear (Comanche Peak), gas, coal, solar+storage",
                    theme_en="power generation and retail/wholesale supply (ERCOT, PJM); nuclear (Comanche Peak), gas, coal, solar+storage",
                    theme_hu="áramtermelés és lakossági/üzleti kiskereskedelem (ERCOT, PJM); nukleáris (Comanche Peak), gáz, szén, nap+tároló",
                    status="Emelt lefelé-kockázat és értékeltségi kockázat", status_en="Elevated downside and valuation risk", status_hu="Emelt lefelé-kockázat és értékeltségi kockázat",
                    status_reasons_en=["elevated valuation (P/E 22, P/FCF 19)", "below SMA200, -14% from the 52-week high"],
                    status_reasons_hu=["emelt értékeltség (P/E 22, P/FCF 19)", "az SMA200 alatt, a 52 hetes csúcstól -14%"],
                    price_metrics=pm(71.25, -0.001, 0.018, 0.039, 0.064, -0.14, 0.33),
                    sec=dict(facts_en=["Demo facts: integrated power producer and retailer."], facts_hu=["Demó tények: integrált áramtermelő és kiskereskedő."],
                             risks_en=["Demo risks: commodity and regulatory exposure."], risks_hu=["Demó kockázatok: árupiaci és szabályozási kitettség."],
                             url="https://www.sec.gov/Archives/edgar/data/0000000002/demo-10k.htm"),
                    fundamentals=dict(available=True, fiscal_year_end="2025-12-31", filed="2026-02-27", revenue=17.2e9, revenue_growth=0.06, op_margin=0.16, fcf=2.2e9),
                    valuation=dict(net_debt=12.4e9, pe=22.0, p_fcf=19.0, p_sales=2.1, market_cap_usd=24.0e9),
                    vwce_overlap_est=dict(approx_weight_pct=0.04, assumption="demo estimate", assumption_en="demo estimate", assumption_hu="demó becslés")),
        "ANTHROPIC": dict(sym=None, kind="private", name="Anthropic PBC", ccy="USD",
                          listing_en="Private company (no public ticker)", listing_hu="Privát társaság (nincs nyilvános ticker)",
                          theme_en="AI laboratories / large language models (Claude)", theme_hu="AI-laboratóriumok / nagy nyelvi modellek (Claude)",
                          note_en="Private company; not a directly investable security, no public exchange price, SEC 10-K or market capitalisation. The radar tracks it as a theme.",
                          note_hu="Privát társaság; nem közvetlenül befektethető értékpapír, nincs nyilvános tőzsdei árfolyam, SEC 10-K vagy piaci kapitalizáció. A radar téma-követésként tartja nyilván.",
                          status_en="Private company – not directly investable", status_hu="Privát cég – nem közvetlenül befektethető",
                          status_reasons_en=["no public market price or SEC data", "theme tracking; no direct investment vehicle in the BIA universe"],
                          status_reasons_hu=["nincs nyilvános tőzsdei ár és SEC-adat", "téma-követés; közvetlen befektetési eszköz nincs a BIA univerzumában"],
                          price_metrics={}, fundamentals=dict(available=False, note="private company: no public financial data")),
    }
    _w(rdir / "watchlist.json", dict(generated=GENERATED, thresholds=dict(P_E=40.0, P_FCF=50.0, stale_days=5), items=items))

    # ---- research lab (synthetic) ----
    cfgs = [
        ("L01", "Century trend (demo)", "Százados trend (demó)", 0.09, 6.1, 0.48, 7.2, -10.2, -0.07, 6.6, 1.49, 1.54, "rejected"),
        ("L02", "Trend filter, 10% vol target (demo)", "Trendszűrő, 10% célvol (demó)", 0.18, 6.9, 0.61, 9.4, -13.4, 0.14, 8.2, 0.95, 1.03, "rejected"),
        ("L03", "Permanent portfolio + filter (demo)", "Permanent portfólió + szűrő (demó)", 0.26, 7.8, 0.80, 11.2, -10.1, 0.50, 12.5, 1.36, 0.65, "weak"),
        ("L04", "VRP rule (demo)", "VRP szabály (demó)", 0.50, 10.4, 0.68, 17.5, -30.9, 0.43, 15.7, 0.66, 0.13, "weak"),
        ("L05", "Equal-weight trend (demo)", "Egyenlő súlyú trend (demó)", 0.18, 7.1, 0.59, 8.5, -11.4, 0.10, 6.1, 1.09, 1.27, "rejected"),
        ("L06", "Quarterly trend (demo)", "Negyedéves trend (demó)", 0.16, 6.6, 0.53, 7.0, -8.1, 0.14, 9.5, 0.74, 0.77, "rejected"),
    ]
    lab_cfgs = []
    for i, le, lh, ds, dc, vs, vc, dd, g_s, gc, to, co, v in cfgs:
        lab_cfgs.append(dict(id=i, label_en=le, label_hu=lh, discovery=dict(sharpe=ds, cagr=dc / 100), validation=dict(sharpe=vs, cagr=vc / 100, maxdd=dd / 100),
                             diagnostic=dict(sharpe=g_s, cagr=gc / 100), turnover_pa=to, cost_drag_pa=co / 100, verdict=v,
                             dsr_validation=round(min(0.95, max(0.5, 0.72 + 0.04 * vs)), 2)))
    lab = dict(schema_version="bia.lab_summary/1", generated_utc=GENERATED, tag="demo_synthetic",
               counts=dict(total=6, candidate=0, weak=2, rejected=4, error=0, runs_recorded=24), configs=lab_cfgs,
               robustness=dict(method="demo synthetic diagnostics", pbo_cscv=0.08, pbo_blocks=16, pbo_trials=27, pbo_window="2012-08-01..2022-12-30"),
               benchmarks={"B_world_eq": dict(discovery=dict(sharpe=0.24, cagr=0.087), validation=dict(sharpe=0.71, cagr=0.173), diagnostic=dict(sharpe=0.38, cagr=0.14)),
                           "B_60_40": dict(discovery=dict(sharpe=0.25, cagr=0.085), validation=dict(sharpe=0.79, cagr=0.156), diagnostic=dict(sharpe=0.13, cagr=0.095)),
                           "B_cash": dict(discovery=dict(sharpe=0.0, cagr=0.056), validation=dict(sharpe=0.0, cagr=0.031), diagnostic=dict(sharpe=0.0, cagr=0.087))},
               tax=dict(breakeven_gross_cagr_to_match_taxfree_gov_bond={"h1": 0.0647, "h3": 0.0641, "h5": 0.0636, "h10": 0.0625, "h20": 0.0608},
                        tbsz_breakeven_gross_cagr={"h1": 0.055, "h3": 0.055, "h5": 0.055, "h10": 0.055, "h20": 0.055}))
    _w(rdir / "lab_summary.json", lab)

    # ---- local AI report (synthetic validated decision, clearly labelled) ----
    pids = list(portfolios)
    dec = dict(
        schema_version="bia.decision/1",
        snapshot_ref=dict(data_asof=ASOF, generated_utc=GENERATED),
        summary_en="Demo output: the virtual portfolios are in warm-up, macro data is fresh, and no strategy has proven evidence yet.",
        summary_hu="Demo output: the virtual portfolios are in warm-up, macro data is fresh, and no strategy has proven evidence yet.",
        market_assessment=dict(view="Mixed market with neutral signals; demo snapshot.", confidence=0.55,
                               key_risks=["Demo risk: short forward history", "Demo risk: currency exposure", "Demo risk: cost assumptions"]),
        strategy_comparison=[dict(portfolio_id=pid, assessment=f"Demo assessment: {pid} is in warm-up; not enough forward evidence.", evidence_strength="none_warmup") for pid in pids],
        proposed_virtual_allocation=dict(portfolio_id="LLM_DEMO_01", capital_huf=500000, weights={"SPY": 0.4, "IEF": 0.3}, cash_weight=0.3,
                                         rationale="Demo rationale: a simple balanced paper proposal used to show the deterministic gate and rendering."),
        research_opportunities=[dict(topic="Demo topic: cost sensitivity at small capital", rationale="Fixed fees dominate small orders in the demo model.", data_needed="Broker fee schedules")],
        limitations=["Demo limitation: synthetic values", "Demo limitation: not investment advice"],
    )
    tr = dict(
        summary_hu="Demó kimenet: a virtuális portfóliók bemelegítés alatt állnak, a makró-adat friss, és egyetlen stratégia sem rendelkezik bizonyított előnnyel.",
        market_view_hu="Vegyes piac semleges jelekkel; demó pillanatkép.",
        key_risks_hu=["Demó kockázat: rövid előretekintő történet", "Demó kockázat: devizakitettség", "Demó kockázat: költségfeltételezések"],
        strategy_assessments_hu={pid: f"Demó értékelés: {pid} bemelegítés alatt áll; nincs elég előretekintő bizonyíték." for pid in pids},
        research_opportunities_hu=[dict(topic="Demó téma: költségérzékenység kis tőkén", rationale="A fix díjak uralják a kis megbízásokat a demó modellben.", data_needed="Bróker díjszabások")],
        limitations_hu=["Demó korlát: szintetikus értékek", "Demó korlát: nem befektetési tanács"],
        allocation_rationale_hu="Demó indoklás: egyszerű kiegyensúlyozott papír-javaslat a determinisztikus kapu és a megjelenítés bemutatásához.",
    )
    ai = dict(schema_version="bia.ai_analyst_report/1", generated_utc=GENERATED, ok=True, model="demo-local-model", host="local", language="en",
              prompt_version="bia.ai.prompt.en/1.0", snapshot=dict(data_asof=ASOF, generated_utc=GENERATED), validation=dict(ok=True, schema="bia.decision/1", errors=[], attempts=1),
              calls=[dict(latency_s=12.4, eval_count=950)], error=None, decision=dec, facts=dict(data_asof=ASOF), policy="Demo output, synthetic values, paper only.",
              localization=dict(ok=True, translation=tr))
    _w(rdir / "ai_analyst.json", ai)

    # ---- satellites, contributions, wealth ----
    sat_keys = ["passziv_vilag_reszveny", "novekedesi_ETF (50% Nasdaq-100 + 50% vilag)", "60/40 vilag/kotveny", "HUF_penzpiac",
                "krypto_trend C1 (olcso)", "aktiv_multiasset C3 (olcso bróker)", "aktiv_multiasset C3 (kozepes koltseg)", "BTC_buy_hold"] + \
               [f"core_satellite {x}% C1 trend, maradek vilag reszveny" for x in (5, 10, 20)] + \
               [f"core_satellite {x}% BTC buy&hold, maradek vilag reszveny" for x in (5, 10)]
    sat = {"sample": "2018-01-31..2026-11-30 (demo, synthetic)", "sample_en": "2018-01-31..2026-11-30 (demo, synthetic)", "sample_hu": "2018-01-31..2026-11-30 (demó, szintetikus)", "portfolios": {}}
    for i, k in enumerate(sat_keys):
        c = 0.06 + (i % 5) * 0.012
        sat["portfolios"][k] = dict(cagr=c, vol=0.09 + (i % 4) * 0.05, maxdd=-(0.10 + (i % 4) * 0.05), worst_12m=-(0.04 + (i % 3) * 0.04))
    _w(rdir / "satellites.json", sat)
    # No personal deposit history in the synthetic demo: virtual portfolios are independent accounts.
    try:
        (sdir / "contributions.json").unlink()
    except FileNotFoundError:
        pass

    prof = {"konzervativ": (0.061, 0.09, -0.14), "kiegyensulyozott": (0.072, 0.13, -0.21), "novekedesi": (0.082, 0.17, -0.29),
            "100%_reszveny": (0.088, 0.19, -0.33), "100%_HUF_cash": (0.058, 0.03, 0.0)}
    profiles = {}
    for i, (k, (cagr, vol, mdd)) in enumerate(prof.items()):
        boot = {}
        for sc, corr in (("kozponti_-1.5%/ev", 0.015), ("konzervativ_-3%/ev", 0.03)):
            boot[sc] = {}
            for y in (5, 10, 20):
                dep = 125000 * 12 * y
                n = (1 + max(0.005, cagr - corr)) ** y
                p50 = round(dep * (0.55 + 0.45 * n), 0)
                boot[sc][str(y)] = {"125000": dict(deposited=dep,
                                     net_real={"p5": round(p50 * 0.68, 0), "p50": p50, "p95": round(p50 * 1.38, 0)},
                                     p_below_real_deposits=round(max(0.05, min(0.9, 0.5 - (cagr - corr) * 4)), 2))}
        profiles[k] = dict(cagr=cagr, vol=vol, maxdd=mdd, bootstrap=boot)
    ce = {
        "Demo low-cost broker": {"label_en": "Demo low-cost broker", "label_hu": "Demó olcsó bróker", "125000": {"havi": {"costs": 14500, "xirr_net": 0.0615}, "negyedeves": {"costs": 9200, "xirr_net": 0.0628}}},
        "Demo bank broker": {"label_en": "Demo bank broker", "label_hu": "Demó bankbróker", "125000": {"havi": {"costs": 68400, "xirr_net": 0.0498}, "negyedeves": {"costs": 51200, "xirr_net": 0.0531}}},
        "Demo zero-fee": {"label_en": "Demo zero-fee", "label_hu": "Demó díjmentes", "125000": {"havi": {"costs": 0, "xirr_net": 0.0663}, "negyedeves": {"costs": 0, "xirr_net": 0.0663}}},
    }
    cap = {str(m): {"3.0%": m * 12 / 0.03, "3.5%": m * 12 / 0.035, "4.0%": m * 12 / 0.04} for m in (50000, 100000, 150000, 250000)}
    wealth = dict(sample_en="2010-01-31..2026-11-30 (demo, synthetic)", sample_hu="2010-01-31..2026-11-30 (demó, szintetikus)",
                  note_en="Demo simulation with synthetic inputs for layout illustration only.",
                  note_hu="Demó szimuláció szintetikus bemenetekkel, kizárólag a megjelenítés illusztrálására.",
                  sample="2010-01-31..2026-11-30 (demo, synthetic)", note="Demo simulation with synthetic inputs.",
                  profiles=profiles, cost_efficiency_last10y_world_equity=ce, capital_needed=cap)
    _w(rdir / "wealth.json", wealth)

    # ---- AI paper portfolios (synthetic, 4 independent forward portfolios) ----
    ai_pf = {
        "LLM_Q3_8B_v1": dict(label_hu="AI portfólió – Qwen3 8B (v1)", label_en="AI portfolio – Qwen3 8B (v1)", model="qwen3:8b", role="ai_challenger",
                             benchmark="B_vwce", prompt_version="bia.ai.portfolio_prompt/1.0", registered_asof_bar="2026-12-16", last_bar=ASOF, days=3,
                             nav=500240.0, capital=500000, ret_since_start=0.00048, maxdd=-0.0012,
                             weights={"VWCE.DE": 0.30, "CSPX.L": 0.20, "IDTL.L": 0.10, "IGLN.L": 0.10, "ICOM.L": 0.10, "IWDP.L": 0.10, "VST": 0.05, "VRT": 0.05},
                             cash_weight=0.0, last_decision_data_asof="2026-12-18", pending_decision_data_asof=None, trades_count=8, cost_total_huf=4320.0, blocked=None),
        "LLM_Q35_9B_v1": dict(label_hu="AI portfólió – Qwen3.5 9B (v1)", label_en="AI portfolio – Qwen3.5 9B (v1)", model="qwen3.5:9b", role="ai_challenger",
                              benchmark="B_vwce", prompt_version="bia.ai.portfolio_prompt/1.0", registered_asof_bar="2026-12-16", last_bar=ASOF, days=3,
                              nav=499880.0, capital=500000, ret_since_start=-0.00024, maxdd=-0.0021,
                              weights={"VWCE.DE": 0.285, "CSPX.L": 0.19, "IDTL.L": 0.095, "IGLN.L": 0.095, "ICOM.L": 0.095, "IWDP.L": 0.095, "VST": 0.0475, "VRT": 0.0475},
                              cash_weight=0.05, last_decision_data_asof="2026-12-18", pending_decision_data_asof=None, trades_count=8, cost_total_huf=4200.0, blocked=None),
        "LLM_GPTOSS_20B_v1": dict(label_hu="AI portfólió – GPT-OSS 20B (v1)", label_en="AI portfolio – GPT-OSS 20B (v1)", model="gpt-oss:20b", role="ai_challenger",
                                  benchmark="B_vwce", prompt_version="bia.ai.portfolio_prompt/1.0", registered_asof_bar="2026-12-16", last_bar=ASOF, days=3,
                                  nav=500150.0, capital=500000, ret_since_start=0.0003, maxdd=-0.0009,
                                  weights={"VWCE.DE": 0.5, "CSPX.L": 0.3, "EIMI.L": 0.2}, cash_weight=0.0,
                                  last_decision_data_asof="2026-12-18", pending_decision_data_asof=None, trades_count=3, cost_total_huf=1800.0, blocked=None),
        "LLM_COMMITTEE_v1": dict(label_hu="AI bizottság – 3 modell átlaga (v1)", label_en="AI committee – equal-weight average of 3 models (v1)",
                                 model="committee (equal-weight average of validated model decisions)", role="ai_challenger", benchmark="B_vwce",
                                 prompt_version="bia.ai.portfolio_prompt/1.0", registered_asof_bar="2026-12-16", last_bar=ASOF, days=3,
                                 nav=499960.0, capital=500000, ret_since_start=-0.00008, maxdd=-0.0005,
                                 weights={"VWCE.DE": 0.3617, "CSPX.L": 0.23, "EIMI.L": 0.0667, "IDTL.L": 0.065, "IGLN.L": 0.065, "ICOM.L": 0.065, "IWDP.L": 0.065, "VST": 0.0325, "VRT": 0.0325},
                                 cash_weight=0.0166, last_decision_data_asof="2026-12-18", pending_decision_data_asof=None, trades_count=15, cost_total_huf=7600.0, blocked=None),
    }
    for pid, p in ai_pf.items():
        mid = round(500000.0 + (p["nav"] - 500000.0) * 0.4 - 90.0, 2)
        p["nav_tail"] = [["2026-12-16", 500000.0], ["2026-12-17", mid], ["2026-12-18", p["nav"]]]
        p["days"] = len(p["nav_tail"])
        p["ret_since_start"] = round(p["nav"] / p["capital"] - 1.0, 6)
        p["maxdd"] = _maxdd_of([v for _, v in p["nav_tail"]])
        p["net_pnl_huf"] = round(p["nav"] - p["capital"], 2)
        p["cost_pct_of_capital"] = round(p["cost_total_huf"] / p["capital"], 6)
        p["last_execution"] = dict(execution_date="2026-12-18", decision_data_asof="2026-12-17", trades=p["trades_count"], cost_huf=p["cost_total_huf"])
        p["last_decision_data_asof"] = "2026-12-17"
        p["pending_decision_data_asof"] = "2026-12-18"
        p["last_decision"] = dict(data_asof="2026-12-17", targets=dict(p["weights"]), cash_weight=p["cash_weight"],
                                  rationale="Synthetic demo rationale: diversified allocation within the allowed universe and risk caps.",
                                  normalized=False, provenance=dict(attempts=1, repaired=False, raw_sha256="demo0000000000000000000000000000"))
        p["pending_decision"] = dict(data_asof="2026-12-18", targets=dict(p["weights"]), cash_weight=p["cash_weight"],
                                     rationale="Synthetic demo rationale: hold the current allocation; the next close will execute this decision.",
                                     normalized=False, provenance=dict(attempts=1, repaired=False, raw_sha256="demo1111111111111111111111111111"))
        (sdir / pid).mkdir(parents=True, exist_ok=True)
        with open(sdir / pid / "nav.csv", "w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(["date", "nav"])
            for d, v in p["nav_tail"]:
                wr.writerow([d, v])
    ai_pf["LLM_Q35_9B_v1"]["last_decision"]["normalized"] = True
    ai_pf["LLM_Q35_9B_v1"]["last_decision"]["provenance"] = dict(attempts=2, repaired=True, raw_sha256="demo2222222222222222222222222222")
    ai_pf["LLM_COMMITTEE_v1"]["last_decision"]["provenance"] = dict(attempts=0, repaired=False, normalized=False, model_source="deterministic_average", raw_sha256="demo3333333333333333333333333333")
    # Common-window comparison computed deterministically from the synthetic NAV histories.
    all_hist = {pid: nav for pid, nav in seeded_series.items()}
    for pid, p in ai_pf.items():
        all_hist[pid] = [(d, v) for d, v in p["nav_tail"]]
    common_start = max(min(d for d, _ in all_hist[pid]) for pid in ai_pf)
    comp_ports = {}
    for pid in list(ai_pf.keys()) + ["B_vwce", "B_60_40", "B_world_eq_proxy", "B_cash_HUF"]:
        hist = [(d, v) for d, v in all_hist.get(pid, []) if d >= common_start]
        kind = "ai" if pid in ai_pf else "benchmark"
        if hist:
            comp_ports[pid] = dict(kind=kind, ret=round(hist[-1][1] / hist[0][1] - 1.0, 6), days=len(hist), start=hist[0][0])
        else:
            comp_ports[pid] = dict(kind=kind, ret=None, days=0, start=None)
    comp = dict(common_start=common_start, note="Demo synthetic common window; every row is measured from the same close.",
                portfolios=comp_ports)
    _w(rdir / "ai_portfolios.json", dict(schema_version="bia.ai_portfolios/1", generated=GENERATED, data_asof=ASOF, portfolios=ai_pf,
                                          comparison=comp,
                                          reconciliation=dict(ok=True, errors=[], portfolios_checked=len(ai_pf)),
                                          policy="Demo synthetic data. Paper-only; LLM decisions are validated deterministically; execution at the first close strictly after the decision snapshot date and decision creation/acceptance timestamp; after-close decisions wait, never backdated."))

    # ---- ex-ante risk summary (synthetic demonstration inputs) ----
    asset_vol = {"SPY": 0.17, "IEF": 0.06, "GLD": 0.15, "DBC": 0.19, "VNQ": 0.19, "TLT": 0.15, "EFA": 0.17, "EEM": 0.22,
                 "VWCE.DE": 0.15, "CSPX.L": 0.17, "IDTL.L": 0.15, "IGLN.L": 0.15, "ICOM.L": 0.20, "IWDP.L": 0.19,
                 "VST": 0.42, "VRT": 0.52, "ETN": 0.28, "BTC-USD": 0.45, "ETH-USD": 0.55}
    def _synth_risk(weights, cash):
        w = {k: float(v) for k, v in (weights or {}).items() if float(v) > 1e-12}
        gross = sum(w.values())
        if gross <= 1e-12:
            return dict(status="all_cash", exposure=0.0, cash_weight=round(float(cash), 4), vol_ann=0.0, var95_1d=0.0, cvar95_1d=0.0,
                        risk_contrib={}, top_risk=None, hhi=0.0, diversification=None)
        vols = {k: asset_vol.get(k, 0.20) for k in w}
        contrib = {k: round(w[k] * vols[k] / sum(w[j] * vols[j] for j in w), 4) for k in w}
        top = max(contrib.items(), key=lambda kv: kv[1])
        vol = sum(w[k] * vols[k] for k in w) / 1.35
        var = 1.645 * vol / (252 ** 0.5) * 1.10
        hhi = sum((v / gross) ** 2 for v in w.values())
        return dict(status="ok", exposure=round(gross, 4), cash_weight=round(float(cash), 4), vol_ann=round(vol, 4),
                    var95_1d=round(var, 5), cvar95_1d=round(var * 1.25, 5), risk_contrib=contrib,
                    top_risk=dict(symbol=top[0], share=round(top[1], 4)), hhi=round(hhi, 4),
                    diversification=round(sum(w[k] * vols[k] for k in w) / vol, 3))
    risk_pf = {}
    for pid, p in portfolios.items():
        risk_pf[pid] = _synth_risk(p.get("current_targets"), p.get("cash_weight", 0.0))
    for pid, p in ai_pf.items():
        risk_pf[pid] = _synth_risk(p.get("weights"), p.get("cash_weight", 0.0))
    _w(rdir / "risk_summary.json", dict(schema_version="bia.risk_summary/1", generated_utc=GENERATED, data_asof=ASOF,
                                         lookback_days=252, min_obs=60,
                                         method="Demo synthetic ex-ante risk illustration (fixed synthetic asset volatilities; not real market estimates).",
                                         portfolios=risk_pf))

    # ---- status ----
    _w(rdir / "last_run.json", dict(finished="2026-12-19T07:05:00Z", ok=True, degraded=False, blocked_portfolios=[], failed_reports=[]))
    _w(rdir / "first_scheduled_run_evidence.json", dict(overall="ok", checked_at="2026-12-19T07:10:00Z"))
    _w(rdir / "ai_pc_status.json", dict(
        schema_version="bia.ai_pc_status/1", generated_utc="2026-12-19T07:10:00Z", started_utc="2026-12-19T07:08:00Z",
        started_local="2026-12-19T08:08:00+01:00", timezone="Europe/Budapest", outcome="ok", data_asof=ASOF,
        pull=dict(ok=True, attempts=1, error=None), snapshot=dict(ok=True, last_run_ok=True, data_asof=ASOF, last_run_finished="2026-12-19T07:05:00Z"),
        ollama=dict(needed=False, available=None, version="demo", started_by_pipeline=False, models_available=["demo-local-model"], models_missing=[], error=None),
        analyst=dict(ok=True, reused=True, pushed=True, model="demo-local-model", generated_utc="2026-12-19T07:09:00Z", errors=[]),
        decisions={pid: dict(ok=True, reused=True, attempts=0, errors=[]) for pid in ai_pf}, decisions_pushed=list(ai_pf),
        decisions_pushed_ok=True, status_push_ok=True, errors=[], policy="Synthetic demo status; not a live PC pipeline report."))
    _w(rdir / "macro_data_status.json", dict(generated=GENERATED, series={
        "DGS10": dict(source="treasury-live", cache_age_days=0, last_observation="2026-12-17"),
        "DGS3MO": dict(source="treasury-live", cache_age_days=0, last_observation="2026-12-17"),
        "IR3TIB01HUM156N": dict(source="cache-fresh", cache_age_days=0.4, last_observation="2026-11-01"),
    }))

    # ---- render the bilingual dashboard ----
    doc = D.render_bilingual(str(home), default_lang="en", demo=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(doc, encoding="utf-8")
    (out / "README.md").write_text(
        "# BIA interactive demonstration\n\n"
        "`index.html` is a self-contained, offline static dashboard (English default, EN/HU selector).\n"
        "Every number, portfolio, model output and research row in this demonstration is **synthetic demo data**\n"
        "generated by `scripts/build_demo.py`. It is not real market data, not real investment performance\n"
        "and not investment advice. The demo is shown to illustrate the interface, the bilingual layout and\n"
        "how deterministic validation and data-freshness labels are presented.\n",
        encoding="utf-8")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the deterministic synthetic BIA demo dashboard.")
    ap.add_argument("--out", default=str(ROOT / "demo"), help="output directory (default: ./demo)")
    a = ap.parse_args(argv)
    out = build(a.out)
    print(f"demo dashboard written: {out / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
