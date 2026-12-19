# Hozzájárulás

[English](../../CONTRIBUTING.md) | [Magyar](HOZZAJARULAS.md)

Köszönjük, hogy hozzájáruláson gondolkodsz. Ez a projekt a bizonyítékot, az érthetőséget és a mértékletességet értékeli a mennyiség előtt.

## Hogyan járulhatsz hozzá

- Dokumentációs hibák, homályos megfogalmazás vagy törött hivatkozások jelzése.
- Magyar vagy angol terminológia és fordítás javítása a számok, azonosítók és jelentés megváltoztatása nélkül.
- Az irányítópult akadálymentességének, billentyűzetes navigációjának, kontrasztjának és reszponzivitásának javítása.
- Tesztek a nyilvános demógenerátorhoz, a lokalizációs katalógushoz és az escape szabályokhoz.
- Módszertani felülvizsgálat és reprodukálhatósági hiányok jelzése.

## Alapszabályok

- Nincs valódi pénzes kereskedési funkció, brókerintegráció, megbízás-útvonal, tőkeáttétel vagy rövidítés.
- Ne tegyél személyes pénzügyi adatot, hitelesítő adatot, zárt IP-címet, hosztnevet vagy belső útvonalat kódba, demóba, képernyőképre vagy issue-ba.
- Minden technikai vagy pénzügyi állításnak bizonyítékhoz köthetőnek kell lennie. Ne írd le a tervezett munkát készként.
- Ne írd le a BIA Engine-t nyereségesként, szabályozott befektetési szolgáltatásként vagy gyártásra kész kereskedelmi termékként.
- A demó maradjon szintetikus és egyértelműen jelölt.
- A nyilvános bemutató réteg MIT licencű; lásd [LICENCIAZAS.md](LICENCIAZAS.md). Hozzájárulás benyújtásával megerősíted, hogy jogosult vagy rá, és elfogadod, hogy az MIT licenc alatt kerülhet be. A zárt magra ez nem vonatkozik.

## Fejlesztési folyamat

1. Forkold a repót, és hozz létre egy fókuszált branchet.
2. Tartsd a változtatásokat kicsinek és áttekinthetőnek.
3. Pull request előtt futtasd a teszteket:

   ```bash
   python -m pytest tests -q
   ```

4. Ha az irányítópult-generátort változtatod, építsd újra a demót, és ellenőrizd böngészőben mindkét nyelvet 375, 768, 1024, 1440 és 1920 pixel szélességen:

   ```bash
   python scripts/build_demo.py --out demo
   ```

5. Írd le, mi változott, miért, és hogyan ellenőrizted. Vizuális változásnál adj előtte-utána jegyzetet.

## Stílus

- Standard könyvtár elsőbbséggel. Ne adj hozzá függőséget olyasmíhez, ami néhány sorban megoldható.
- Az irányítópult maradjon önálló: külső betűtípus, szkript, kép és hálózati kérés nélkül.
- Minden nem megbízható értéket escape-elj HTML-be illesztés előtt. A riportadat és a modellkimenet nem megbízható.
- A gépi kulcsok, enumok és JSON-kulcsok maradjanak nyelvfüggetlenek.
- Az angol és magyar szövegek a `v9/i18n.py` fájlban egymás mellett élnek, azonos formázási helyőrzőkkel.
- A commit üzenetek legyenek felszólító módúak és konkrétak. A törzsben indokold a miértet.

## Biztonság

Sérülékenységet ne nyiss nyilvános issue-ban. Kövesd a [BIZTONSAG.md](BIZTONSAG.md) fájlt.
