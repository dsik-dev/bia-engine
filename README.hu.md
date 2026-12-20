![BIA Engine | Futtassa saját AI-befektetési laborját](assets/brand/banners/github-hero.png)

# BIA Engine

**Futtassa saját AI-befektetési laborját.**

Hasonlítsa össze a helyi AI-portfólió-kezelőket, a kvantitatív stratégiákat és a passzív benchmarkokat egy autonóm, saját szerveren futó kutatási platformon. Ollama, Python és Raspberry Pi 5 alapokon.

[English](README.md) | **Magyar**

[Weboldal](https://dsik-dev.github.io/bia-engine/) · [Interaktív demó](https://dsik-dev.github.io/bia-engine/demo/index.html) · [Architektúra](docs/hu/ARCHITEKTURA.md) · [AI-portfóliók](docs/hu/AI_PORTFOLIOK.md) · [Kutatási módszertan](docs/hu/KUTATASI_MODSZERTAN.md) · [Licenc](LICENSE)

A BIA Engine helyben futó kvantitatív kutatási és virtuális kereskedési platform azoknak, akik látni akarják, hogyan teljesítenek egymással szemben az AI-portfólió-kezelők és a rendszeres stratégiák, valós könyveléssel és felhős inferenciaköltség nélkül. Kutatási és oktatási projekt: csak virtuális kereskedés, long-only, tőkeáttétel nélkül, brókerintegráció és valódi megbízás nélkül. Az itt leírtak nem befektetési tanácsok.

## A felület megtekintése

Az [interaktív demó](https://dsik-dev.github.io/bia-engine/demo/index.html) önálló statikus oldal angol és magyar nyelven. Offline is működik, fiók nélkül, és 16 független szintetikus portfóliót mutat nyolc nézetben.

![Áttekintés: virtuális portfólióérték, P&L, költségek, AI-döntések és teljesítmény-összehasonlítás (szintetikus demóadat)](assets/screenshots/dashboard-hu-overview.png)

| Teljesítmény-összehasonlítás (demóadat) | AI-aréna (demóadat) |
|---|---|
| ![Teljesítmény-összehasonlítás](assets/screenshots/dashboard-hu-performance.png) | ![AI-aréna](assets/screenshots/dashboard-hu-ai-portfolios.png) |

| Portfólió-aréna (demóadat) | Angol áttekintés (demóadat) |
|---|---|
| ![Portfólió-aréna](assets/screenshots/dashboard-hu-ranking.png) | ![Angol áttekintés](assets/screenshots/dashboard-en-overview.png) |

Mobil: [magyar](assets/screenshots/dashboard-hu-mobile.png) · [angol](assets/screenshots/dashboard-en-mobile.png) · Tablet: [angol](assets/screenshots/dashboard-en-tablet.png)

A nyilvános demó minden száma, portfóliója, modellkimenete és kutatási sora **szintetikus demonstrációs adat**, amelyet a [`scripts/build_demo.py`](scripts/build_demo.py) állít elő. A build determinisztikus: rögzített véletlenszám-generátorok és dátumok mellett azonos eredményt ad.

### Nyilvános demó és zárt üzemeltetés

A nyilvános repó a megjelenítési réteget, a dokumentációt és a szintetikus demót tartalmazza. A teljes zárt pénzügyi motor nem nyilvános, és ebből a repóból nem telepíthető.

| Szempont | Nyilvános repó | Zárt üzemeltetés (nem közzétett) |
|---|---|---|
| Cél | Termékfelület, dokumentáció, szintetikus demó | Napi determinisztikus kutatás és virtuális végrehajtás |
| Adatok | Rögzített magból generált szintetikus értékek, látható DEMÓ sáv | Piaci, makró és hivatalos SEC-adatok frissességi és tartalékjelzőkkel |
| Portfóliók | 16 szintetikus portfólió a megjelenítéshez és interakcióhoz | 21 független virtuális portfólió: 13 determinisztikus stratégia/benchmark, 8 AI-kezelt (4 v1 + 4 v2) |
| Teljesítmény | Csak szemléltetés, teljesítményre vonatkozó állítás nélkül | Az indulás óta mért virtuális előzmény 2026 decemberében indult, napokban mérhető, nem bizonyíték |
| Kód | MIT licencű megjelenítési réteg, demógenerátor, tesztek | Motor, stratégiák, promptok, döntési archívum, termelési állapot és telepítés |

## Fő képességek

- **AI-aréna.** Három helyi modell (qwen3:8b, qwen3.5:9b, gpt-oss:20b) és egy egyenlő súlyú befektetési bizottság külön 500 000 Ft virtuális portfóliót kezel. Minden döntés determinisztikus ellenőrzésen megy át végrehajtás előtt; az irányítópult mutatja az allokációt, a pozíciókat, a várakozó döntéseket, az indoklást, a validációt, a provenanciát, a költségeket és az egyeztetést.
- **Portfólió-aréna és teljesítmény.** Rendezhető táblázatban hasonlíthatók össze az AI-kezelt, kvantitatív és benchmark portfóliók, majd normált hozam, abszolút NAV és visszaesés vizsgálható benchmark-átfedésekkel, időtávválasztóval és azonos időszakra vetített összehasonlítással.
- **Kutatólabor.** A hipotéziseket felfedezési és validációs ablakokon teszteljük, és csak bővülő naplóban rögzítjük, a sikertelen és elutasított futásokkal együtt. A zárolt holdout jelöltlistáját SHA-256 hash rögzíti. A jelentések a backtest-túlilleszkedés valószínűségét (CSCV), a próbálkozások számával korrigált deflált Sharpe-t és blokk-bootstrap konfidenciaintervallumot is mutatnak.
- **Kockázat és költség.** Explicit alacsony, közepes és magas költségszcenáriók, visszaesés, készpénzarány, pozíciókoncentráció, turnover és könyvelés-egyeztetés az eredmények mellett, valamint előretekintő kockázati táblázat a jelenlegi pozíciókról: becsült éves volatilitás, 1 napos 95% VaR/CVaR, kockázati hozzájárulás, koncentráció és diverzifikáció.
- **Helyben futó működés.** A Raspberry Pi 5 végzi a napi determinisztikus ciklust, a könyvelést és a statikus irányítópult kiszolgálását. Az opcionális Windows PC helyi Ollama-modelleket futtat, és csak validált döntéseket küld át. Ha a PC offline, a Pi tovább működik, a virtuális portfóliók tartanak.
- **Kétnyelvű felépítés.** Az angol az alapértelmezett; a magyar ugyanabból a generátorból készül, helyi szám-, dátum-, deviza- és determinisztikus címkeformázással. A nyilvános demó nem igényel külső eszközt, követőt vagy hálózati kérést.

## Architektúra

![BIA Engine architektúra](assets/brand/diagram/architecture.svg)

A determinisztikus motor piaci és makróadatokat olvas, explicit költség- és devizafeltevéseket alkalmaz, továbbviszi a csak bővülő virtuális portfóliókat, majd JSON-jelentéseket ír. Az irányítópult ezeket statikus HTML-ként jeleníti meg. Az opcionális AI-ág írásvédett pillanatképet olvas, helyi Ollama-modellt hív JSON-sémával, és a kimenet csak determinisztikus ellenőrzés után kerülhet tárolásra, végrehajtásra vagy megjelenítésre.

Részletek: [Architektúra](docs/hu/ARCHITEKTURA.md) · [Helyi AI és mért korlátok](docs/hu/HELYI_AI.md) · [AI-portfóliók](docs/hu/AI_PORTFOLIOK.md) · [Kutatási módszertan](docs/hu/KUTATASI_MODSZERTAN.md) · [GYIK](docs/hu/GYIK.md).

## Kutatási állapot

- A kutatási napló 21 484 kísérletet rögzít, köztük érvénytelenített rácsokat és hibás futásokat; 15 912 érvényes.
- 27 labor-konfigurációt teszteltünk hét családban; 2026-12-20-án 12 új konfiguráció került be (volatilitás-kezelt, ERC/HRP kockázati súlyok, trendfedvények, walk-forward ridge időzítés). Egy ML ridge SPY-időzítés konfiguráció átment az előre rögzített labor-szabályon, és kizárólag kísérleti forward papír-portfólióként (E3) követjük; a validációs többlethozam konfidenciaintervalluma tartalmazza a nullát, a többi gyenge vagy elvetett.
- A zárt telepítés 21 virtuális portfóliót követ (13 determinisztikus és 8 AI-kezelt: négy prompt-v1 és négy prompt-v2 portfólió), mind forward bemelegítésben. A nyilvános demó rögzített, 16 portfóliós szintetikus pillanatkép marad a megjelenítéshez és interakcióhoz. A rövid ablakok bemelegítésként vannak jelölve, nem bizonyítékként.
- Egyetlen aktív stratégia sem rendelkezik bizonyított alfával. A nyilvános demó szintetikus adatokat használ; a zárt előretekintő eredmények nem nyilvánosak.

## A demó futtatása helyben

Követelmény: Python 3.9 vagy újabb (a demó buildhez csak a standard könyvtár kell) és egy böngésző.

```bash
python scripts/build_demo.py --out demo
```

Nyissa meg a `demo/index.html` fájlt a böngészőben. A nyelvek a felső sáv EN / HU kapcsolójával válthatók. A tesztek futtatása:

```bash
python -m pytest tests -q
```

A nyilvános tesztek a lokalizált szövegkatalógust, a szám- és dátumformázást, a nem megbízható jelentésmezők HTML-escape-elését, a nyolc nézet szerkezetét, a szintetikus adatok konzisztenciáját, a determinisztikus demó-újraépítést és a zárt útvonalak vagy hitelesítő adatok hiányát ellenőrzik.

## Hozzájárulás

Szívesen fogadunk hozzájárulásokat dokumentációhoz, magyar és angol szöveghez, akadálymentesítéshez, tesztekhez és a kutatási módszertan áttekintéséhez. Lásd: [`CONTRIBUTING.md`](CONTRIBUTING.md), [`ROADMAP.md`](ROADMAP.md), [`SECURITY.md`](SECURITY.md). Kérjük, ne tegyen közzé személyes pénzügyi adatokat, hitelesítő adatokat vagy zárt infrastruktúra-részleteket hibajegyekben és pull requestekben.

## Licenc

A repó nyilvános bemutató rétege az **MIT Licenc** alatt áll; lásd: [`LICENSE`](LICENSE) és [`LICENSING.md`](LICENSING.md). Copyright (c) 2026 BIA Maintainer. A zárt mag (motor, stratégiák, kutatási napló, termelési papír-állapot, AI-végrehajtási implementáció és zárt promptok) nem része ennek a repónak, és zárt marad.

## Hivatkozások és jogi nyilatkozat

A BIA Engine nem tartalmaz másolt harmadik féltől származó forráskódot. Két MIT licencű repót csak olvasható referenciaként vizsgáltunk kutatási ötletekhez; a hivatkozások és a kapcsolódó kutatási cikkek listája a [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md) fájlban található. A zárt motor által hivatkozott adatforrások: Yahoo Finance, FRED, az Egyesült Államok Kincstára és SEC EDGAR. A helyi inferencia Ollama futtatókörnyezetet használ Qwen és gpt-oss modellcsaládokkal; semmilyen kapcsolat vagy támogatás nem áll fenn.

A BIA Engine független kutatási és oktatási projekt, nem szabályozott befektetési szolgáltatás és nem bróker. A virtuális eredmények és a historikus szimulációk nem jelzik előre a jövőbeli hozamokat. A nyilvános demó minden száma szintetikus. A repó tartalma nem befektetési, adózási vagy jogi tanács.
