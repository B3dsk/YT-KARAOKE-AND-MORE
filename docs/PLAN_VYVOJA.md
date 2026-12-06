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


## 4. EduPage — integrácia iba oficiálnou cestou
- [ ] Pripraviť možnosť otvoriť Hudbu do triedy z EduPage cez odkaz na webovú verziu, ak škola dokáže odkaz bezpečne pridať.
- [ ] Overiť u prevádzkovateľa EduPage podporované integrácie, vloženie odkazu do rozhrania a prípadné oficiálne SSO/OAuth. Bez súhlasu a dokumentácie neimplementovať neoficiálne prihlasovanie ani plugin, ktorý zasahuje do EduPage.
- [ ] Žiadne zbieranie hesiel EduPage, scrapovanie relácií, obchádzanie zabezpečenia ani tvrdenie o oficiálnom partnerstve.
- [ ] Zachovať samostatné používanie aplikácie bez EduPage.

## 5. Bezpečnosť a audit — povinná brána pred verejným vydaním
- [ ] Zdokumentovať hrozby a hranice dôvery: sťahovanie z internetu, spracovanie nedôveryhodných médií, modely, aktualizácie, prihlasovanie, úložisko, prípadný server a EduPage.
- [ ] Vyhnúť sa zabudovaným univerzálnym heslám v produkcii; lokálne heslá chrániť Argon2id so soľou, bezpečná obnova, ochrana proti hádaniu hesiel. Produkčné prihlasovanie nesmie závisieť od verejne známeho vývojového hesla.
- [ ] Kontrola vstupov a URL (vrátane SSRF, ak vznikne backend), limity veľkosti súborov, bezpečné dočasné priečinky, ochrana pred path traversal, izolácia konverzie a limity CPU/RAM/disku.
- [ ] Žiadne shell=True s používateľským vstupom; žiadne spúšťanie nedôveryhodného kódu ani vypínanie antivírusu. Externé nástroje a modely s overenou integritou a pôvodom.
- [ ] Overované aktualizácie, rollback a jasný update kanál; nepoužívať neoverené skripty alebo tokeny GitHubu na počítačoch učiteľov.
- [ ] SCA a kontrola licencií, SBOM, sken tajomstiev, statická analýza (napr. Bandit/Semgrep), dependency audit, testy autentifikácie a chybových stavov v CI.
- [ ] Mobilné platformy: bezpečné úložisko tajomstiev, TLS, minimálne oprávnenia, pravidlá Google Play/App Store, žiadne obchádzanie pravidiel služieb.
- [ ] GDPR: minimalizovať údaje, zverejniť informácie o spracúvaní, retenciu a prístupové práva; pri školských údajoch posúdiť roly prevádzkovateľa/sprostredkovateľa.
- [ ] Pripraviť auditný balík: architektúra, threat model, SBOM, licencie, výsledky CI, záznamy testov, postup aktualizácií, bezpečnostná politika a zoznam otvorených rizík.
- [ ] Pred vydaním nezávislý bezpečnostný audit/penetračný test a oprava nálezov; nevyhlasovať „100 % bezpečné“ alebo „audit prejde“ bez skutočného posúdenia.
