# Hudba do triedy – odovzdanie správcovi školy

Balík je určený pre Windows 10/11 x64 s Windows PowerShell 5.1. Spustenie používa oprávnenia prihláseného používateľa. Tento balík na posúdenie je **bez verejne dôveryhodného Authenticode podpisu B3D**. Rozhodnutie o inštalácii patrí správcovi podľa pravidiel školy.

## Prevzatie

1. Prevezmite ZIP príslušného vydania od Miloša Krupu. SHA-256 ZIP alebo EXE si potvrďte s autorom cez druhý známy kontakt. Porovnajte ho pomocou `Get-FileHash -Algorithm SHA256`. Súčet v tom istom ZIP slúži na kontrolu obsahu; identitu autora potvrdzuje až nezávislý kontakt alebo dôveryhodný podpis.
2. Ak politika školy povoľuje konkrétny hash, správca môže na izolovanom školskom PC posúdiť presne dané vydanie. Pri pravidlách požadujúcich podpis použite schválený certifikát školy alebo vydavateľa. Verejné vydanie od autora zatiaľ takýto podpis nemá.
3. Na podpisovanie môže držiteľ oprávneného certifikátu použiť priložený Sign-SchoolRelease.ps1. Vyžaduje SignTool z Windows SDK v PATH, podpisový certifikát s dostupným kľúčom v CurrentUser/My a vlastnú službu časových pečiatok. Skript overí vstupný SHA-256, podpis, identitu certifikátu aj časovú pečiatku. Vytvorí samostatnú podpísanú kópiu. Škola pri podpise vystupuje ako podpisujúca organizácia. Vlastníctvo aplikácie ostáva autorovi.
4. Najprv vyskúšajte spustenie pod bežným účtom s politikami školy, stiahnutie modelu a nahrávku so súhlasom na použitie. Zachovajte bežné nastavenia Defendera, SmartScreen, PowerShellu a riadenia aplikácií. Prostredie blokujúce spúšťanie kódu z používateľského profilu vyžaduje rozhodnutie správcu.

## Aktualizácie a sieť

Klient používa zdroj aplikácie vložený do prevzatého EXE. Nečíta GitHub tokeny, vývojovú vetvu main ani ukazovateľ starého spúšťača. Pri aktualizácii správca schváli nové EXE rovnakým postupom. Predchádzajúci schválený balík môže uchovať pre návrat. Nahraďte staré EXE aj CMD skratky. Skôr distribuovaný spúšťač má vlastné pôvodné správanie.

Prvý štart vyžaduje prístup na HTTPS distribučné servery GitHub (uv a Python), PyPI a jeho úložisko wheelov. Karaoke pri prvom použití stiahne model UVR. Ukladá sa do profilu používateľa a kontroluje sa jeho SHA-256. Pre zdroje YouTube je potrebný prístup k YouTube a jeho mediálnym serverom. Po príprave prostredia aj modelu je možné lokálne spracovanie bez siete. Spätná väzba otvára e-mailového klienta.

## Čo školský ZIP obsahuje

EXE, tento návod, kontrolný súčet EXE, uzamknutý zoznam 20 Windows wheelov, inventár komponentov, licenčné texty a výsledok FFmpeg -buildconf/-L z Windows testu. Binárky Qt, FFmpeg, Deno, Python, uv, model ani hudobné nahrávky škola v tomto ZIP nedostáva. Ich vlastnú redistribúciu alebo zrkadlenie treba vyhodnotiť samostatne. Práva na použitie hudby ostávajú otázkou konkrétnej nahrávky.
