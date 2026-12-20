# Kutatási módszertan

[English](../RESEARCH_METHODOLOGY.md) | [Magyar](KUTATASI_MODSZERTAN.md)

A BIA Engine azért létezik, hogy befektetési ötleteket őszintén teszteljen egy kis HUF-alapú lakossági számlán. A módszertan célja, hogy a hibák láthatók legyenek, és az utólagos válogatás ne tűnjön szakértelemnek.

## Értékelési protokoll

| Szakasz | Időszak | Használat |
|---|---|---|
| Felfedezés | 2004-12 és 2018-12 között | Feltárás, jelölttervezés |
| Validáció | 2019-01 és 2022-12 között | Jelölttesztek nyílt adaton |
| Holdout | 2023-01-től | Zárolt, egyszeri futás SHA-256-tal fagyasztott jelölteken |

A felfedező motor 2022-12-31-ig terjedő adattal épül, így a holdout feltárás közben nem töltődik be. A jelöltlista és a paraméterek a holdout futtatása előtt fagyasztva és hash-elve lettek. A holdout szkript második futtatását a rendszer megtagadja.

Fagyasztott jelölt-hash: `99cc586d9745523ca4a8131efc8b6c728b88e9d6aa2da61af7d6d96e96927b24`.

Fontos korlát: a modell-asszisztált kutatásnak lehet általános tudása a múltbeli piacokról. A holdout adatértelemben zárolt, előzetes tudás értelemben nem. Csak az előretekintő papír-kereskedés teljesen tiszta bizonyíték.

## Végrehajtás és költségfeltételezések

- Jel a `t` záráskor, végrehajtás a `t+lag` záráson, hozam a `t+lag+1` naptól.
- Csak hosszú pozíció, tőkeáttétel és rövidítés nélkül, bruttó kitettség legfeljebb 100%, 8%-os no-trade sáv.
- HUF alapdeviza devizakonverzióval; a jelek HUF-ban mért sorozatokon készülnek.
- A költségszcenáriók explicit feltételezések (alacsony, közepes, magas), nem bróker árlisták. Az egyirányú költség `max(minimális díj, bps x névérték)` plusz devizafelár nem HUF eszközöknél.
- 500 000 Ft-nál a fix díjak uralják a nagy forgalmú terveket. A 2 és 5 millió Ft-os érzékenység a naplóban van.

## Őszinteség és többszörös tesztelés

- Minden kísérlet bekerül az append-only kutatási naplóba, a hibásak is.
- Két korai rács (`grid1`, `grid2`) érvénytelenítve lett, miután rejtett tőkeáttételi hiba került elő a no-trade sáv logikájában. Az érvénytelenítési esemény a naplóban marad; azok az eredmények nem használhatók.
- A vizsgált rácsban a konfigurációk csak 7,9%-a verte a passzív 60/40 portfóliót mindkét nyílt ablakban. A medián stratégia nem verte a passzív benchmarkot.
- A kiválasztás platókra és kanonikus paraméterekre irányul, nem egyetlen legjobb backtestre.

## Jelenlegi bizonyítékok (a nyilvános kiadási audit állapotában)

- 21 484 rögzített kísérlet, 15 912 érvényes az érvénytelenített rácsok kizárása után.
- **Holdout eredmény (alacsony költség, 500 000 Ft induló tőke):**
  - A HUF-készpénz évi 8,7%-ot hozott a holdout ablakban, ez a mérce.
  - Egyik jelölt sem mutatott statisztikailag szignifikáns alfát a passzív globális részvény ellen. A validációs időszak konfidenciaintervallumai tartalmazták a nullát.
  - C1 kripto trend: 17,7% CAGR, Sharpe 0,61, maximális visszaesés -16% (a BTC vétel-és-tartás visszaesése körülbelül -64% volt). Papír-tesztre érdemes, nem bizonyított. A kriptotörténet rövid és egy bikaciklus uralja.
  - C3 dual momentum: 13,7% CAGR, Sharpe 0,43, maximális visszaesés -14,6%, közel a passzív globális részvényhozamhoz, kisebb visszaeséssel.
  - C4 és C5: szerény eredmények, továbbra is kísérleti.
  - C2, C6, C7: elbuktak a holdouton, felfüggesztve.
  - E1, E2 és AI1 a holdout megismerése után definiált, csak előretekintő kísérletek, zárolt tesztjük nincs.
- **Kutatólabor (2026-12-19):** 15 új determinisztikus konfiguráció három családban (százados trend, trendszűrős permanent portfólió, variancia-kockázati prémium szabály). Egyik sem felelt meg az előre rögzített promóciós szabálynak; három gyenge (L12, L14, L15), tizenkettő elvetve. 72 futás rögzítve, benchmarkokkal és egy korábbi hibás diagnosztikai körrel együtt.
- **Kutatólabor (2026-12-20):** 12 további konfiguráció négy családban: volatilitás-kezelt SPY/60-40, ERC és HRP kockázati súlyok Ledoit-Wolf zsugorítással, eszközönkénti trendfedvények és walk-forward ridge SPY-időzítés. A labor most PBO-t (CSCV, 27 konfiguráció felett 0,058), próbálkozásokkal korrigált deflált Sharpe-t és 60/40 elleni blokk-bootstrap konfidencia-intervallumot is jelent. Az ERC/HRP, a volatilitás-kezelt és a fedvény-változatok nem feleltek meg a szabálynak. A ridge időzítés L25 átment az előre rögzített szabályon (aktív felfedezés 0,59, validáció 1,06 Sharpe / 24,4% CAGR, 2023+ diagnosztika 0,25, közepes költségen is robusztus), de a validációs többlethozam konfidencia-intervalluma tartalmazza a nullát, és a 2019–2022-es időszakon kívül CAGR-ben elmarad az SPY-tól; ezért csak kísérleti forward papír-portfólióként (E3) van regisztrálva (SPY proxy → CSPX.L, havi megerősített hó végi döntések, készpénzből indulva).
- **Előretekintő papír-portfóliók** 2026 december közepén indultak. A zárt telepítés 21 független papír-portfóliót követ: 13 determinisztikus stratégia/benchmark (a kísérleti E3-mal együtt) és 8 AI-kezelt portfólió (három helyi modell és egyenlő súlyú bizottság v1 és v2 promptverzióban). Első validált döntéseik a 2026-12-18-i pillanatképre készültek. A történet napokban mérhető, nem bizonyíték.
- **Előretekintő kockázati analitika (2026-12-20):** a jelenlegi cél-súlyokra a mögöttes 252 napos HUF-összhozamokat vetítjük: becsült éves volatilitás, történeti szimulációs 1 napos 95% VaR és CVaR, Euler kockázati hozzájárulás, HHI-koncentráció és diverzifikációs arány. A csak készpénzes és elégtelen történetű esetek explicit módon jelölve maradnak. Ezek becslések, nem előrejelzések, és nem validálnak egy stratégiát.

## Adóhurdle

Egy magyar lakossági befektetőnél az adómentes lakossági állampapír komoly mércét jelent. Egy egyszerűsített modell 15%-os szja-val a teljes nominális nyereségre kilépéskor azt mutatja, hogy adóköteles számlán körülbelül 6,25% bruttó CAGR kell 10 éven át, hogy utolérje az adómentes 5,5%-os állampapírt, még a kockázat és volatilitás figyelembevétele előtt. Az 5 év utáni TBSZ adómentessége változtat az összehasonlításon. A szocho, forrásadó, infláció és devizahatás nincs benne. Ez nem adótanács.

## Ismert korlátok

- Az amerikai bejegyzésű ETF-ek hosszú történetű kutatási proxyk. Az EU lakossági befektető jellemzően UCITS megfelelőt használ; a közelítőként jelölt leképezések kitettsége eltér.
- A Yahoo korrigált záróára a teljes hozamot közelíti. Az osztalék-forrásadó és a magyar adók nincsenek a hozamsorokban.
- A BTC vétel-és-tartás számai utólagos és túlélési torzítást hordoznak.
- Egyedi részvényes stratégiákat nem értékeltünk, mert nem volt törlésmentes történet; minden eredmény túlélési torzított lenne.
- A költségek feltételezések; a brókerdíjak és árrések változnak.
- 2022 után nem maradt tiszta mintán kívüli időszak. A labor 2023+ diagnosztikája már ismert adat.
- Az előretekintő papír-bizonyíték az egyetlen tiszta megerősítés, és hónapokat igényel, nem napokat.
- Az AI papír-portfóliókat ugyanazzal a fegyelemmel értékeljük: 30, 90, 180 és 365 élő napos ellenőrzési pontok, nettó hozam, visszaesés, forgalom és költségek a benchmarkok ellen, és 30 nap előtt nincs következtetés. Lásd [AI_PORTFOLIOK.md](AI_PORTFOLIOK.md).

## Reprodukálhatóság

A zárt repó rögzíti a kísérletsorokat, fagyasztott hash-eket, benchmark JSON-bizonyítékokat, valamint a jövőbe-látásra, tőkeáttételre, költségmonotonitásra és papírállapot-integritásra vonatkozó teszteket. A nyilvános repó a szintetikus demót tartalmazza, mert a valós kutatási adat és a stratégiai implementációk nem nyilvánosak.
