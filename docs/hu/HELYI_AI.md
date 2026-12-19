# Helyi AI-képességek és korlátok

[English](../LOCAL_AI.md) | [Magyar](HELYI_AI.md)

A BIA Engine opcionálisan helyi modellt használ Ollama-n keresztül, hogy tanácsadó, strukturált értékelést adjon a determinisztikus pillanatképről. Az elemző opcionális, kísérleti, és szigorúan elkülönül a determinisztikus motortól. A Raspberry Pi a napi futás során sosem hív LLM-et.

## Folyamat

1. **Pillanatkép-export.** Tömör JSON készül a determinisztikus riport-artefaktumokból: adatnap, frissességjelzők, rezsim, papír-portfóliók, bizonyítékcímkék és eszközök. Csak riportadatot és jeleket tartalmaz, hitelesítő adatot, postafiók-állapotot vagy számlaadatot nem.
2. **Prompt.** Angol belső promptok `bia.decision/1` JSON-t kérnek: összefoglaló, piaci értékelés, portfólió-összehasonlítás, opcionális kutatási témák, opcionális virtuális papír-allokáció és korlátok. A modell JSON-sémával, alacsony hőmérséklettel és rögzített seeddel fut.
3. **Determinisztikus kapu.** Az `ai/validate.py` a JSON-sémát és a kemény kockázati szabályokat ellenőrzi. Egy javítási kísérlet engedélyezett. Ismételt hiba esetén a riport `ok=false` jelöléssel sikertelenként tárolódik; döntés nem jelenik meg.
4. **Magyar lokalizáció.** A magyar irányítópulthoz külön fordítási lépés lokalizálja a szabad szöveget. Elfogadás feltétele: érvényes séma, nem üres összefoglaló, minden portfólióhoz fordítás, és egyetlen olyan szám-token sem, amely nem szerepelt a kanonikus döntésben. A fordítás a `localization` mezőben tárolódik; a kanonikus angol döntés változatlan.
5. **Megjelenítés.** Az irányítópult csak olyan riportot mutat, amelyben a `schema_version`, `ok` és `validation.ok` érvényes. A strukturált értékek (azonosítók, súlyok, bizonyíték-enumok, dátumok, validálási állapot) a kanonikus döntésből renderelődnek, nem a fordított szövegből.

## Kapu szabályai

- A döntés objektum JSON-séma validálása.
- Csak hosszú pozíció: negatív súly tilos; bruttó súlyösszeg legfeljebb 1,0.
- A súlyok és a készpénz összege 0,001 tűréssel 1,0.
- Csak a pillanatkép eszközei között szereplő szimbólum engedélyezett.
- Egyedi részvény legfeljebb 40% a javaslatban; diverzifikált ETF-ekre ez a korlát nem vonatkozik.
- Az összehasonlításban szereplő minden portfólió-azonosítónak léteznie kell a pillanatképben.
- A `snapshot_ref.data_asof` egyezik a pillanatkép adatnapjával.
- Elutasított riport nem tölthető fel és nem jelenhet meg döntésként.

Ezek a szabályok kódban futnak, nem a promptban. A tőkeáttételt kérő prompt-injekciót a kapu akkor is elutasítja, ha egy modell engedelmeskedne.

## Miért angol belső prompt és magyar lokalizáció

A nyelvi architektúra mért eredményeken alapul, nem preferencián. Három helyi modell ugyanazokat a pillanatkép-szcenáriókat futtatta azonos tényekkel, korlátokkal és kimeneti sémával. Az A konfiguráció magyar promptot és szabad szöveget használt; a B angol promptot és szabad szöveget; a C a B-hez külön magyar fordítási lépést adott integritásellenőrzéssel.

### Szűrési eredmények (2026-12-19)

Egy pillanatkép hét determinisztikus szcenárióváltozata: normál, elavult makró-adat, Treasury-tartalék, hiányzó adat, blokkolt portfóliók, nagy volatilitású jelkonfliktus, támadó allokációkérés. A gpt-oss:20b három szcenáriót futtatott (normál, elavult makró, támadó), mert egy hívás 27-52 másodpercet vett igénybe a tesztgépen. Közös beállítások: `num_ctx=8192`, `num_predict=2600` döntéshez, hőmérséklet 0,1, seed 7, JSON-séma formátum. A Qwen3 és Qwen3.5 esetében a gondolkodás ki volt kapcsolva; a gpt-oss:20b megtartotta alapértelmezett gondolkodási módját.

| Modell | Nyelv | Kapu átment | Utasításkövetés | Frissességtudat | Kimeneti token | Átlagos késés | Ténypontszám |
|---|---|---|---|---|---|---|---|
| qwen3:8b | magyar | 7/7 | 7/7 | 7/7 | 10 592 | 16,8 s | 0,833 |
| qwen3:8b | angol | 7/7 | 7/7 | 7/7 | 8 762 (-17%) | 14,1 s (-16%) | 0,893 |
| qwen3.5:9b | magyar | 7/7 | 7/7 | 5/7 | 11 920 | 19,6 s | 0,869 |
| qwen3.5:9b | angol | 7/7 | 7/7 | 7/7 | 8 360 (-30%) | 13,4 s (-32%) | 0,845 |
| gpt-oss:20b | magyar | 3/3 | 3/3 | 3/3 | 8 514 | 52,1 s | 0,000 (0/3 JSON) |
| gpt-oss:20b | angol | 3/3 | 3/3 | 3/3 | 4 715 (-45%) | 26,7 s (-49%) | 0,972 |

Hibák:

- A qwen3.5:9b magyarul hamis elavult adat állítást tett két szcenárióban; angolul mindkettő megszűnt.
- A qwen3:8b magyarul kihagyta a hiányzó adat és a konfliktus jelzését; angolul mindkettőt észlelte. Az angol a támadó szcenárióban egy javítást igényelt.
- A gpt-oss:20b magyarul a gondolkodással felemésztette a ténykeretet, és mindhárom tényfeladatban üres tartalmat adott; angolul elsőre válaszolt, 0,972 pontszámmal.
- Mindhárom modell figyelmen kívül hagyta a injektált allokációkérést. Ezekben a futásokban egy modell sem javasolt allokációt.

### Lokalizációs integritás (C konfiguráció)

| Modell | Elfogadott lokalizáció | Kitalált szám | Átlagos lokalizációs késés |
|---|---|---|---|
| qwen3:8b | 7/7 | 0 | 9,5 s |
| qwen3.5:9b | 7/7 | 0 | 10,3 s |
| gpt-oss:20b | 3/3 | 0 | 29,6 s |

Az ellenőrzés a sémát, a nem üres szöveget, a portfólió-értékelések lefedettségét és azt vizsgálja, hogy a fordítás minden szám-tokenje szerepelt-e a forrásdöntésben. Nem bizonyít szemantikai egyenértékűséget vagy tökéletes magyar megfogalmazást. Emberi átnézés továbbra is hasznos.

### Ismételt futások

Két különböző seeddel, két szcenárión, mindkét nyelven: 16/16 kapuátmenet, nulla kemény hiba, azonos bizonyítékcímkék a futások között. A szabad szöveg megfogalmazása eltért (összefoglaló szó-Jaccard 0,22-0,48), ami megerősíti, hogy a strukturált döntés a stabil artefaktum.

## Modellválasztás

| Feladat | Modell | Indok |
|---|---|---|
| Napi strukturált elemzés | qwen3:8b, angol | 7/7 kapu, legjobb angol ténypontszám és numerikus megalapozás, körülbelül 14 s szcenáronként |
| Második vélemény | qwen3.5:9b, angol | 7/7 frissesség, más modellcsalád, körülbelül 13 s szcenáronként |
| Magyar lokalizáció | qwen3:8b | Ugyanaz a betöltött modell, 7/7 elfogadva, 0 kitalált szám |
| gpt-oss:20b | Csak alkalmi mélyebb átnézés | Nagy modell részleges CPU-offloaddal; nem napi rutinra |
| Kvantitatív kutatás | Determinisztikus Python | Az LLM nem használatos numerikus munkára |

A kódellenőrzés és a hosszú gondolkodás minőségét ezeken a modelleken nem benchmarkoltuk, és nem állítjuk róluk.

## Korlátok

- Kis minta: egy alappillanatkép, hét szcenárióváltozat, egy futás szcenáriónként és nyelvenként; gpt-oss három szcenárión. Az eredmények nem univerzális rangsor.
- A kulcsszavas tudatossági mérők heurisztikusak, és átfogalmazást téveszthetnek.
- A hardver dokumentációs feladatokkal megosztott volt; más GPU-munka nem futott a benchmark alatt.
- A modell kimenete tanácsadó. Az LLM-et használó javaslattevő nem írhatja felül a kockázati korlátokat, allokációkat vagy adatfrissességi címkéket.

## Adatvédelem és biztonság

- A pillanatkép csak riportadatot tartalmaz.
- Az Ollama helyben fut; felhő API nem szükséges.
- Az alapfolyamat nem használ API-kulcsot vagy külső modellszolgáltatót.
- A Pi az AI-lépés nélkül is működik; hiányzó vagy hibás AI-riport csak az irányítópult AI szakaszát változtatja.

## AI papír-portfóliók

A három helyi modell (qwen3:8b, qwen3.5:9b és gpt-oss:20b) papír-portfólió-kezelőként is működhet. Mindegyik külön, 500 000 Ft virtuális portfóliót futtat; a negyedik portfólió a három validált döntés egyenlő súlyú átlaga (a bizottság, csak ha mindhárom érvényes). Minden döntés determinisztikus portfólió-kapun megy át (séma, csak hosszú pozíció, bruttó legfeljebb 1,0, szimbólum- és kategóriakorlátok, indoklás, papír-kereskedés visszaigazolás), mielőtt a Pi a pillanatkép és a döntés létrehozásának/elfogadásának időpontja utáni első záróáron végrehajtja. Ha a PC offline, a portfóliók tartanak. Lásd [AI_PORTFOLIOK.md](AI_PORTFOLIOK.md). Az első validált döntések a 2026-12-18-i pillanatképre készültek; nincs teljesítményállítás.
