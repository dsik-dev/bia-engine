"""Public tests for the BIA presentation layer and synthetic demonstration.

They run with standard library + pytest and do not need private data.
"""
import json
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from v9 import dashboard as D  # noqa: E402
from v9 import i18n  # noqa: E402


def _build(out):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_demo.py"), "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return out


def test_catalog_complete_and_placeholders_match():
    assert set(i18n.LANGS) == {"en", "hu"}
    assert len(i18n.STRINGS) >= 300
    ph = re.compile(r"\{[a-z_]*\}")
    for key, vals in i18n.STRINGS.items():
        assert set(vals) == {"en", "hu"}, key
        assert vals["en"].strip() and vals["hu"].strip(), key
        assert sorted(ph.findall(vals["en"])) == sorted(ph.findall(vals["hu"])), key


def test_formatters():
    assert D.fmt_num(1234567.89, 2, lang="en") == "1,234,567.89"
    assert D.fmt_num(1234567.89, 2, lang="hu") == "1 234 567,89"
    assert D.fmt_pct(0.1771, 1, lang="en") == "17.7%"
    assert D.fmt_pct(0.1771, 1, lang="hu") == "17,7%"
    assert D.fmt_huf(976237.45, lang="en") == "HUF 976,237"
    assert D.fmt_huf(976237.45, lang="hu") == "976 237 Ft"
    assert D.fmt_num(None, lang="en") == "no data"
    assert D.fmt_num(None, lang="hu") == "nincs adat"
    assert D.fmt_date("2026-12-18", "en") == "Dec 18, 2026"
    assert D.fmt_date("2026-12-18", "hu") == "2026. 12. 18."
    assert "+10.0%" in D._signed_pct(0.10, 1, lang="en")
    assert "−10,0%" in D._signed_pct(-0.10, 1, lang="hu")


def test_demo_bilingual_structure_and_safety(tmp_path):
    out = _build(tmp_path / "demo")
    html = (out / "index.html").read_text(encoding="utf-8")
    assert "DEMONSTRATION DATA" in html and "DEMONSTRÁCIÓS ADATOK" in html
    assert "http://" not in html and "https://" not in html
    assert 'data-set-lang="en"' in html and 'data-set-lang="hu"' in html
    assert '<link rel="icon" href="data:image/svg+xml,' in html
    assert 'id="pane-en"' in html and 'id="pane-hu"' in html
    assert not re.search(r'<div id="pane-en"[^>]*hidden', html)
    assert re.search(r'<div id="pane-hu"[^>]*hidden', html)
    en_pane = html.split('id="pane-en"', 1)[1].split('id="pane-hu"', 1)[0]
    hu_pane = html.split('id="pane-hu"', 1)[1]
    assert "nincs adat" not in en_pane
    for pref in ("en-", "hu-"):
        hrefs = re.findall(r'href="#(' + pref + r'[a-z-]+)"', html)
        ids = set(re.findall(r'<h2 id="(' + pref + r'[a-z-]+)"', html))
        assert hrefs and set(hrefs).issubset(ids)
        assert len(ids) == 18
    for heading in ("Investment overview", "Market regime", "Research lab", "Local AI analysis", "AI paper portfolios", "System status", "Methodology"):
        assert heading in en_pane, heading
    for heading in ("Befektetési áttekintés", "Piaci rezsim", "Kutatólabor", "Helyi AI-elemzés", "AI papír-portfóliók", "Módszertan"):
        assert heading in hu_pane, heading
    assert "nincs adat" not in en_pane and "no data" not in hu_pane


def test_demo_deterministic(tmp_path):
    a = _build(tmp_path / "a")
    b = _build(tmp_path / "b")
    assert (a / "index.html").read_bytes() == (b / "index.html").read_bytes()
    for p in sorted(a.rglob("*.json")):
        assert (b / p.relative_to(a)).read_bytes() == p.read_bytes()


def test_demo_has_no_private_markers(tmp_path):
    out = _build(tmp_path / "demo")
    blob = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in out.rglob("*") if p.is_file())
    markers = ("192." + "168.", "ds" + "ik", "tele" + "kom" + ".hu", "@gma" + "il", "127.0.0." + "1", "zee_" + "ariadne",
               "C:\\AI\\" + "BIA", "C:/AI/" + "BIA", "api_" + "key", "pass" + "word=")
    for bad in markers:
        assert bad.lower() not in blob.lower(), bad


def test_tags_balanced_in_bilingual_demo(tmp_path):
    out = _build(tmp_path / "demo")
    html = (out / "index.html").read_text(encoding="utf-8")

    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.st = []
            self.bad = []

        def handle_starttag(self, tag, attrs):
            if tag in ("b", "strong", "em", "p", "div", "table", "span", "ul", "li", "nav", "header", "footer", "main", "button", "h1", "h2", "h3"):
                self.st.append(tag)

        def handle_endtag(self, tag):
            if tag in ("b", "strong", "em", "p", "div", "table", "span", "ul", "li", "nav", "header", "footer", "main", "button", "h1", "h2", "h3"):
                if self.st and self.st[-1] == tag:
                    self.st.pop()
                else:
                    self.bad.append(tag)

    p = P()
    p.feed(html)
    assert not p.bad and not p.st, (p.bad[:3], p.st[:3])


def test_untrusted_text_is_escaped(tmp_path):
    r = tmp_path / "reports"
    r.mkdir()
    payload = '<script>alert(1)</script><img src=x onerror=alert(2)>'
    pf = {"X_payload": {"label": payload, "role": "challenger", "hypothesis": payload, "nav": 1, "ret_since_start": 0, "maxdd": 0,
                        "cost_drag_pa": 0, "turnover_pa": 0, "days": 1, "current_targets": {"SPY": 1}, "last_decision": payload,
                        "cash_weight": 0, "exec_map": {"SPY": ["CSPX.L", "exact"]}}}
    (r / "paper_summary.json").write_text(json.dumps({"data_asof": "2026-12-18", "portfolios": pf}))
    for lang in ("en", "hu"):
        doc = D.render(str(tmp_path), lang=lang)
        assert payload not in doc
        assert "&lt;script&gt;" in doc


def test_ai_section_language_choice(tmp_path):
    r = tmp_path / "reports"
    r.mkdir()
    (r / "paper_summary.json").write_text(json.dumps({"data_asof": "2026-12-18", "portfolios": {}}))
    report = {
        "schema_version": "bia.ai_analyst_report/1", "generated_utc": "2026-12-19T10:00:00Z", "ok": True, "model": "demo:1b",
        "language": "en", "snapshot": {"data_asof": "2026-12-18"}, "validation": {"ok": True, "attempts": 1},
        "calls": [{"latency_s": 1.5, "eval_count": 100}],
        "decision": {"schema_version": "bia.decision/1", "snapshot_ref": {"data_asof": "2026-12-18"},
                     "summary_en": "English canonical summary.", "summary_hu": "English canonical summary.",
                     "market_assessment": {"view": "Mixed", "confidence": 0.4, "key_risks": ["risk EN"]},
                     "strategy_comparison": [{"portfolio_id": "C1_x", "assessment": "Warm-up EN", "evidence_strength": "none_warmup"}],
                     "research_opportunities": [], "limitations": ["limit EN"], "proposed_virtual_allocation": None},
        "localization": {"ok": True, "translation": {"summary_hu": "Magyar összefoglaló.", "market_view_hu": "Vegyes piac.",
                                                      "key_risks_hu": ["kockázat HU"], "strategy_assessments_hu": {"C1_x": "Bemelegítés HU."},
                                                      "limitations_hu": ["korlát HU"]}},
    }
    (r / "ai_analyst.json").write_text(json.dumps(report))
    en = D.render(str(tmp_path), lang="en")
    hu = D.render(str(tmp_path), lang="hu")
    assert "English canonical summary." in en and "Magyar összefoglaló." not in en
    assert "Magyar összefoglaló." in hu and "English canonical summary." not in hu


def test_demo_has_sixteen_independent_portfolios(tmp_path):
    out = _build(tmp_path / "demo")
    html = (out / "index.html").read_text(encoding="utf-8")
    ids = ("C1_crypto_trend_vt10", "C3_core6_dual_mom", "C4_gtaa5_sma200", "C5_riskparity_aw_vt10", "E1_spy_sma200", "E2_blend_C1_C3",
           "AI1_infra_eqw", "B_vwce", "B_world_eq_proxy", "B_60_40", "B_btc", "B_cash_HUF",
           "LLM_Q3_8B_v1", "LLM_Q35_9B_v1", "LLM_GPTOSS_20B_v1", "LLM_COMMITTEE_v1")
    en_pane = html.split('id="pane-en"', 1)[1].split('id="pane-hu"', 1)[0]
    for pid in ids:
        assert pid in en_pane, pid
    assert "AI committee – equal-weight average of 3 models (v1)" in en_pane
    for marker in ("Performance and costs (net, after fees)", "Decisions and provenance", "Fair comparison",
                   "accounting reconciliation", "Rationale (English, AI)", "Anthropic PBC", "Private company"):
        assert marker in en_pane, marker
    hu_pane = html.split('id="pane-hu"', 1)[1]
    for marker in ("Teljesítmény és költségek (nettó, díjak után)", "Döntések és provenancia", "Fair összehasonlítás",
                   "könyvelés-egyeztetés", "Indoklás (angol, AI)", "Privát cég"):
        assert marker in hu_pane, marker


def test_public_landing_page_is_bilingual_and_points_to_demo():
    root = Path(__file__).resolve().parents[1]
    html = (root / "site" / "index.html").read_text(encoding="utf-8")
    assert "BIA Engine" in html and "Research. Execute. Evolve." in html
    assert '<span class="line">Run your own</span><span class="line grad">AI investment lab.</span>' in html
    assert '<span class="line">Futtassa saját</span><span class="line grad">AI-befektetési laborját.</span>' in html
    assert 'data-set-lang="en"' in html and 'data-set-lang="hu"' in html
    assert "demo/index.html" in html and "demo/index.html#en-ai-portfolio" in html
    assert "synthetic" in html.lower() and "szintetikus" in html.lower()
    assert "Five focused views" not in html
    assert "Eight focused views, one consistent financial model." in html
    assert "Nyolc fókuszált nézet, egy egységes pénzügyi modell." in html
    assert "\u00c9l\u0151 dem\u00f3" not in html
    assert '<a class="btn ghost" href="#how-en">How it works</a>' not in html
    assert '<a class="btn ghost" href="#how-hu">Hogyan m\u0171k\u00f6dik</a>' not in html
    assert "What is public. What stays private." in html and "Mi nyilvános, és mi marad privát." in html
    assert "flow-step" in html and html.count('class="flow-step') >= 12  # 6 steps in both languages
    assert "assets/screenshots/dashboard-en-overview.png" in html
    assert "assets/screenshots/dashboard-en-ai-portfolios.png" in html
    assert "assets/screenshots/dashboard-en-performance.png" in html
    assert "assets/screenshots/dashboard-hu-overview.png" in html
    assert "https://github.com/dsik-dev/bia-engine" in html
    # every referenced local asset exists in the public package
    for rel in re.findall(r'(?:src|href)="(assets/[^"#]+)"', html):
        assert (root / rel).is_file(), rel
    # no external scripts, styles or images; links are user-initiated
    assert not re.search(r'<(script|img|link)[^>]+(src|href)="https?://', html)
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), [x for x in set(ids) if ids.count(x) > 1]


def test_public_demo_history_is_consistent_and_complete(tmp_path):
    """Regression: the chart must use the full synthetic history, not only the latest tail."""
    out = _build(tmp_path / "demo")
    html = (out / "index.html").read_text(encoding="utf-8")
    payload = json.loads(re.search(r'<script type="application/json" id="en-chart-data">(.*?)</script>', html, re.S).group(1))
    assert len(payload["series"]) == 16
    assert max(len(s["dates"]) for s in payload["series"]) == 60
    assert "60 dates \u00b7 5 series" in html and "300 observations" not in html
    assert "60 nap \u00b7 5 sorozat" in html and "300 megfigyel\u00e9s" not in html
    assert "Kript\u00f3 trend (SMA200, 10% c\u00e9lvol)" in html
    assert "Am I making or losing virtual money?" in html and "How much money have I deposited?" not in html
    assert "committee \u00b7 3-model average" in html
    assert "Last execution: 2026-12-18 close (decision 2026-12-17)" in html
    assert "-0.03%" in html
    assert not (out / "data" / "state" / "contributions.json").exists()
    ai = json.loads((out / "data" / "reports" / "ai_portfolios.json").read_text(encoding="utf-8"))
    assert ai["comparison"]["common_start"] == "2026-12-16"
    assert ai["comparison"]["portfolios"]["B_60_40"]["ret"] is not None
    paper = json.loads((out / "data" / "reports" / "paper_summary.json").read_text(encoding="utf-8"))
    rets = [p["ret_since_start"] for p in list(paper["portfolios"].values()) + list(ai["portfolios"].values())]
    assert any(r > 0 for r in rets) and any(r < 0 for r in rets)
