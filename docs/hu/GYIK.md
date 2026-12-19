# Gyakran ismételt kérdések

[English](../FAQ.md) | [Magyar](GYIK.md)

## Kereskedési bot a BIA Engine?

Nem. A BIA Engine determinisztikus kutatómotor és papír-portfólió-követő. Nincs brókerintegrációja és megbízás-útvonala. Valódi megbízást nem tud adni.

## Kezel valódi pénzt?

Nem. A portfóliók virtuális papír-portfóliók 500 000 Ft névértékű tőkével. Az irányítópult kifejezetten jelzi, hogy csak papír-kereskedés látható.

## Nyereséges a BIA Engine? Van bizonyított stratégiája?

Nem találtunk bizonyított előnyt. A zárolt holdoutban egyik jelölt sem mutatott statisztikailag szignifikáns alfát a passzív globális részvény ellen, és a HUF-készpénz magas mérce volt. A C1 kripto-trend és a C3 dual momentum papír-tesztre érdemes minősítést kapott, bizonyítottat nem. A C2, C6 és C7 felfüggesztve. A kutatólabor 15 további konfigurációt vizsgált, egyet sem promotált.

## Akkor miért érdemes publikálni?

A mérnöki és kutatási fegyelem a lényeg: determinisztikus számvitel, append-only naplóban rögzített zárolt holdout, fail-closed kapu az LLM kimenete körül, mért prompt-nyelvi döntés, Raspberry Pi napi ciklus LLM-függőség nélkül, kétnyelvű statikus irányítópult. A negatív kutatási eredmény értékes, ha a folyamat őszinte.

## Mi az AI szerepe?

Opcionális és tanácsadó. Helyi Ollama-modell átnéz egy csak olvasható pillanatképet, és strukturált JSON-t ad vissza. Determinisztikus kapu validálja a sémát és a kockázati szabályokat, mielőtt bármi tárolódna vagy megjelenne. A Pi AI nélkül fut. A modell nem változtathat allokációt, kockázati korlátot vagy adatállapotot.

## Miért angolok a belső promptok, ha az irányítópult magyar?

Egy rögzített benchmark szerint az angol belső promptok csökkentették a kimeneti tokeneket és a késést, és javították a frissesség- és hiányzóadat-tudatosságot. A strukturált döntés angol marad; külön fordítási lépés adja a magyar szabad szöveget numerikus integritás-ellenőrzéssel. Az irányítópult az azonosítókat, számokat, súlyokat és validálási állapotokat mindkét nyelven a kanonikus döntésből rendereli.

## Honnan származnak az adatok?

A zárt motor Yahoo Finance korrigált záróárat, FRED makró-sorozatokat, a hivatalos US Treasury hozamgörbét tartalékként, ha a FRED elérhetetlen, valamint SEC EDGAR 10-K tényeket használ a figyelőlistához. A nyilvános demó szintetikus adatot használ, amelyet a `scripts/build_demo.py` állít elő; valós piaci adatot nem tartalmaz.

## Miért HUF és magyar sajátosságok?

A rendszer magyar lakossági befektetőnek készült HUF alappal, devizakonverzióval, UCITS végrehajtási leképezéssel és adóhurdle összehasonlítással. A magyar állampapírok és a TBSZ szabályai mássá teszik az összehasonlítást, mint egy USD-befektetőnél.

## Milyen hardver kell?

A demó építéséhez csak Python és böngésző kell. A zárt napi motor Raspberry Pi 5-ön (ARM) fut systemd időzítőkkel és loopback statikus szerverrel. Az opcionális helyi AI PC-n, Ollama-val fut. A rögzített benchmarkban a qwen3:8b és qwen3.5:9b körülbelül 10 GB VRAM-ba fért; a gpt-oss:20b (14 GB) részleges CPU-offloadot igényelt.

## Miért szintetikus számok vannak a demóban?

A valós papír-állapot, kutatási eredmények vagy személyes pénzügyi adatok publikálása nincs jóváhagyva. A szintetikus adat lehetővé teszi, hogy bárki biztonságosan megvizsgálja az interfészt, a kétnyelvű elrendezést és a validálási állapotokat. A demó szalagcím ezt mindkét nyelven jelzi.

## Futtathatom a teljes rendszert?

A nyilvános repó az MIT licencű megjelenítési réteget, a demógenerátort és a dokumentációt tartalmazza. A motor, a stratégiák, az adatgyorsítótárak és a telepítési szkriptek zártak, minden jog fenntartva; lásd [LICENCIAZAS.md](LICENCIAZAS.md).

## Milyen licenc érvényes?

A repóban található nyilvános bemutató réteg MIT licencű (lásd `LICENSE` és `LICENSING.md`). A zárt mag (motor, stratégiák, kutatási napló, valós papír-állapot, AI-portfólió-implementáció és zárt promptok) nem része a repónak, és zárt marad, minden jog fenntartva.

## Hogyan járulhatok hozzá?

Dokumentáció, lokalizáció, akadálymentesség, tesztek és módszertani felülvizsgálat szívesen fogadott. Lásd [HOZZAJARULAS.md](HOZZAJARULAS.md) és [BIZTONSAG.md](BIZTONSAG.md).

## Mik azok az AI papír-portfóliók és a befektetési bizottság?

Három helyi modell (qwen3:8b, qwen3.5:9b, gpt-oss:20b) külön, 500 000 Ft virtuális papír-portfóliót kezel. A negyedik portfólió a validált döntéseik egyenlő súlyú átlaga, csak akkor számolva, ha mindhárom döntés érvényes. Minden döntés determinisztikus kapun megy át, és a Pi a pillanatkép, valamint a döntés létrehozásának/elfogadásának időpontja utáni első záróáron hajtja végre; a zárás után készült vagy elfogadott döntés a következő jogosult záróárra vár, nem hajtódik végre visszamenőlegesen. Ha nem érkezik érvényes döntés, a portfólió tart. A meglévő stratégiai és benchmark portfóliókkal együtt a zárt telepítés 16 független papír-portfóliót követ. Az első validált döntések a 2026-12-18-i pillanatképre készültek; még nincs teljesítményállítás.

## Ugyanaz a nyilvános demó, mint a zárt előretekintő eredmény?

Nem. A nyilvános demó szintetikus, és mindkét nyelven jelölt. A zárt előretekintő papír-eredmények nem publikusak, és a rövid történetek nem bizonyítékok.
