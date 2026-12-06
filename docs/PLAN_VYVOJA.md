# Plán vývoja — Hudba do triedy

Stav k 2026-12-06: používateľ potvrdil, že existujúca Windows aplikácia pri jeho skúške funguje. Zachovať jej súčasné funkcie a nezavádzať regresie. Repozitár zostáva súkromný počas vývoja.

## 1. Windows — najbližšia verzia
- [ ] Pridať jednoduchú prihlasovaciu obrazovku s názvom Hudba do triedy a autorom Miloš Krupa · B3D.
- [ ] Vývojový režim: predvolené heslo `11111111`, výlučne pre testovanie. Nespoliehať sa naň ako na produkčné zabezpečenie; nevkladať produkčné tajomstvá do zdrojového kódu.
- [ ] Heslo maskovať, pridať tlačidlo zobraziť/skryť a zrozumiteľné chybové hlásenie.
- [ ] Produkčný režim: pri prvom spustení používateľ nastaví vlastné heslo; uložiť iba bezpečný salted password hash (napr. Argon2id), nie plaintext. Vývojové heslo v produkcii zakázať.
- [ ] Vymyslieť bezpečnú obnovu hesla bez univerzálneho zadného hesla; pri lokálnych účtoch jasne vysvetliť dôsledky resetu.
- [ ] Zachovať funkčný export pôvodnej MP3, karaoke, miestny súbor, YouTube odkazy s oprávneným použitím, výber cieľa a prehratie výsledku.
- [ ] Skontrolovať prvé spustenie na čistom Windows 10/11 bez Pythonu, Gitu či Visual Studia; zobraziť jasný postup prípravy a priebeh.
- [ ] Skontrolovať aktualizácie, kontrolu integrity, fallback na poslednú funkčnú verziu a správanie pri výpadku internetu.
- [ ] Pripraviť distribúciu jedným spúšťacím súborom; odlíšiť „bez ručnej inštalácie“ od automatického sťahovania runtime pri prvom štarte.
- [ ] Automatické smoke testy a Windows CI; otestovať prihlasovanie, export, chyby a update.

## 2. Distribúcia cez GitHub
- [ ] Kým je repozitár súkromný, nevyžadovať od bežného používateľa GitHub token alebo prihlasovanie do GitHubu.
- [ ] Pred verejným vydaním pripraviť podpísané zostavy / vydania a overované aktualizácie cez verejne dostupné release artefakty alebo samostatný distribučný kanál.
- [ ] Repozitár zverejniť až po kontrole zdrojov, licencií, tajomstiev, testov a používateľského návodu.

## 3. Android a iOS
- [ ] Zvoliť zdieľaný UI základ (napr. Flutter) a spoločnú logiku používateľských scenárov.
- [ ] Navrhnúť mobilný import lokálnych audio súborov, export, zdieľanie a bezpečné lokálne prihlasovanie.
- [ ] Overiť reálnu uskutočniteľnosť oddelenia vokálov na zariadení alebo cez voliteľný server; transparentne riešiť súkromie, náklady a offline režim.
- [ ] Skontrolovať pravidlá platforiem a licenčné/používateľské podmienky pre získavanie obsahu z YouTube.
- [ ] Otestovať Android APK/AAB a iOS cez TestFlight pred distribúciou.

## Kritérium hotovo
Žiadna úloha sa neoznačí za hotovú iba podľa existencie kódu. Vyžaduje úspešný test a pri vydaní aj skúšku na čistom zariadení.
