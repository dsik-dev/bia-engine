# Brand irányelvek

[English](../BRAND_GUIDELINES.md) | [Magyar](BRAND_IRANYELVEK.md)

## Termékidentitás

A **BIA Engine** helyi elsőbbségű kvantitatív kutatási és autonóm papír-kereskedési platform.

Szlogen: **Kutatás. Végrehajtás. Fejlődés.**

A termék neve BIA Engine. A BIA betűszót nem erőltetjük feloldásba. A nyilvános pozicionálás komoly, modern fintech termék: obszidián és grafit felületek, visszafogott elektromos kék és ibolya akcentusok, tiszta sans-serif tipográfia, táblázatos számok és visszafogott, célirányos adatvizualizáció.

## Hangnem

- Nyugodt, konkrét, bizonyíték-központú. Tömör, tényszerű mondatok, hype nélkül.
- Az állapotot mindig mondjuk ki: implementált, tesztelt, kísérleti vagy tervezett.
- Sosem állítunk nyereséget, bizonyított alfát vagy termelési készültséget bizonyíték nélkül.
- Az angol a nemzetközi alapértelmezés; a magyar teljes értékű alternatíva.
- A gépi azonosítók, számok és enumok nyelv-semlegesek maradnak.

## Logórendszer

Fájlok az `assets/brand/` mappában:

- `logo/bia-mark.svg`: elsődleges geometriai jel sötét lekerekített négyzeten.
- `logo/bia-mark-inverse.svg`: önálló jel alternatív konténerhez.
- `logo/bia-logo-dark.svg`: vízszintes lockup sötét felülethez.
- `logo/bia-logo-light.svg`: vízszintes lockup világos felülethez.
- `logo/bia-wordmark.svg`: csak szöveges szóvédjegy.
- `logo/favicon.svg`: favicon jel (az irányítópult adat-URI-ként is inline beágyazza).

A jel eredeti geometriai „B” mag (függőleges sín és két egymásra rakott allokációs kamra) elektromos kék előre mutató chevronnal. Együtt mozgásban lévő portfólió-motorként olvasható.

Használati szabályok:

- Minimális jelméret: 24 px digitálisan.
- A jel körül legalább a jelszélesség fele legyen a szabad tér.
- Sötét lockup obszidián/grafit felületre, világos lockup fehér felületre.
- Ne nyújtsd, ne forgasd, ne adj hozzá extra gradienseket, árnyékot vagy zsúfolt háttérképet.
- A nyilvános megjelenésben a „BIA Engine” szóvédjegy és a jel együtt szerepeljen.

## Színpaletta

| Token | Hex | Szerep |
|---|---|---|
| Obszidián | `#06080D` | Oldalháttér |
| Grafit | `#0D131F` | Kártyák, felületek |
| Panel | `#111A29` | Másodlagos felületek, táblázatfejlécek |
| Vonal | `#1C2839` | Keretek és elválasztók |
| Tinta | `#F1F5FB` | Címek és elsődleges értékek |
| Szöveg | `#DCE5F2` | Törzsszöveg |
| Halvány | `#9AA8BD` | Másodlagos címkék és metaadatok |
| Elektromos kék | `#5C9DFF` | Elsődleges akcentus, linkek, aktív navigáció |
| Ibolya | `#A78BFA` | Másodlagos akcentus, AI-réteg |
| Smaragd | `#34D399` | Pozitív értékek, egészséges állapot |
| Rózsa | `#FF7A8A` | Negatív értékek, hibák |
| Borostyán | `#F5D77A` | Figyelmeztetések és demó jelölés |

A szín sosem hordoz egyedül jelentést: a pozitív/negatív értékek előjelesek, az állapotok szöveges címkét kapnak. Kontrasztcél: 4,5:1 törzsszövegre, 3:1 nagy szövegre és UI-határokra.

## Tipográfia

Önálló rendszerstackek, külső webfont nélkül:

- Címek: `"Inter", "Segoe UI Variable Display", "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif`.
- Szöveg és UI: `"Inter", "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif`.
- Azonosítók és kód: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`.

A hero címek szoros betűközt és 750-800 súlyt használnak. A számok táblázatos számjegyek. A törzsszöveg sűrű táblázatokban legalább 13 px, prózában 14-15 px; kis nagybetűs, ritkított címkék csak navigációs csoportokhoz, táblázatfejlécekhez és állapotchipekhez.

## Elrendezés és komponensek

- A termék/irányítópult app shellt használ: ragadós felső sáv, csoportosított bal navigáció asztali nézetben és vízszintes navigáció mobilon, legfeljebb 1560 px tartalmi szélesség.
- A kártyák 12-14 px lekerekítésűek, egyetlen finom kerettel és visszafogott árnyékkal. Nincs nehéz gradiens, üveghatás vagy neon izzás.
- A nyilvános landoló oldalon erős hero, termék-előnézet, tömör funkciókártyák, helyi AI folyamat, architektúra-diagram, kutatási bizonyítékok és demó CTA található.
- A táblázatok lekerekített, keretezett görgető konténerben vannak; a fejlécek halvány kis nagybetűs címkék; a számoszlopok jobbra igazítottak; a hover finom.
- A chipek és badge-ek tömör téglalapok vagy pirulák, és sosem támaszkodnak egyedül színre.
- Fókuszgyűrű: 2 px elektromos kék, 2 px eltolással. Az interaktív célok érintésen legalább 44 px-esek.
- A mozgás minimális: rövid, 150 ms hover/fókusz átmenetek; a `prefers-reduced-motion` kikapcsolja az átmeneteket.

## Irányítópult identitás

Az irányítópult az `assets/brand/design-tokens.css` tokeneket CSS-változókon keresztül valósítja meg. Sötét-első kialakítás. A nyilvános demó a felső sávban és a szalagcímen **DEMÓ** jelölést visel; a termelési irányítópulton nincs DEMÓ badge. A privát terminál tizennyolc szakaszt nyolc nézetbe rendez: Áttekintés, Portfólió-aréna, AI-aréna, Piaci radar, Kutatólabor, Kockázat és költség, Jelentések és Rendszer. Az architektúra-diagram elektromos kéket használ a determinisztikus folyamra, ibolyát a helyi AI-rétegre és borostyánt a nem megbízható és validált közötti határra.

## Képi elemek

- Valódi képernyőképek a felépített demóról, szintetikus demóadatként jelölve.
- Inline SVG és vektoros eszközök előnyben, könnyű fájlméretek.
- Nincs stock fotó, generikus AI-kép, robotmaszkott vagy kitalált metrika.
- A brand eszközök dekoratív diagramvonalai absztrakt felületi illusztrációk, nem teljesítményadatok.

## Eszközkészlet

| Eszköz | Fájl | Méret |
|---|---|---|
| GitHub hero banner (sötét) | `banners/github-hero.png` | 1600 x 420 |
| GitHub hero banner (világos) | `banners/github-hero-light.png` | 1600 x 420 |
| Közösségi előnézet (sötét) | `social/social-preview.png` | 1280 x 640 |
| Közösségi előnézet (világos) | `social/social-preview-light.png` | 1280 x 640 |
| Architektúra-diagram | `diagram/architecture.svg` | 1400 x 820 |
| Design tokenek | `design-tokens.json`, `design-tokens.css` | |
| Képernyőképek | `screenshots/*.png` | 1440, 768 és 375 px |
