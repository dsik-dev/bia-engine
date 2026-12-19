# Architektúra

[English](../ARCHITECTURE.md) | [Magyar](ARCHITEKTURA.md)

A BIA Engine külön rétegekbe választja a determinisztikus számvitelt, a kutatási bizonyítékokat, a megjelenítést és az opcionális AI-tanácsadást, explicit bizalmi határokkal. A nyilvános repó a megjelenítési réteget, a dokumentációt, a brand eszközöket és egy szintetikus demót tartalmaz. A magmotor, a stratégiai definíciók, a kutatási adatgyorsítótárak, a zárt papír-állapot és a telepítési szkriptek a zárt repóban maradnak.

## Rétegek

| Réteg | Feladat | Nyilvános itt? |
|---|---|---|
| Adat | Yahoo Finance korrigált záróár, FRED makró-sorozatok, US Treasury tartalék hozamgörbe, SEC 10-K figyelőlista tények | Interfész leírva; kód zárt |
| Adatállapot | Frissesség, gyorsítótár-kor, elavult/tartalék/blokkolt jelzők riportokba írva | Interfész leírva |
| Determinisztikus motor | Piacmodell, jelek, költségek, deviza, no-trade sáv, papír-számvitel, metrikák | Zárt |
| Kutatási protokoll | Kísérleti napló, fagyasztott jelölt-hash, egyszeri zárolt holdout | Zárt |
| Riportok | JSON-artefaktumok az irányítópultnak, összefoglalónak, e-mailnek és AI-pillanatképnek | Sémák leírva |
| AI papír-portfóliók | Validált helyi LLM-döntések determinisztikus végrehajtása és könyvelése; 3 modell-portfólió és egyenlő súlyú bizottság | Interfész és módszertan leírva; kód zárt |
| Irányítópult | Statikus, önálló, kétnyelvű HTML, determinisztikus címkék és formázás | Nyilvános (`v9/dashboard.py`, `v9/i18n.py`) |
| AI-elemző (opcionális) | Pillanatkép-export, helyi Ollama hívás, determinisztikus kapu, magyar lokalizáció | Interfészek leírva; csomag zárt |
| Üzemeltetés | Raspberry Pi systemd időzítők, loopback statikus szerver, LAN fordított proxy | Zárt |

## Determinisztikus magszabályok

Ezek a szabályok tesztekben érvényesülnek a zárt repóban:

- **Nincs jövőbe-látás.** A `t` napi záráskor számolt jel a `t+lag` záráson hajtódik végre, és a következő naptól hoz.
- **Nincs rejtett tőkeáttétel.** Csak hosszú pozíció, rövidítés nélkül, bruttó kitettség legfeljebb 100%. A 8%-os no-trade sávon belüli méretezés újranormalizált. A sávhiba, amely 100% bruttó fölé engedte a pozíciókat, javítva lett, és az érintett rácsok érvénytelen jelöléssel maradtak a naplóban.
- **HUF alap.** Az árak és devizák HUF-ra konvertálva. A jelek HUF-ban mért teljes hozamú sorozatokon készülnek.
- **Explicit költségek.** A kereskedési költségek szcenárió-feltételezések (alacsony, közepes, magas), nem bróker ajánlatok. A modell bps-t, minimum díjat és devizafelárat tartalmaz nem HUF eszközökre.
- **Append-only előretekintő állapot.** A papír-portfólió NAV és jelek naponta egyszer íródnak, sosem íródnak felül.

## Riportok és szerződések

Az irányítópult JSON-riportokat olvas, és sosem módosítja őket. Hiányzó vagy hibás fájl lokalizált "nincs adat" állapotot jelenít meg, nem omlik össze.

| Fájl | Tartalom |
|---|---|
| `reports/paper_summary.json` | Portfólió NAV, hozam, visszaesés, költségteher, forgalom, célsúlyok, végrehajtási térkép, felfüggesztett lista |
| `reports/regime.json` | Piaci rezsim címke, szabály, VIX, hozamgörbe, trend és deviza mutatók |
| `reports/research_summary.json` | Kísérletszámok, érvénytelenített rácsok, fagyasztott hash, zárolt holdout eredmények |
| `reports/alternatives.json` | Eszközosztály-történetek HUF-ban |
| `reports/watchlist.json` | Figyelőlista árak, állapotcímkék, SEC fundamentumok és értékeltség |
| `reports/lab_summary.json` | Determinisztikus kutatólabor konfigurációk, benchmarkok, adóhurdle |
| `reports/ai_analyst.json` | Validált helyi AI-riport; csak akkor jelenik meg, ha a séma, `ok` és `validation.ok` igaz |
| `reports/ai_portfolios.json` | Előretekintő AI papír-portfóliók: NAV, súlyok, készpénz, költségek, kötések, várakozó/blokkolt állapot, benchmarkok |
| `reports/ai_market.json` | Csak olvasható piaci pillanatkép a PC-s helyi modelleknek (jellemzők, rezsim, makró, korlátok) |
| `reports/macro_data_status.json` | Sorozatonkénti forrás, gyorsítótár-kor, utolsó megfigyelés, elavult és tartalék jelzők |
| `reports/last_run.json` | Napi futás állapota |
| `state/<id>/nav.csv`, `state/<id>/signals.jsonl` | Append-only papír-portfólió bizonyíték |
| `ledger/experiments.jsonl` | Fagyasztott kutatási napló |

## Irányítópult-renderelés

A `v9/dashboard.py` egy statikus HTML-dokumentumot épít inline CSS-sel, inline SVG-vel, külső kérés nélkül. A `v9/i18n.py` minden felületi szöveget angol/magyar párként tárol, azonos formázási helyőrzőkkel.

- `render(root, lang="hu")` egynyelvű dokumentumot ad. A magyar marad a meglévő zárt Pi-telepítés alapértelmezése.
- `render_bilingual(root, default_lang="en")` egy dokumentumban angol és magyar panelt ad, ugyanazzal a generátorral renderelve, EN/HU választóval. Alapból az angol látszik. A választás `?lang=` és `localStorage` tárolja.
- Minden panel előtaggal ellátott azonosítókkal és saját ragadós navigációval rendelkezik, így a horgonyok nem ütköznek.
- A számok, pénznemek és dátumok helyi formázást kapnak: angolul `1,234,567.89` / `HUF 976,237` / `Dec 18, 2026`; magyarul `1 234 567,89` / `976 237 Ft` / `2026. 12. 18.`.
- A riportadat adhat opcionális `<mezo>_en` és `<mezo>_hu` változatokat; az ismert riportcímkéket determinisztikus katalógus fordítja. A szabad szöveget `html.escape` védi.
- A demóépítés mindkét nyelven feltűnő szintetikus adat szalagcímet és jelvényt tesz a lapra.

A nyelvi szétválasztás tudatos: ugyanaz a generátor és ugyanazok a riportértékek táplálják mindkét nyelvet. A lokalizáció sosem változtat számot, azonosítót, allokációt vagy validálási állapotot.

## Helyi AI-folyamat

Az opcionális elemző külön csomag a PC-n. Csak olvasható pillanatképet olvas, helyi Ollama-modellt hív, a JSON-t determinisztikus kapuval validálja, és opcionálisan validált riportot ír. A sikertelen validálás sikertelen riportként archiválódik, és sosem jelenik meg döntésként. Három helyi modell külön papír-portfóliót is kezelhet determinisztikus portfólió-kapu mögött; a Pi csak validált döntéseket hajt végre a pillanatkép és a döntés létrehozásának/elfogadásának időpontja utáni első záróáron. Részletek: [HELYI_AI.md](HELYI_AI.md) és [AI_PORTFOLIOK.md](AI_PORTFOLIOK.md).

## Bizalmi határok

| Határ | Nem megbízható bemenet | Kontroll |
|---|---|---|
| Piaci adat | Harmadik féltől származó ár- és makró-sorozat | Explicit forrás- és állapotjelzők; a FRED-történetet a tartalék adat sosem írja felül |
| LLM kimenet | Modell által generált JSON és szabad szöveg | JSON-séma, kockázati szabályok, adatnap-ellenőrzés, egy javítási kísérlet, fail-closed tárolás |
| Lokalizáció | Fordított szabad szöveg | Séma- és numerikus integritásellenőrzés; a kanonikus döntés változatlan |
| Riport a HTML-ben | Riportmezők, modellszöveggel együtt | Minden adatérték HTML-escape-elve; a katalógus HTML statikus |
| SSH szinkron segédek | Távoli útvonalak, riportmezők | Regex allowlisták, méretkorlát, validálás bármely subprocess előtt |
| Nyilvános demó | Nincs | Teljesen statikus offline fájl; csak szintetikus adat |

## Nyelvi szabály

- Belső promptok, strukturált döntések, gépi kulcsok, naplók és technikai dokumentáció: angol.
- Felhasználói irányítópult, befektetési magyarázatok, e-mail riportok és végső összefoglalók: magyar, determinisztikusan renderelve a validált strukturált döntésekből.
- Angol az alapértelmezés a nemzetközi demókhoz; a magyar teljes értékű alternatíva, nem részleges fordítás.

## Üzemeltetési koncepció

A zárt telepítés systemd időzítővel futtatja a napi determinisztikus feladatot az amerikai zárás után. A generált oldalt statikus szerver szolgálja ki a loopback interfészre, és csak a LAN-on érhető el hitelesített, TLS-es fordított proxy mögött. A Raspberry Pi független a PC-től és az AI-lépéstől. A telepítés nem tartalmaz brókerintegrációt és megbízás-útvonalat.
