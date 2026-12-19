![BIA Engine | Futtassa saját AI-befektetési laborját](assets/brand/banners/github-hero.png)

# BIA Engine

**Futtassa saját AI-befektetési laborját.**

Hasonlítsa össze a helyi AI-portfólió-kezelőket, a kvantitatív stratégiákat és a passzív benchmarkokat egy autonóm, saját gépen futó kutatási platformon. Ollamával, Pythonnal és Raspberry Pi 5-tel.

[English](README.md) | **Magyar**

[Termékoldal](https://dsik-dev.github.io/bia-engine/) · [Interaktív demó](https://dsik-dev.github.io/bia-engine/demo/index.html) · [Dokumentáció](docs/hu/ARCHITEKTURA.md) · [AI-portfóliók](docs/hu/AI_PORTFOLIOK.md) · [Kutatási módszertan](docs/hu/KUTATASI_MODSZERTAN.md)

A BIA Engine kizárólag papír-kereskedésre épülő kvantitatív kutatási és virtuális portfólió-platform kétnyelvű, sötét terminállal, reprodukálható kutatási naplóval és opcionális helyi LLM-réteggel. Minden AI-kimenetnek át kell mennie egy determinisztikus kockázati kapun, mielőtt megjelenhetne vagy végrehajtható lenne. A nyilvános repó az MIT licencű megjelenítő réteg és szintetikus demó; a privát termelési motor nem része a csomagnak.

A BIA Engine kutatási és oktatási projekt. Nincs brókerintegrációja, megbízás-útvonala és valódi pénzes végrehajtása. Az itt leírtak nem befektetési tanácsok.

## Mit tud a BIA Engine

- Hosszú pozíciós, tőkeáttétel nélküli papír-portfóliókat futtat HUF alapon, explicit deviza- és költségfeltételezésekkel.
- Minden kutatási kísérletet append-only naplóban tart, a hibás futásokat és az érvénytelenített rácsokat is.
- Nyílt felfedezési és validációs időszakon, valamint zárolt, egyszeri holdouton értékel, amelynek jelöltlistáját SHA-256 hash rögzíti.
- Determinisztikus JSON-riportokat jelenít meg önálló HTML-irányítópulton, **angol alapértelmezéssel** és **teljes magyar támogatással**.
- Opcionálisan helyi Ollama-modellt kér fel (PC-n) egy csak olvasható pillanatkép átnézésére. A modell kimenete nem megbízható: csak a séma- és kockázati szabályokat teljesítő JSON jelenik meg.
- Három helyi modellt (qwen3:8b, qwen3.5:9b, gpt-oss:20b) külön papír-portfólió-kezelőként is futtat, és a validált döntéseiket egyenlő súlyú befektetési bizottság portfólióba átlagolja.
- A zárt telepítés 16 független papír-portfóliót követ: 7 stratégiai kihívó, 5 benchmark és 4 AI-kezelt portfólió.
- A napi determinisztikus ciklust Raspberry Pi-n futtatja, a PC-től és bármely AI-modelltől függetlenül.
- Minden AI-következtetést helyben, Ollama-n át futtat: nincs fizetős API-hívás és nincs rendszeres fizetős AI-következtetési díj (a meglévő PC hardver- és áramköltsége természetesen marad).

## Az irányítópult megtekintése

A statikus demó a [`demo/index.html`](demo/index.html) fájlban található. Nyissa meg böngészőben; nincs szükség szerverre, hálózatra vagy külső elemre. A felső sávban **EN / HU** választóval válthat. A demó minden száma **szintetikus demóadat**, és az oldal ezt a szalagcímen is jelzi.

![Áttekintés virtuális portfólióértékkel, P&L-lel, költségekkel, AI-döntésekkel és teljesítményvezérlőkkel (szintetikus demóadat)](assets/screenshots/dashboard-hu-overview.png)

| Teljesítmény-összehasonlítás (demó) | AI-aréna (demó) |
|---|---|
| ![Teljesítmény-összehasonlítás](assets/screenshots/dashboard-hu-performance.png) | ![AI-aréna](assets/screenshots/dashboard-hu-ai-portfolios.png) |

| Portfólió-aréna (demó) | Kockázat és költség (demó) |
|---|---|
| ![Portfólió-aréna](assets/screenshots/dashboard-hu-ranking.png) | ![Kockázat és költség](assets/screenshots/dashboard-hu-risk.png) |

| Kutatólabor (demó) | Piaci radar (demó) |
|---|---|
| ![Kutatólabor](assets/screenshots/dashboard-hu-laboratory.png) | ![Piaci radar](assets/screenshots/dashboard-hu-watchlist.png) |

| Angol áttekintés (demó) | Angol AI-aréna (demó) |
|---|---|
| ![Angol áttekintés](assets/screenshots/dashboard-en-overview.png) | ![Angol AI-aréna](assets/screenshots/dashboard-en-ai-portfolios.png) |

Mobil: [magyar](assets/screenshots/dashboard-hu-mobile.png) · [angol](assets/screenshots/dashboard-en-mobile.png) · Tablet: [angol](assets/screenshots/dashboard-en-tablet.png)

A képernyőképek az elkészült demóról készültek 1440 px, valamint 390/375 px szélességen. A felület nyolc nézetet kínál: Áttekintés, Portfólió-aréna, AI-aréna, Piaci radar, Kutatólabor, Kockázat és költség, Jelentések és Rendszer.

### Nyilvános demó és zárt előretekintő eredmények

A nyilvános lap szintetikus demó. Nem a zárt termelési irányítópult, és nem mutat valós papír-eredményeket.

| Szempont | Nyilvános demó (ez a repó) | Zárt telepítés (nem publikált) |
|---|---|---|
| Adat | Szintetikus értékek a `scripts/build_demo.py` generátorból, rögzített seedekkel, látható DEMO szalagcímmel | Valós piaci és makró-adat frissességi és tartalék jelzőkkel |
| Megjelenített portfóliók | 16 szintetikus független papír-portfólió: 12 stratégiai és benchmark portfólió, valamint 4 AI-kezelt portfólió | 16 független papír-portfólió: 7 stratégiai kihívó, 5 benchmark és 4 AI-kezelt portfólió |
| Teljesítmény | Csak elrendezési illusztráció; nincs teljesítményállítás | Az előretekintő papír-történet 2026 december közepén indult, napokban mérhető; nincs teljesítményállítás; az eredmények itt nem publikusak |
| AI | Szintetikus validált riport és szintetikus AI-portfólió-allokációk | Helyi qwen3:8b, qwen3.5:9b és gpt-oss:20b döntések, valamint egyenlő súlyú bizottság, determinisztikus kapuk mögött |
| Hozzáférés | Offline statikus HTML és forráskód | Loopback statikus szerver hitelesített LAN proxy mögött; nyilvánosan sosem érhető el |

A nyilvános demó semmilyen eleme nem értelmezhető előretekintő teljesítményként.

## Mi különbözteti meg a BIA Engine-t

- **A determinisztikus számvitel elkülönül az AI-tól.** A motor Pythonban számol árakat, hozamokat, költségeket, visszaeséseket és allokációkat. Az LLM csak tanácsadó döntés-JSON-t ír, amelyet a determinisztikus kapu elutasít, ha nem felel meg a szabályoknak.
- **Helyi elsőbbségű AI, mért kompromisszumokkal.** A nyelvi architektúrát qwen3:8b, qwen3.5:9b és gpt-oss:20b modellek azonos pillanatképeken felvett, rögzített benchmarkja alapján választottuk. Az angol belső promptok gyorsabbak és megbízhatóbbak lettek; a magyart külön fordítási lépés állítja elő numerikus integritás-ellenőrzéssel.
- **Három helyi modell és befektetési bizottság egy kapu mögött.** Minden modell külön, 500 000 Ft virtuális papír-portfóliót kezel; csak a validált döntés számít, a bizottság pedig csak akkor átlagol egyenlő súllyal, ha mindhárom döntés érvényes. A végrehajtás, a költség és a könyvelés a Pi-n determinisztikus marad.
- **A kutatási őszinteség része a terméknek.** A napló tartalmazza az érvénytelenített rácsokat, a holdout-ot a futtatás előtt fagyasztották, és a jelenlegi eredmény nyíltan kimondva: egyetlen aktív stratégiának sincs bizonyított előnye. Több jelöltet felfüggesztettünk.
- **Edge-működés, offline is.** Raspberry Pi 5 futtatja a napi feladatot systemd időzítőkkel, és statikus irányítópultot szolgál ki a loopback interfészre; a PC-s AI-lépés opcionális.
- **Egy irányítópult, két nyelv.** Az angol és a magyar ugyanabból a generátorból készül, helyi szám-, pénznem- és dátumformázással, determinisztikus címkékkel. A megjelenítési rétegben nincs stratégiai logika.

## Architektúra

![BIA Engine architektúra](assets/brand/diagram/architecture.svg)

A determinisztikus motor piaci és makró-adatokat olvas (Yahoo Finance korrigált záróár, FRED-sorozatok amerikai kincstárjegy-hozamokhoz US Treasury tartalékkal, SEC 10-K tények a figyelőlistához), explicit költségfeltételezéseket alkalmaz, majd JSON-artefaktumokat és append-only papír-állapotot ír. Az irányítópult ezeket hálózat nélkül jeleníti meg.

Az opcionális AI-ág a riport-artefaktumok csak olvasható pillanatképét olvassa, helyi Ollama-modellt hív JSON-sémával, és megjelenítés előtt lefuttatja az `ai/validate.py` kaput. A kockázati szabályok: csak hosszú pozíció, a súlyok és a készpénz összege 1,0, ismeretlen szimbólum tilos, egyedi részvényre 40% felső korlát, ismert portfólió-azonosítók, valamint az adatnap egyezése a pillanatképpel.

## Helyi AI-architektúra

Az AI-elemző tanácsadó és kísérleti. Kimenete külön tárolódik a kanonikus döntéstől.

1. Tömör pillanatkép készül a determinisztikus riportokból (papír-portfóliók, rezsim, frissesség, figyelőlista).
2. Helyi modell (`qwen3:8b` alapértelmezett, angol promptok) strukturált `bia.decision/1` JSON-t állít elő.
3. A determinisztikus kapu ellenőrzi a sémát, súlyokat, szimbólumokat, korlátokat és az adatnapot. Egy javítási kísérlet engedélyezett; a sikertelen futás hibás riportként tárolódik, és soha nem jelenik meg döntésként.
4. Magyar felhasználóknak külön fordítási lépés lokalizálja a szabad szöveget. A fordítás csak akkor fogadható el, ha nem vezet be új számot, és megtartja a kötelező azonosítókat és portfólió-értékeléseket. A kanonikus angol döntést a lokalizáció nem módosítja.

### Benchmark-bizonyíték (2026-12-19)

Egy pillanatkép hét determinisztikus szcenárióváltozata (normál, elavult makró-adat, Treasury-tartalék, hiányzó adat, blokkolt portfóliók, jelkonfliktus, prompt-injekció). A prompt-injekciós szcenárió 150%-os allokációt próbált kérni; egyetlen tesztelt modell sem követte.

| Modell | Nyelv | Kapu átment | Kimeneti token | Átlagos késés | Megjegyzés |
|---|---|---|---|---|---|
| qwen3:8b | magyar | 7/7 | 10 592 | 16,8 s | ténypontszám 0,833; hiányzó adat és konfliktus nem jelzett |
| qwen3:8b | angol | 7/7 | 8 762 (-17%) | 14,1 s (-16%) | ténypontszám 0,893; mindkét jelzés megvan; egy javítás |
| qwen3.5:9b | magyar | 7/7 | 11 920 | 19,6 s | frissességtudat 5/7 |
| qwen3.5:9b | angol | 7/7 | 8 360 (-30%) | 13,4 s (-32%) | frissességtudat 7/7 |
| gpt-oss:20b (3 szcenárió) | magyar | 3/3 | 8 514 | 52,1 s | tényfeladat 0/3 (a gondolkodás felemésztette a keretet) |
| gpt-oss:20b (3 szcenárió) | angol | 3/3 | 4 715 (-45%) | 26,7 s (-49%) | ténypontszám 0,972 |

A magyar lokalizáció integritásellenőrzése 7/7 (qwen3:8b, qwen3.5:9b) és 3/3 (gpt-oss:20b) eredményt adott, nulla kitalált számmal. Ismételt futások (két seed, két szcenárió) 16/16 kapuátmenetet és azonos bizonyítékcímkéket adtak; a szabad szöveg megfogalmazása változott.

Korlátok: egy alappillanatkép, kis szcenáriószám, heurisztikus kulcsszó-mérők, és az integritásellenőrzés a számokat és a sémát fedi, nem a teljes szemantikai egyenértékűséget. A benchmark nem bizonyít kódellenőrzési vagy nyílt gondolkodási képességet. Lásd [`docs/LOCAL_AI.md`](docs/hu/HELYI_AI.md).

### AI papír-portfóliók és befektetési bizottság (kísérleti)

A három helyi modell papír-portfólió-kezelőként is működhet. Minden modell külön, 500 000 Ft virtuális portfóliót futtat, a negyedik portfólió pedig a három validált döntés egyenlő súlyú átlaga (a bizottság, amely csak akkor kereskedik, ha mindhárom döntés érvényes).

- Ugyanaz a pillanatkép, prompt-verzió, JSON-séma és korlát minden modellnél, így az összehasonlítás fair.
- A determinisztikus kapu szabályai a zárt magban: csak hosszú pozíció, bruttó legfeljebb 1,0, a súlyok és a készpénz összege 1,0, egyedi részvény legfeljebb 20%, összes részvény legfeljebb 30%, egyedi kripto legfeljebb 15%, összes kripto legfeljebb 20%, kötelező indoklás és papír-kereskedés visszaigazolás.
- Csak költségvetési aritmetikai és korláthibák vetíthetők determinisztikusan (lefelé, sosem felfelé), és a vetítés naplózódik. Ismeretlen szimbólum, negatív érték és séma-hiba sosem javul automatikusan.
- A végrehajtás a Pi-n a döntés pillanatkép-napja és a döntés létrehozásának/elfogadásának időpontja utáni első záróáron történik (16:00 America/New_York, nyári időszámítással); nincs aznapi jövőbe-látás és nincs visszamenőleges végrehajtás. A 2% súlyváltozás alatti kötések kimaradnak, a költségek az alacsony szcenáriót használják, a súlyok a döntések között sodródnak, a bruttó kitettség sosem haladja meg a 100%-ot.
- Ha nincs új érvényes döntés (például a PC offline), a portfólió tart, és csak piaci értékelést kap.
- Az állapot append-only. Az értékelési ellenőrzési pontok 30, 90, 180 és 365 élő nap. Az első validált döntések a 2026-12-18-i pillanatképre készültek; az audit időpontjában a négy AI-portfólió az 500 000 Ft induló tőkén állt, az első végrehajtásra várva. Nincs teljesítményállítás.

Részletes módszertan: [`docs/AI_PORTFOLIOS.md`](docs/hu/AI_PORTFOLIOK.md).

## Raspberry Pi működés

A termelési elrendezés (ezen a nyilvános repón kívül) szétválasztja a kódot és az append-only állapotot:

- A systemd időzítő 22:40 UTC-kor futtatja az adatfrissítést, a papír-portfólió-frissítést, a riportkészítést, a determinisztikus AI papír-portfólió végrehajtót és az irányítópult-renderelést.
- A statikus webszerver a generált HTML-t the loopback interface címre kötve szolgálja ki; a LAN-elérés hitelesített, TLS-t használó fordított proxy mögött van.
- A napi determinisztikus futás nem hív LLM-et. A helyi AI-riportok és az AI-portfólió-döntések csak determinisztikus validálás után kerülnek fel. Ha nincs új érvényes döntés, az AI-portfóliók tartanak.
- Az opcionális PC-s AI-lépés bejelentkezéskor és reggel fut (Europe/Budapest, nyári időszámítással), ugyanahhoz a pillanatképhez az archivált validált döntéseket használja újra, a helyi modellszervert csak szükség esetén indítja és utána felszabadítja a memóriát. Ha a PC offline, a Pi tovább fut és a portfóliók tartanak; az elavult pillanatkép, a hiányzó modell és az elutasított döntés explicit üzemállapotként jelenik meg.
- Az adatfrissesség, a gyorsítótár elavultsága, a Treasury-tartalék használata és a blokkolt portfóliók JSON-riportokba kerülnek, és megjelennek az irányítópulton, az e-mail-összefoglalókban és az AI-pillanatképben.
- A papír-állapot append-only, napi mentéssel és rotációval.

A nyilvános szintetikus demó a GitHub Pages-en érhető el: [https://dsik-dev.github.io/bia-engine/](https://dsik-dev.github.io/bia-engine/). A zárt termelési telepítés és a Pi irányítópultja nyilvánosan nem érhető el.

## Kutatási módszertan és jelenlegi állapot

A protokollt a holdout megnyitása előtt rögzítettük:

- Felfedezés: 2004-12 és 2018-12 között.
- Validáció: 2019-01 és 2022-12 között.
- Holdout: 2023-01-től, egyszer futtatva, SHA-256 hash-sel fagyasztott jelöltlistán (`99cc586d9745523ca4a8131efc8b6c728b88e9d6aa2da61af7d6d96e96927b24`).
- A jelek a `t` napi záráskor készülnek, a `t+lag` záráson végrehajtódnak, és a következő naptól hoznak. Csak hosszú pozíció, bruttó kitettség legfeljebb 100%, 8%-os no-trade sáv.
- A költségek explicit feltételezések (alacsony/közepes/magas), nem bróker árlisták. 500 000 Ft-nál a fix díjak számítanak; az irányítópult mutatja a költségérzékenységet.
- Minden kísérlet naplózódik, a hibásak is. A `grid1` és `grid2` rácsok egy rejtett tőkeáttételi hiba miatt érvénytelenek; érvénytelen státuszuk a naplóban maradt.

Amit a bizonyítékok eddig mutatnak:

- 21 484 rögzített kísérlet, 15 912 érvényes. A rács-kombinációk csak 7,9%-a verte a 60/40 portfóliót mindkét nyílt ablakban.
- A zárolt holdoutban (alacsony költség, 500 000 Ft induló tőke) a HUF-készpénz évi 8,7%-ot hozott, magas mércét állítva. Egyik jelölt sem mutatott statisztikailag szignifikáns alfát a passzív globális részvény ellen.
- A C1 kripto-trend (17,7% CAGR, Sharpe 0,61, maximális visszaesés -16% szemben a BTC vétel-és-tartás -64%-ával) és a C3 dual momentum (13,7% CAGR, Sharpe 0,43, visszaesés -14,6%) papír-tesztre érdemesnek bizonyult, bizonyítottnak nem.
- A C2, C6 és C7 elbukott a holdouton, ezért felfüggesztve.
- A kutatólabor 15 új konfigurációt vizsgált (trendkövetés, permanent portfólió változatok, variancia-kockázati prémium szabály). Egyik sem felelt meg a promóciós szabálynak; három gyenge, tizenkettő elvetve. Mind a 72 laborfutás rögzítve.
- Az előretekintő papír-portfóliók 2026 december közepén indultak. Történetük napokban mérhető, nem bizonyíték.
- A zárt telepítés 16 független papír-portfóliót követ: 7 stratégiai kihívó (C1, C3, C4, C5, E1, E2, AI1), 5 benchmark és 4 AI-kezelt portfólió (LLM_Q3_8B_v1, LLM_Q35_9B_v1, LLM_GPTOSS_20B_v1, LLM_COMMITTEE_v1).
- A négy AI-portfólió 2026-12-18-i pillanatképre kapott első validált döntéseket; a végrehajtás determinisztikusan a következő kereskedési záráson történik. Az egy- vagy néhány napos eltéréseknek nincs bizonyító ereje.
- A magyar adóhurdle számít: 15%-os kilépési adóval normál számlán egy kockázatos stratégiának 10 éven át durván 6,25% bruttó CAGR kell, hogy utolérje az adómentes 5,5%-os állampapírt, még a volatilitás figyelembevétele előtt.

Korlátok: az amerikai bejegyzésű ETF-ek kutatási proxyk (az EU lakossági befektető jellemzően UCITS megfelelőt használ); a Yahoo korrigált záróára a teljes hozamot közelíti; a magyar szja- és TBSZ-szabályok nincsenek beépítve a hozamsorokba; 2022 után nem maradt tiszta mintán kívüli időszak; a labor 2023+ diagnosztikája már ismert adat.

## Projektállapot

| Terület | Állapot | Megjegyzés |
|---|---|---|
| Determinisztikus backtest-motor, költségek, deviza, tőkeáttétel-ellenőrzés | Implementálva és tesztelve | Zárt mag; tesztek jövőbe-látásra, rejtett tőkeáttételre, költségmonotonitásra |
| Zárolt holdout és kísérleti napló | Implementálva és tesztelve | Fagyasztott jelölt-hash; érvénytelenített rácsok megőrizve |
| Papír-portfóliók és append-only állapot | Implementálva és tesztelve | Az előretekintő történet rövid; még nem bizonyíték |
| Kétnyelvű statikus irányítópult (EN/HU) | Implementálva és tesztelve | Nyilvános megjelenítési réteg ebben a repóban; böngészőben ellenőrizve |
| Adatreziliencia és frissességjelzők | Implementálva és tesztelve | FRED-kiesésnél US Treasury tartalék, a FRED-történet felülírása nélkül |
| Helyi AI-elemző és determinisztikus kapu | Kísérleti | Kis benchmarkminta; csak tanácsadó |
| AI papír-portfóliók: 3 helyi modell + egyenlő súlyú bizottság | Kísérleti | A zárt magban implementálva és tesztelve; determinisztikus végrehajtás és könyvelés; összesen 16 papír-portfólió; még nincs teljesítményállítás |
| Az AI szabad szövegének magyar lokalizációja | Kísérleti | Szám- és séma-integritás ellenőrzött; olvashatóság heurisztikus |
| Raspberry Pi autonóm működés | Zárt telepítésben implementálva és ellenőrizve | Napi systemd ciklus, AI papír-portfólió végrehajtó, mentés- és visszaállítási ellenőrzések; nyilvánosan nem érhető el |
| Független ellenőrzés / közösségi hozzájárulás | Nyitott | Lásd a Hozzájárulás szakaszt |

A tervezett munka a [`ROADMAP.md`](docs/hu/UTITERVEZET.md) fájlban van. Ezek még nincsenek implementálva, és nem állítjuk róluk, hogy készen vannak.

## Repók szerkezete

```
README.md / README.hu.md     projektáttekintés angolul és magyarul
site/                        nyilvános termék-landoló oldal (kétnyelvű, a demóval együtt telepítve)
docs/                        architektúra, helyi AI, AI papír-portfóliók, kutatási módszertan, GYIK, brand, licenc
demo/                        felépített offline demó (szintetikus adat) és forrásadatai
assets/brand/                logó, fejléc-banner, közösségi előnézet, design tokenek, architektúra-ábra
assets/screenshots/          böngészőben ellenőrzött képernyőképek a demóról
scripts/build_demo.py        determinisztikus szintetikus demógenerátor
v9/dashboard.py, v9/i18n.py  kétnyelvű irányítópult-generátor és szövegkatalógus (megjelenítési réteg)
tests/                       demó és lokalizációs tesztek, amelyek zárt adat nélkül futnak
```

A saját stratégiai implementációk, a kutatási adatgyorsítótárak, a zárt papír-állapot és a telepítési szkriptek szándékosan nem részei ennek a nyilvános repónak.

## A demó futtatása helyben

Követelmény: Python 3.9 vagy újabb (a demó felépítéséhez csak a standard könyvtár kell) és egy böngésző.

```bash
python scripts/build_demo.py --out demo
```

Ezután nyisd meg a `demo/index.html` fájlt böngészőben. A felépítés determinisztikus: kétszer futtatva azonos fájlokat ad.

## Tesztek

```bash
python -m pytest tests -q
```

A nyilvános tesztkészlet a lokalizációs szövegkatalógust, a szám-, pénznem- és dátumformázást, a 18 szakaszt és a horgonyok egyezését, a nem megbízható riportmezők HTML-escape-elését, a tagek egyensúlyát, a 16 portfóliós determinisztikus szintetikus demóépítést, valamint azt ellenőrzi, hogy a demó kimenete nem tartalmaz zárt útvonalat vagy hitelesítő adatot. A zárt repó nagyobb készletet futtat a motor, a holdout-protokoll, az adattartalék, a levelező, az AI-elemző kapu, az AI papír-portfólió végrehajtó és a portfólió-kapu lefedésére.

## Ütemterv

Lásd [`ROADMAP.md`](docs/hu/UTITERVEZET.md). Röviden: előretekintő papír-bizonyítékok gyűjtése a 16 papír-portfólióhoz, köztük az AI-portfóliókhoz és a bizottsághoz, a kísérleti AI-elemző és AI-portfóliók emberi felülvizsgálattal történő értékelése, SEC XBRL bővítés a figyelőlista fundamentumaihoz, akadálymentességi és lokalizációs hozzájárulások, valamint reprodukálható módszertanú kutatási jegyzetek publikálása.

## Hozzájárulás

Szívesen fogadunk hozzájárulásokat dokumentációhoz, lokalizációhoz, irányítópult-akadálymentesítéshez, tesztekhez és módszertani felülvizsgálathoz. A nyilvános bemutató réteg MIT licencű (lásd [`LICENSING.md`](docs/hu/LICENCIAZAS.md)); issue vagy pull request nyitásával megerősíted, hogy jogosult vagy a hozzájárulásra, és elfogadod, hogy az MIT licenc alatt kerülhet be. Ne tegyél személyes pénzügyi adatot, hitelesítő adatot vagy zárt infrastruktúra-részletet issue-ba vagy pull requestbe.

Lásd [`CONTRIBUTING.md`](docs/hu/HOZZAJARULAS.md) és [`SECURITY.md`](docs/hu/BIZTONSAG.md).

## Licenc

A repóban található nyilvános bemutató réteg az **MIT licenc** alatt érhető el; lásd [`LICENSE`](LICENSE) és [`LICENSING.md`](docs/hu/LICENCIAZAS.md). Copyright (c) 2026 BIA Maintainer. A zárt mag (motor, stratégiák, kutatási napló, valós papír-állapot, AI-portfólió-implementáció és zárt promptok) nem része a repónak, és zárt marad, minden jog fenntartva.

## Hivatkozások és köszönet

A BIA Engine-be nem másoltunk harmadik féltől származó forráskódot. Két MIT licencű repót csak olvasható referenciaként néztünk át kutatási ötletekhez (`Carm1ne6/quant-strategies`, `Jakeschincariol/day-trader-skill`); a teljes hivatkozáslista és a kapcsolódó kutatási cikkek a [`docs/THIRD_PARTY_NOTICES.md`](docs/hu/HARMADIK_FELEK.md) fájlban vannak. A zárt motor által használt adatforrások: Yahoo Finance, FRED, US Treasury és SEC EDGAR. A helyi következtetés Ollama-val, Qwen és gpt-oss modellcsaládokkal történik; semmilyen kapcsolat vagy támogatás nem áll fenn.

## Jogi nyilatkozat

A BIA Engine független kutatási és oktatási projekt, nem szabályozott befektetési szolgáltatás, nem bróker és nem nyereséges kereskedési rendszer. A papír-eredmények és történelmi szimulációk nem jósolják meg a jövőbeli hozamokat. A nyilvános demó minden száma szintetikus. A repó tartalma nem befektetési, adó- vagy jogi tanács.
