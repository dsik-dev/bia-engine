# Brand irányelvek

[English](../BRAND_GUIDELINES.md) | [Magyar](BRAND_IRANYELVEK.md)

## Pozicionálás

**BIA: Beyond Investment Algorithms.**

A BIA prémium kvantitatív kutatási platform óvatos, bizonyíték-központú befektetőnek. Nem kripto marketingoldal, nem jelzőszolgáltatás és nem AI-hype termék. A vizuális rendszer olyan kutatási folyóirat érzetét adja szoftverben: nyugodt papír, sötét tinta, pontos vonalak, visszafogott sárgaréz akcentusok és táblázatos számok.

Az eredeti "Bitcoin Investment Assistant" név kikerült a nyilvános használatból, mert a BIA ma többeszközös kutatást és helyi AI-elemzést fed le, nem csak bitcoint. A BIA betűszó megmarad. Mérlegelt alternatívák: "Autonomous Investment Intelligence" és "Local-first Investment Intelligence". Az első jó leírás, de a "Beyond Investment Algorithms" emlékezetesebb, és a projekt alapállását fejezi ki: először determinisztikus bizonyíték, aztán algoritmus.

## Hangnem

- Nyugodt, konkrét, bizonyíték-központú.
- Egyszerű tényállítások. Nincs em-dash a nyilvános szövegben. Nincs hype szókincs.
- Az állapotot mindig nevesítsd: implementált, tesztelt, kísérleti vagy tervezett.
- Nyereséget, alfát vagy termelési készültséget bizonyíték és jóváhagyás nélkül ne állíts.
- Az angol az alapértelmezett nemzetközi nyelv. A magyar teljes értékű alternatíva, nem kisebb tükör.
- A gépi azonosítók, számok és enumok nyelvfüggetlenek maradnak.

## Logórendszer

Fájlok az `assets/brand/` alatt:

- `logo/bia-mark.svg`: elsődleges jel sötét tinta négyzeten.
- `logo/bia-mark-inverse.svg`: fordított jel világos háttérhez.
- `logo/bia-logo-light.svg`: vízszintes összeállítás világos háttérre.
- `logo/bia-logo-dark.svg`: vízszintes összeállítás sötét háttérre.
- `logo/bia-wordmark.svg`: csak szöveges összeállítás.
- `logo/favicon.svg`: favicon jel.

A jel geometrikus "B" függőleges allokációs sínből és három vízszintes sávból. A felső sáv sárgaréz, a többi papír, rétegzett portfóliósúlyokat idézve, nem árfolyamgrafikont.

Használat:

- Minimális jelméret: 24 px digitálisan, 8 mm nyomtatásban.
- A jel körüli szabad terület legalább a jelszélesség fele.
- Világos összeállítás papíron vagy fehéren, sötét összeállítás tintán vagy sötét fotón.
- Ne forgasd, nyújtsd, színezd át a palettán kívül, ne adj hozzá gradienst, árnyékot, és zsúfolt képre háttér nélkül ne tedd.
- Ne tegyél szlogent a jelbe.

## Színpaletta

| Token | Hex | Szerep |
|---|---|---|
| Ink | `#0F1B2D` | Elsődleges sötét, címsorok, sötét háttér |
| Paper | `#F5F2EC` | Oldalháttér, világos szöveg tintán |
| White | `#FFFFFF` | Kártyák, táblázatok |
| Panel | `#F1EEE7` | Másodlagos felületek, jegyzetek |
| Petrol | `#0B4F6C` | Elsődleges akcentus, linkek, fókuszgyűrű |
| Brass | `#B5851B` | Dekoratív vonalak, kiemelés, brand akcentus |
| Teal | `#0C6B58` | Pozitív számok, sikerállapot |
| Rust | `#B23A2B` | Negatív számok, kockázati figyelmeztetés |
| Slate | `#55636E` | Halvány szöveg |
| Line | `#DDD8CE` | Keretek, elválasztók |
| Figyelmeztető háttér | `#FBF4E2` | Értesítő sávok (keret `#D9B25F`, szöveg `#5C4500`) |

A szín sosem hordoz egyedül jelentést: a pozitív és negatív érték plusz- vagy mínuszjelet is kap, az állapotok szöveges címkét és ikont.

## Tipográfia

A rendszer önálló, webes betűtípus nélkül:

- Címsorok: `"Iowan Old Style", "Palatino Linotype", "Book Antiqua", Palatino, Georgia, serif`.
- Szöveg és UI: `system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif`.
- Azonosítók és kód: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`.

A számok táblázatos számjegyeket használnak. A táblázat szövege legalább 14 px, a folyószöveg 15 px. Mobilon a címsorok legalább 20 px-esek. Mondatot ne írj csupa nagybetűvel; kis, ritkított nagybetű csak címkékben és navigációs chipekben.

## Elrendezés és komponensek

- Maximális tartalomszélesség 1440 px; bőkezű függőleges ritmus a szakaszok között.
- A szakaszok serif címsort és vékony felső hajszálvonalat használnak, nyomtatott riport mintájára.
- A táblázatok lekerekített, keretezett görgető konténerben vannak. A fejléc halvány, kis, ritkított nagybetűs. Az első oszlop balra, a számoszlopok jobbra igazítottak.
- A kártyáknak egyetlen Finom keretük és 8-10 px sugaruk van. Nincs nagy árnyék, üveghatás és gradiens szöveg.
- A chipek és jelvények pirula alakúak, és nem támaszkodnak csak színre.
- Fókuszgyűrű: 2 px petrol, 2 px eltolással. Az interaktív célok legalább 44 px-esek.
- A mozgás minimális; a `prefers-reduced-motion` kikapcsolja az átmeneteket.

## Irányítópult identitás

Az irányítópult a tokeneket CSS-változókként közvetlenül megvalósítja. Világos kutatási felület; a bannereknek, közösségi előnézeteknek és logóknak van sötét változatuk sötét kontextushoz. Az architektúra-ábra ugyanazt a palettát használja: petrol a determinisztikus folyamnak, sárgaréz a nem megbízható AI-határnak.

## Képek

- Valós képernyőképek a felépített demóról, mindig szintetikus demóadatként jelölve.
- Inline SVG és vektoros eszközök előnyben. Könnyű fájlok.
- Nincs stock fotó, általános AI-kép, izzó agy, robot kabala, hamis grafikon vagy kitalált metrika.
- A dekoratív allokációs sávok absztrakt formák, nem teljesítménygrafikonok.
