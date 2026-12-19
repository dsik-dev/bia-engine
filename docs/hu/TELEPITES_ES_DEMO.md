# Telepítés és demó

[English](../INSTALLATION_AND_DEMO.md) | [Magyar](TELEPITES_ES_DEMO.md)

A nyilvános repó sötét-első termék-landoló oldalt (`site/index.html`) és determinisztikus szintetikus irányítópult-demót tartalmaz. Nem igényel hálózatot, API-kulcsot és külső Python-csomagot. A GitHub Pages workflow a `site/index.html`-t teszi gyökéroldallá, a `demo/` a `/demo/` alá, az `assets/` pedig a képernyőképekhez, logókhoz, diagramhoz és brand eszközökhöz kerül.

## Követelmények

- Python 3.9 vagy újabb (a demó építéséhez csak a standard könyvtár kell).
- pytest a tesztkészlethez.
- Modern böngésző az irányítópult megtekintéséhez.

## A demó felépítése és megnyitása

```bash
python scripts/build_demo.py --out demo
```

Nyisd meg a `demo/index.html` fájlt közvetlenül böngészőben. A fájl önálló: a CSS, a JavaScript, az SVG-ábrák és minden adat inline. Nincs külső betűtípus, kép vagy kérés.

A felső sáv nyelvválasztója angol (alapértelmezett) és magyar között vált. A választás `?lang=hu` paraméterrel is elérhető.

A felépítés determinisztikus. Ugyanazokkal a bemenetekkel kétszer futtatva bájtra azonos fájlokat ad.

## Mi szintetikus a demóban

Minden. A tizenhat független papír-portfólió (12 stratégiai és benchmark portfólió, valamint 4 AI-kezelt portfólió), a NAV-sorozatok és hozamok, rezsimértékek, holdout számok, figyelőlista árak és fundamentumok, laboreredmények, vagyonszámítások és a minta AI-riport a `scripts/build_demo.py` által, rögzített seedekkel generált adatok. A lap mindkét nyelven látható demóadat-szalagcímet visel. A demó az interfész, a kétnyelvű elrendezés és a frissességi, validálási állapotok bemutatására szolgál.

## Tesztek

```bash
python -m pytest tests -q
```

A nyilvános tesztek lefedik:

- a szövegkatalógus teljességét és a helyőrzők egyezését angol és magyar között;
- a helyi szám-, pénznem-, százalék- és dátumformázást;
- az egynyelvű és kétnyelvű renderelést, a horgonyok egyezését, a panelek láthatóságát és a választó jeleit;
- a nem megbízható riportszöveg escape-elését mindkét nyelven;
- azt, hogy az AI szakasz angolul a kanonikus angolt, magyarul a validált magyar fordítást mutatja;
- a determinisztikus demóépítést és a zárt útvonalak, hosztnevek és hitelesítő adatok hiányát;
- a kétnyelvű nyilvános landoló oldalt, demólinkjét, szintetikus adat jelölését és külső szkriptek, stílusok vagy képek hiányát.

A zárt repó nagyobb készlete fedi a determinisztikus motort, a holdout-protokollt, az adattartalékot, a költségfeltételezéseket, a levelezőt és az AI-kaput.

## Az irányítópult-generátor API-ja

```python
from v9 import dashboard

html_hu = dashboard.render("/path/to/data-root", lang="hu")
html_en = dashboard.render("/path/to/data-root", lang="en")
html_bi = dashboard.render_bilingual("/path/to/data-root", default_lang="en", demo=True)
```

Parancssor:

```bash
python -m v9.dashboard --home /path/to/data-root --out site/index.html --lang bilingual --demo
```

A `--lang` értéke `hu`, `en` vagy `bilingual`.

## Zárt telepítési koncepció

A teljes termelési rendszer ettől a repótól külön fut. Felépítése:

1. Raspberry Pi futtat egy systemd időzítőt az amerikai piaczárás után. A napi feladat frissíti az adatokat, továbbviszi a papír-portfóliókat, újraépíti a riportokat és rendereli a statikus irányítópultot.
2. Statikus webszerver a generált oldalt a loopback interfészre köti. A LAN fordított proxy TLS-t és hitelesítést ad.
3. Az append-only papír-állapot és a riportok napi rotációs mentést kapnak.
4. Egy PC opcionálisan csak olvasható pillanatképet húz le, helyi Ollama-elemzőt futtat, és csak validált riportot tölt fel. A Pi nem függ ettől a lépéstől.
5. Bróker-hitelesítő adat, megbízás-funkció és nyilvános bejárat nem része a tervnek.

Ne publikálj személyes telepítési szkriptet, zárt címet, hitelesítő adatot vagy valós számlaállapotot. A nyilvános demóhoz ezekre nincs szükség.

## Adatfrissesség a gyakorlatban

A riport-artefaktumok rögzítik az adatforrás állapotát. Az irányítópult mutatja:

- élő letöltés, friss gyorsítótár, elavult gyorsítótár vagy blokkolt állapot makró-sorozatokra;
- US Treasury tartalék használat, ha a FRED nem elérhető;
- az utolsó megfigyelés dátumát és a gyorsítótár korát;
- felfüggesztett portfóliókat, ha egy készpénzfüggő sorozat blokkolt.

Amikor egy termelési incidensben a FRED elérhetetlen volt, a tartalék külön tárolta a Treasury adatot, és csak a legutóbbi FRED dátum utáni megfigyeléseket fűzte hozzá. Az eredeti FRED-történet érintetlen és bájtra azonos maradt.
