# AI papír-portfóliók és befektetési bizottság

[English](../AI_PORTFOLIOS.md) | [Magyar](AI_PORTFOLIOK.md)

A BIA Engine három helyi LLM-modellt futtat önálló papír-portfólió-kezelőként, valamint egy egyenlő súlyú bizottság-portfóliót, amely kizárólag a validált döntéseikből épül. A funkció kísérleti, csak papír-kereskedésre épül, és nem tartalmaz teljesítményállítást.

## Portfóliók

Minden portfólió 500 000 Ft virtuális tőkével indul, ugyanabból a fagyasztott definícióból (1. verzió):

| Portfólió-azonosító | Döntés forrása | Benchmark |
|---|---|---|
| `LLM_Q3_8B_v1` | qwen3:8b (helyi, strukturált angol prompt) | B_vwce |
| `LLM_Q35_9B_v1` | qwen3.5:9b (helyi, strukturált angol prompt) | B_vwce |
| `LLM_GPTOSS_20B_v1` | gpt-oss:20b (helyi, strukturált angol prompt) | B_vwce |
| `LLM_COMMITTEE_v1` | a három validált modell-döntés egyenlő súlyú átlaga, csak ha mindhárom érvényes | B_vwce |

A meglévő 7 stratégiai kihívóval, 5 benchmarkkal és a kísérleti ML időzítés portfólióval együtt a zárt telepítés 21 független papír-portfóliót követ: 13 determinisztikus és 8 AI-kezelt (három helyi modell és a bizottság v1 és v2 promptverzióban). A nyilvános demó rögzített, 16 portfóliós szintetikus pillanatkép marad. A v1.1 prompt explicit `action` konzisztenciaszabályokat ad; a hiányzó actiont determinisztikusan a jelenlegi pozíciókból és a javasolt súlyokból vezetjük le és a `normalization` mezőben naplózzuk, a kifejezetten ellentmondásos actiont viszont elutasítjuk. Bármely jövőbeli modell-, prompt-, univerzum- vagy korlátváltozás új verziózott portfólió-azonosítót igényel; a meglévő állapot sosem íródik felül.

Engedélyezett univerzum (13 eszköz): VWCE.DE, CSPX.L, EIMI.L, IDTL.L, CBU7.L, IGLN.L, ICOM.L, IWDP.L, BTC-USD, ETH-USD, VRT, ETN, VST.

## Determinisztikus kapu

A modell kimenete nem megbízható. Minden döntésnek érvényes JSON-nak kell lennie a `bia.ai_portfolio_decision/1` séma szerint, és teljesítenie kell a determinisztikus szabályokat:

- csak hosszú pozíció, rövidítés és tőkeáttétel nélkül: bruttó kockázati súly legfeljebb 1,0;
- a célok és a készpénz összege 0,002 tűréssel 1,0;
- egyedi részvény legfeljebb 20%, összes részvény legfeljebb 30%;
- egyedi kripto legfeljebb 15%, összes kripto legfeljebb 20%;
- csak az engedélyezett univerzumból származó szimbólumok;
- nem üres indoklás (legfeljebb 1200 karakter);
- kifejezett visszaigazolás: csak papír, valódi megbízás nincs, determinisztikus ellenőrzések érvényesek.

Ha csak a költségvetési aritmetika vagy a korlátok sérülnek, determinisztikus vetítés lefelé skálázhatja a kockázati súlyokat (felfelé sosem, a korlátok csak szűkülhetnek), és a vetítés naplózódik. Ismeretlen szimbólum, negatív vagy nem numerikus érték és séma-hiba sosem javul automatikusan. Legfeljebb két modell-javítási kísérlet engedélyezett hiba előtt. Csak a validált döntések archiválódnak és kerülnek feltöltésre; a Pi minden döntést újra validál végrehajtás előtt.

## Determinisztikus végrehajtás és könyvelés

- A `t` pillanatkép-napú döntés a `t` utáni első olyan napi záróáron hajtódik végre, amelynek zárása (16:00 America/New_York, nyári időszámítással) szigorúan a döntés létrehozása és elfogadása után van. Nincs aznapi jövőbe-látás és nincs visszamenőleges végrehajtás: a zárás után készült vagy elfogadott döntés a következő valóban jövőbeli jogosult záróárra vár. Ha nem érkezik érvényes döntés, a portfólió tart.
- A 2% súlyváltozás alatti kötések kimaradnak. A súlyok a döntések között sodródnak.
- A költségek az alacsony költségszcenárió feltételezéseit használják a jelenlegi NAV-ra (díj, bps és deviza). Ha a készpénz nem fedezi a költséget, a kockázati pozíciók arányosan csökkennek. A bruttó kitettség sosem haladja meg a 100%-ot.
- Ha nincs új érvényes döntés (például a PC offline), a portfólió tart, és csak piaci értékelést kap. A Pi sosem vár a PC-re.
- A portfóliónkénti állapot append-only: specifikáció, NAV-történet, pozíciók, alkalmazott/elutasított döntések és kötések. A döntések külön append-only könyvtárban vannak.

## Automatizálás

- A Pi napi feladata felépíti a piaci jellemzőket, a rendes riportok után futtatja a determinisztikus végrehajtót, és megírja a `reports/ai_portfolios.json` és `reports/ai_market.json` fájlokat.
- Egy PC-s feladat a három helyi modellt Ollama-n keresztül futtathatja csak olvasható pillanatképen, validálhatja a döntéseket, kiszámíthatja a bizottsági átlagot, ha mindhárom érvényes, és csak validált döntésfájlokat tölthet fel. A napi determinisztikus ciklus nem hív LLM-et.
- A csak olvasható pillanatkép és a döntésfeltöltés validált azonosítókat, allowlistelt útvonalakat és atomikus cserét használ. Ugyanahhoz a pillanatképhez tartozó ismételt futások az archivált validált döntéseket használják újra. A folyamat állapota (sikeres futás, offline PC, hiányzó modell, elavult pillanatkép, elutasított döntés) az irányítópulton és a jelentésekben látható.

## Mérés és értékelés

- Az "AI portfóliók" irányítópult-szakasz mutatja az adatnapot, az AI-portfóliók számát, az összes papír-portfóliót, a módot, az értékelhetőséget, a könyvelés-egyeztetést, portfóliónként a modellt, napokat, NAV-ot, nettó P&L-t, hozamot, maximális visszaesést, készpénzarányt, összes költséget és a költség tőkehozadékát, kötésszámot, jelenlegi allokációt, várakozó döntés állapotát és blokkolt állapotot, valamint négy benchmarkot.
- Minden döntési sor mutatja az utolsó végrehajtást, az utolsó végrehajtott döntést és a várakozó döntést, célsúlyokkal, készpénzzel, indoklással és provenanciával (próbák, javított, normalizált, nyers kimenet hash-e). A modell nyers kimenete a PC-n külön archívumban marad; a Pi csak a determinisztikus kapun átment kimenetet hajtja végre.
- A fair összehasonlítás közös ablakkal a közös záróártól számolja újra az AI-portfóliókat és a benchmarkokat, így a rövidebb történeteket nem hasonlítja hosszabb benchmark-történethez. A könyvelés-egyeztetés chipként látszik (RENDBEN vagy explicit hiba).
- A rövid történeteket bemelegítésként jelöljük: 30 nap előtt a hozam nem számít értékelhetőnek.
- Értékelési ellenőrzési pontok: 30, 90, 180 és 365 élő nap. Összehasonlítás nettó hozam, kockázattal korrigált hozam, maximális visszaesés, forgalom és költségek alapján a benchmarkokkal szemben. Bármely nyerő állításhoz rövid időablakon túli statisztikai bizonyíték kell.
- Az első validált döntések a 2026-12-18-i pillanatképre készültek. Az audit időpontjában a négy AI-portfólió az 500 000 Ft induló tőkén állt, az első végrehajtásra várva. Nincs teljesítményállítás.

## Mi nyilvános és mi nem

A nyilvános repó tartalmazza a kétnyelvű irányítópult-szakaszt, egy 16 szintetikus portfóliós demót és ezt a módszertant. A végrehajtó, a közös szabályok, a prompt-kód, a döntésarchívum és a zárt papír-állapot zárt marad. A szintetikus demó nem értelmezhető előretekintő teljesítményként.
