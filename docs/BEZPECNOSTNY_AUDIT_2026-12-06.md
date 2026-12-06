# Predbežný bezpečnostný audit — Hudba do triedy
Dátum: 2026-12-06. Rozsah: statická manuálna kontrola app.py, audio_engine.py, scripts/start.ps1, Spustit_Karaoke.cmd, requirements.txt, scripts/smoke.py, .github/workflows/windows.yml. Nie je to penetračný test ani nezávislá certifikácia. Existujúce funkčné spracovanie zvuku nebolo v tejto kontrole znovu spustené.

## Verdikt
**NEODPORÚČA SA zatiaľ na verejné vydanie alebo externý bezpečnostný audit bez nápravy.** Potvrdené slabé miesta v supply-chain a dostupnosti; žiadny preukázaný vzdialený exploit z tejto kontroly. Závažnosť je predbežná, bez dynamického overenia.

| ID | Priorita | Zistenie a dôkaz | Odporúčaná náprava |
|---|---|---|---|
| A-01 | Vysoká | scripts/start.ps1: aktualizácia sťahuje GitHub zipball podľa SHA commitu, ale obsah archívu nepodlieha nezávislému podpisu ani overeniu proti dôveryhodnému manifestu; spúšťač automaticky vykoná stiahnutý Python kód. SHA revízie z API sama osebe nie je podpis vydania. | Podpísaný release manifest + SHA-256 archívu, oddelené release kanály, schválenie a rollback; nebrať každý commit main ako produkčnú aktualizáciu. |
| A-02 | Vysoká | requirements.txt: verzie sú fixované, ale bez --hash pre distribučné balíky; uv pip sync inštaluje z PyPI. | Generovať uzamknutý súbor s hashmi, kontrola pôvodu, SCA/SBOM, pravidelný audit CVE a licencií. |
| A-03 | Stredná až vysoká | audio_engine.py: FFmpeg dekóduje ľubovoľný miestny súbor a súbory stiahnuté z internetu bez časových, veľkostných a zdrojových limitov; dlhé médiá môžu vyčerpať RAM/disk/CPU. | Limity vstupu a trvania, timeouty procesov, bezpečné prerušenie, obmedzenie diskového priestoru, testy poškodených súborov. |
| A-04 | Stredná | scripts/start.ps1: marker 'prepared' sa používa ako indikátor hotového runtime bez opätovného overenia integrity jednotlivých balíkov; app self-check iba spustí FFmpeg -version. | Kontrolovať integritu zostavy, používať izolované verzované prostredia, rozšíriť self-check a test aktualizácie. |
| A-05 | Stredná | .github/workflows/windows.yml: jeden workflow overuje spúšťač a smoke testy, ale neobsahuje SAST, secret scan, SCA ani testy chybových bezpečnostných scenárov. | Pridať bezpečnostné CI brány a auditný záznam. |
| A-06 | Stredná | app.py: export začína vytvorením cieľového priečinka a UI neponúka limit veľkosti ani kontrolu dostupného miesta; spracovanie nemá viditeľné tlačidlo Zrušiť. | Overiť cieľ, voľné miesto a dostupné zdroje; umožniť bezpečné zrušenie. |
| A-07 | Vysoká pred vydaním | Prihlasovanie ešte nie je implementované; plánované vývojové heslo 11111111 nesmie byť súčasťou produkčného autentifikačného mechanizmu. | Oddelený dev režim, produkčné prvé nastavenie vlastného hesla, Argon2id, bezpečná obnova a testy. |
| A-08 | Stredná | Spúšťač kontroluje hash UV archívu a audio_engine.py kontroluje SHA-256 karaoke modelu — pozitívne; no celý dodávateľský reťazec zatiaľ nemá jednotný overovací proces. | Zaviesť podpisovanie artefaktov, provenance, SBOM, licenčné posúdenie. |

## Pozitívne pozorovania
- youtube_url() prijíma iba konkrétne YouTube domény a identifikátor videa s 11 znakmi; znižuje riziko ľubovoľných URL.
- ffmpeg() používa subprocess.run so zoznamom argumentov, nie shell=True.
- Sťahovaný model má SHA-256 kontrolu; balík uv má explicitný SHA-256 hash.
- Pri exporte sa používa dočasný súbor a riešia sa kolízie názvov; test smoke pokrýva GUI, MP3, karaoke a dekódovanie.
- GitHub Actions má minimálne contents: read.

## Obmedzenia a následné kroky
Tento audit nezahŕňa beh na čistom Windows, dynamické fuzzovanie FFmpeg, penetračný test, overenie zraniteľností konkrétnych binárnych závislostí ani úplný licenčný/GDPR audit. GitHub Actions výsledok sa môže meniť. Po oprave nálezov zopakovať statický audit, spustiť CI, potom nezávislý audit pred verejným vydaním.
