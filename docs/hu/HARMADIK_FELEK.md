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

### FinceptTerminal

- Repó: https://github.com/Fincept-Corporation/FinceptTerminal
- Átnézett commit: `9eb912c0a31367c04e48dff5db128154d31a4b8a`
- Licenc: AGPL-3.0-or-later
- Használat: csak olvasható architektúra- és módszertan-áttekintés. Kód nem másolva. Önállóan újraimplementált ötletek: backtest-túlilleszkedés valószínűsége (CSCV), deflált Sharpe és blokk-bootstrap robusztussági jelentés; előretekintő kockázati analitika (történeti VaR/CVaR, Euler kockázati hozzájárulás, koncentráció, diverzifikáció).

### machine-learning-for-trading (3. kiadás)

- Repó: https://github.com/stefan-jansen/machine-learning-for-trading
- Átnézett commit: `626115d92de2ae25eaa1d31ea3d7483f4b731190`
- Licenc: MIT, Copyright (c) 2024-2026 Stefan Jansen
- Használat: csak olvasható módszertani áttekintés (ETF esettanulmány, walk-forward bizonyítékhatár, portfólióépítés, költség- és kockázati fejezetek). Notebook nem futott, kód nem másolva.

### awesome-quant

- Repó: https://github.com/wilsonfreitas/awesome-quant
- Átnézett commit: `c285428fce3da53b9a3b0c5ef3594310046a2b52`
- Licenc: válogatott lista (lásd a repó metaadatait)
- Használat: felfedező forrás; a hivatkozások alapján az alábbi két projektet néztük át.

### riskparity.py

- Repó: https://github.com/convexfi/riskparity.py
- Átnézett commit: `eed1bb3ee92c06bdfa65c9536ec148f9e38c9221`
- Licenc: MIT, Copyright (c) 2021 The Authors
- Használat: csak olvasható ellenőrzés a kockázatparitás-formulákról önálló ERC implementáció előtt. Kód nem másolva.

### stochastly-calculators

- Repó: https://github.com/Stochastly/stochastly-calculators
- Átnézett commit: `5b3a18f4397acd091d37190193ad2a8806bc293c`
- Licenc: MIT, Copyright (c) 2026 Stochastly
- Használat: csak olvasható egyeztetés a publikált PSR, minimum track record length és deflált Sharpe képletekről és mértékegységekről. Kód nem másolva.

## Kutatási hivatkozások

A zárt kutatólabor önálló implementációit publikált kutatások ihlették, többek között:

- Hurst, Ooi, Pedersen (2017), "A Century of Evidence on Trend-Following Investing".
- Moskowitz, Ooi, Pedersen (2012), "Time Series Momentum".
- Bollerslev, Tauchen, Zhou (2009), "Expected Stock Returns and Variance Risk Premia".
- Browne (1981), permanent portfólió koncepció.
- Faber, "A Quantitative Approach to Tactical Asset Allocation".
- Moreira, Muir (2017), "Volatility-Managed Portfolios".
- Maillard, Roncalli, Teiletche (2010), "The Properties of Equally Weighted Risk Contribution Portfolios".
- Lopez de Prado (2016), "Building Diversified Portfolios that Outperform Out of Sample".
- Ledoit, Wolf (2004), "A well-conditioned estimator for large-dimensional covariance matrices".
- Bailey, Borwein, Lopez de Prado, Zhu (2014), "The Probability of Backtest Overfitting"; Bailey, Lopez de Prado (2014), "The Deflated Sharpe Ratio".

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
