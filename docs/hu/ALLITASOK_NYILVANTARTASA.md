# Nyilvános állítások nyilvántartása

[English](../CLAIMS_REGISTER.md) | [Magyar](ALLITASOK_NYILVANTARTASA.md)

Ez a repó minden nyilvános technikai, pénzügyi vagy teljesítményállítása bizonyítékkal, ellenőrzési státusszal és korláttal együtt szerepel. A tulajdonos 2026-12-19-én jóváhagyta közzétételre a pontos nyilvános csomagot.

| # | Nyilvános állítás | Bizonyíték | Forrás | Státusz | Korlát |
|---|---|---|---|---|---|
| 1 | A BIA Engine-nak nincs brókerintegrációja és megbízás-útvonala | Zárt motor kódellenőrzése; irányítópult szöveg; átvételi jegyzőkönyv | Zárt `docs/BIA_V9_FINAL_ACCEPTANCE.md`, rendszerunitok | Zárt repóban ellenőrizve | Zárt kód nem nyilvános |
| 2 | Csak papír-kereskedés; a portfóliók virtuálisak | Papírállapot és UI szalagcím | Zárt `v9/paper.py`, tesztek | Ellenőrizve | Az előretekintő történet napokban mérhető |
| 3 | Jel a `t` záráskor, végrehajtás `t+lag`-on, hozam `t+lag+1`-től; csak hosszú, bruttó <= 1; 8% sáv | Motortesztek: jövőbe-látás, rejtett tőkeáttétel, költségmonotonitás | Zárt tesztek; `docs/DECISIONS.md` | Zárt repóban ellenőrizve | Tesztek nem nyilvánosak |
| 4 | 21 484 rögzített kísérlet, 15 912 érvényes; a rács 7,9%-a veri a 60/40-et mindkét ablakban | Összesítő statisztika a kutatási naplóból | Zárt `reports/research_summary.json` | Ellenőrizve az a22a22a pillanatképben | Stratégiai definíciók zártak |
| 5 | Fagyasztott jelölt-hash `99cc586d...`, egyszeri zárolt holdout | Beágyazott hash egyezik a kanonikus JSON hash-sel; második futás megtagadva | Zárt `reports/frozen_candidates.json`, `scripts/confirm_holdout.py` | Ellenőrizve | Modell előzetes tudás korlátja |
| 6 | Holdout: C1 17,7% CAGR, Sharpe 0,61, maxDD -16%; C3 13,7%, Sharpe 0,43, maxDD -14,6%; készpénz 8,7%/év; C2/C6/C7 felfüggesztve | Holdout összesítő és döntési napló | Zárt `docs/DECISIONS.md`, `reports/holdout_results.json` | Ellenőrizve | Nincs szignifikáns alfa; rövid kriptotörténet; nem előrejelzés |
| 7 | Kutatólabor: 15 konfiguráció, 0 promotált, 3 gyenge, 12 elvetve, 72 futás | Laborösszesítő és napló | Zárt `docs/RESEARCH_LAB_2026-12-19.md`, `reports/lab_summary.json` | Ellenőrizve | A 2023+ diagnosztika ismert adat |
| 8 | Helyi AI benchmark számok (kapu, token, késés, tények, lokalizáció) | JSON benchmark bizonyíték és riport | Zárt `docs/LOCAL_AI_LANGUAGE_BENCHMARK.md`, `STATE/ai/bench_*.json` | Ellenőrizve | Egy alappillanatkép, 7 szcenárió, kis minta; heurisztikák |
| 9 | A prompt-injekció nem változtatott allokációt; a kapu kikényszeríti a szabályokat | Benchmark szcenárióriport; validátor tesztek | Zárt `ai/validate.py`, tesztek | Ellenőrizve | Csak tesztelt szcenáriók |
| 10 | A magyar lokalizáció elutasítja a kitalált számokat és a séma-hiányokat | Lokalizációs tesztek és benchmark | Zárt `ai/localize.py`, `tests/test_ai.py` | Ellenőrizve | Nem bizonyít szemantikai egyenértékűséget |
| 11 | FRED-kiesésnél US Treasury tartalék, a FRED-történet felülírása nélkül | Red-green regressziós tesztek és átnézési jegyzőkönyv | Zárt `v9/data.py`, `tests/test_fred_failure.py` | Ellenőrizve | A Treasury forrás elérhetőségétől függ |
| 12 | Kétnyelvű statikus irányítópult; angol alapértelmezés; teljes magyar; külső eszköz nélkül | Nyilvános generátor, szövegkatalógus, tesztek, böngészős audit 5 viewporton | Ez a repó: `v9/dashboard.py`, `v9/i18n.py`, `tests/` | Ellenőrizve | Valós riportadat tartalmazhat forrásnyelvű szabad szöveget |
| 13 | A demóadat szintetikus | Determinisztikus generátor rögzített seedekkel és látható szalagcímmel | `scripts/build_demo.py`, tesztek | Ellenőrizve | Nem valós piaci adat |
| 14 | Az irányítópult escape-eli a nem megbízható szöveget | Escape-tesztek script és kép payloadokkal; tagegyensúly tesztek | Ez a repó: `tests/` | Ellenőrizve | A katalógus statikus HTML megbízható |
| 15 | 127 zárt teszt átmegy (WSL és Raspberry Pi ARM), és 9 nyilvános teszt átmegy | Kiadási bizonyítékokban rögzített tesztkimenet | Kiadási csomag tesztnapló | Workspace-ben ellenőrizve | Windows részhalmaz kihagyja az fcntl mail teszteket; teljes futás WSL-ben |
| 16 | Raspberry Pi napi működés systemd időzítőkkel és loopback statikus szerverrel | Unit fájlok és átvételi jegyzőkönyv | Zárt `deploy/`, átvételi dokumentum | Zárt repóban ellenőrizve | Nyilvánosan nem érhető el; nincs nyilvános URL |
| 17 | Nincs másolt harmadik féltől származó forráskód | Külső repó értékelés és közlemények | `docs/THIRD_PARTY_NOTICES.md` | Átnézve | Az MIT feltételek jogi átnézése a tulajdonos feladata |
| 18 | Három helyi modell és egyenlő súlyú bizottság 4 AI papír-portfóliót futtat; összesen 16 független papír-portfólió | AI portfólió összesítő, végrehajtó és kapu tesztek; első validált döntések a 2026-12-18-i pillanatképre | Zárt `docs/AI_PORTFOLIOS.md`, `v9/ai_paper.py`, `v9/ai_rules.py`, `tests/test_ai_paper.py`, `tests/test_portfolio_ai.py` | Zárt repóban ellenőrizve | Az előretekintő történet napokban mérhető; nincs teljesítményállítás |
| 19 | Az AI portfólió-döntések determinisztikus kapun mennek át végrehajtás előtt; a végrehajtás a pillanatkép és a döntés létrehozásának/elfogadásának időpontja utáni első záróáron történik; zárás utáni döntés a következő záróárra vár, nincs visszamenőleges végrehajtás | Kapu- és végrehajtótesztek | Zárt `v9/ai_rules.py`, `v9/ai_paper.py`, tesztek | Zárt repóban ellenőrizve | Zárt kód nem nyilvános |
| 20 | A bizottsági portfólió a három validált modell-döntés egyenlő súlyú átlaga, és csak akkor kereskedik, ha mindhárom érvényes | Portfóliókezelő kód és tesztek | Zárt `ai/portfolio_manager.py`, `tests/test_portfolio_ai.py` | Zárt repóban ellenőrizve | Az első döntés egy pillanatkép |
| 21 | A kétnyelvű irányítópult 18 szakaszt tartalmaz, köztük az AI papír-portfóliókat, EN és HU nyelven ellenőrizve | Nyilvános tesztek; böngészős audit 5 viewport × 2 nyelv; axe-core 0 szabálysértés; 0 kontraszt-hiba | `tests/`, kiadási a11y bizonyíték | Helyben ellenőrizve | A képernyőképek szintetikus demóadatot mutatnak |
| 22 | A nyilvános demó 16 szintetikus portfóliót tartalmaz, köztük 4 AI-kezelt portfóliót, és egyértelműen szintetikusként jelölt | Építőszkript, tesztek, látható demó szalagcím | `scripts/build_demo.py`, `tests/test_public_demo.py` | Ellenőrizve | Szintetikus értékek, nem előretekintő eredmények |

| 23 | A nyilvános showcase réteg MIT licencű; a zárt mag zárt marad | Tulajdonosi megerősítés 2026-12-19; `LICENSE`, `LICENSING.md` | Ez a repó | Ellenőrizve | Nem jogi tanács; védjegy-tisztázás nem történt |
| 24 | Nincs rendszeres fizetős AI-következtetési díj: helyi Ollama-modellek a tulajdonos PC-jén | A zárt folyamat csak helyi Ollamát használ | Zárt repó | Zárt repóban ellenőrizve | A meglévő PC hardver- és áramköltsége marad |

| 25 | BIA Engine brand identitás, sötét-első terminál-irányítópult, nyilvános termék-landoló oldal és kétnyelvű demó | Design tokenek/eszközök, böngészős és akadálymentességi auditok: landoló 6 ellenőrzés 0 jelölt, axe-core 0, kontraszt 0; demó 10 ellenőrzés 0 jelölt, axe-core 0, kontraszt 0 | `site/index.html`, `v9/dashboard.py`, `v9/i18n.py`, `assets/brand/` | Helyben és az élő GitHub Pages-en Edge/Playwrighttal ellenőrizve | A képernyőképek szintetikus demóadatot használnak; harmadik fél identitása vagy eszköze nem lett másolva |

## Státuszszótár

- **Implementált:** a kód létezik és fut.
- **Tesztelt:** automatizált tesztek vagy dokumentált ellenőrzés fedi a viselkedést.
- **Kísérleti:** korlátozott bizonyítékkal működik; nem bizonyított napi támaszkodásra.
- **Tervezett:** az ütemtervben leírt, nem implementált.

## Jóváhagyás

Jóváhagyási státusz: a tulajdonos 2026-12-19-én megerősítette a publikálási jogokat és a nyilvános showcase réteg MIT licencét.
