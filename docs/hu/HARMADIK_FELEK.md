# Harmadik felek közleményei

[English](../THIRD_PARTY_NOTICES.md) | [Magyar](HARMADIK_FELEK.md)

A BIA Engine-be nem másoltunk harmadik féltől származó forráskódot. Külső repókat csak olvasható referenciaként néztünk át kutatási ötletekhez; az ötleteket önállóan implementáltuk, vagy nem fogadtuk el őket.

## Átnézett külső repók

### quant-strategies

- Repó: https://github.com/Carm1ne6/quant-strategies
- Átnézett commit: `0338f66b88e6244a773ae98d2e17332cb0e8c92e`
- Licenc: MIT, Copyright (c) 2026 Carm1ne6
- Megjegyzés: a repóban lévő WorldQuant 101 képlet szöveg ki van véve az MIT licenc alól, és nem használtuk.
- Használat: csak olvasható értékelés hosszú pozíciós, lakossági számlán megvalósítható ötletekhez. Kód nem másolva.

### day-trader-skill

- Repó: https://github.com/Jakeschincariol/day-trader-skill
- Átnézett commit: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`
- Licenc: MIT, Copyright (c) 2026 Jake Schincariol
- Használat: csak olvasható értékelés kereskedési skill modulokról. Kód nem másolva. Egy információs figyelőlista-bővítési ötlet későbbi lehetséges munkaként felmerült; másolt kódként nincs benne.

## Kutatási hivatkozások

A zárt kutatólabor önálló implementációit publikált kutatások ihlették, többek között:

- Hurst, Ooi, Pedersen (2017), "A Century of Evidence on Trend-Following Investing".
- Moskowitz, Ooi, Pedersen (2012), "Time Series Momentum".
- Bollerslev, Tauchen, Zhou (2009), "Expected Stock Returns and Variance Risk Premia".
- Browne (1981), permanent portfólió koncepció.
- Faber, "A Quantitative Approach to Tactical Asset Allocation".

## A dokumentációban említett adatforrások

- Yahoo Finance korrigált záróárak.
- Federal Reserve Economic Data (FRED), Federal Reserve Bank of St. Louis.
- US Department of the Treasury napi hozamgörbe, tartalék forrásként.
- US Securities and Exchange Commission EDGAR 10-K benyújtások a figyelőlista fundamentumaihoz.

A nyilvános demó szintetikus adatot tartalmaz, és egyik adathalmazt sem terjeszti. A zárt motor felhasználója felelős az egyes szolgáltatók feltételeinek betartásáért.

## Helyi modellcsaládok

A dokumentáció említi az Ollama-t és helyi modellcsaládokat, például Qwen és gpt-oss. Modellsúlyokat nem terjesztünk. Semmilyen kapcsolat vagy támogatás nem áll fenn.

## Betűtípusok és eszközök

Minden vizuális eszköz a BIA Engine számára készült SVG-ben vagy a felépített demóról készült képernyőkép. Az irányítópult rendszerbetűkészleteket használ, és nem tölt be külső betűtípust vagy szkriptet.
