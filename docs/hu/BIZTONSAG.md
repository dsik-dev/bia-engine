# Biztonsági szabályzat

[English](../../SECURITY.md) | [Magyar](BIZTONSAG.md)

## Sérülékenység bejelentése

Jelentsd a biztonsági hibákat privát módon a repó GitHub Security Advisory csatornáján, ha elérhető, vagy a repóhoz tartozó GitHub-profil szerinti fenntartón keresztül. Ne tegyél hitelesítő adatot, személyes számlaadatot vagy termelési infrastruktúra-részletet nyilvános issue-ba.

Adj világos leírást, reprodukciós lépéseket és az érintett fájlt vagy oldalt. A bejelentés átnézésekor visszaigazolást kapsz.

## Hatókör

Hatókörön belül:

- A statikus kétnyelvű irányítópult-generátor (`v9/dashboard.py`, `v9/i18n.py`).
- A `scripts/build_demo.py` demóépítő és a generált demófájlok.
- Riportmezőkön át megjelenő tárolt vagy visszavert cross-site scripting.
- Nem megbízható modell- vagy riportszöveg escape nélküli megjelenítése.

Hatókörön kívül:

- A zárt termelési telepítés, a zárt hálózat és a zárt kutatási adatok nem részei ennek a repónak.
- A dokumentációban említett harmadik féltől származó szolgáltatások.

## Biztonsági modell

- A nyilvános demó statikus offline HTML-fájl: nincs hálózati kérés, külső erőforrás és szerveroldali kód.
- A teljes rendszer AI-utja minden modellkimenetet nem megbízható bemenetként kezel. A kimenetnek JSON-sémát és determinisztikus kockázati szabályokat kell teljesítenie, mielőtt döntésként tárolódik vagy megjelenik.
- A lokalizáció integritásellenőrzött, és sosem változtat számot, azonosítót vagy validálási állapotot.
- Az irányítópult minden riportból származó szövegét HTML-escape védi. A katalógus HTML statikus és megbízható.
- Hitelesítő adat, token, SSH-kulcs, `.env` fájl és személyes számlaadat nem tartozik ebbe a repóba.
- A rendszernek nincs brókerintegrációja és megbízás-funkciója.

## Támogatott verziók

Ez kutatási előnézet. A biztonsági javítások a repó legutóbbi nyilvános állapotát célozzák.
