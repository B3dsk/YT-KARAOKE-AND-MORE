# Hudba do triedy

**Created by Miloš Krupa · B3D**

Hudobný sprievod na vyučovanie, školské besiedky a vystúpenia. Aplikácia je určená najmä učiteľkám a učiteľom základných škôl aj ľuďom, ktorí s počítačom len začínajú.

![Úvodná obrazovka aplikácie Hudba do triedy s výberom skladby, režimu karaoke a cieľového priečinka](docs/hudba-do-triedy.png)

1. Vložte odkaz na YouTube alebo vyberte súbor z počítača.
2. Pri odkaze z YouTube zvoľte **Pôvodnú skladbu** alebo **Karaoke bez spevu**. Pri súbore z počítača sa automaticky vyberie karaoke.
3. Vyberte priečinok a stlačte **Uložiť MP3** alebo **Vytvoriť karaoke MP3**. Hotovú skladbu si môžete hneď prehrať.

## Spustenie na Windows 10/11 x64

1. Stiahni [HudbaDoTriedy.exe](https://github.com/B3dsk/YT-KARAOKE-AND-MORE/releases/latest/download/HudbaDoTriedy.exe) a otvor ho dvojklikom. Ten istý súbor môžeš poslať učiteľke.
2. Prvé spustenie vyžaduje internet. Spúšťač pripraví súkromné prostredie aplikácie v používateľskom profile. Python, Git ani Visual Studio nemusíš inštalovať. Počas prípravy nechaj okno otvorené.
3. Pri prvom karaoke aplikácia stiahne približne 64 MiB modelu. Po príprave prostredia aj modelu funguje spracovanie miestnych súborov aj offline.

Spúšťač obsahuje prvú použiteľnú verziu. Pri každom otvorení skontroluje vetvu **main**. V súkromnom repozitári potrebuje na aktualizácie prístup cez prihlásený GitHub CLI, premennú GH_TOKEN s právom čítať obsah alebo uložené prihlásenie v Git Credential Manageri. Pri nedostupnom GitHube spustí poslednú lokálne overenú verziu, pri prvom štarte pribalenú verziu. Na počítači bez prístupu k súkromnému repozitáru možno novú verziu doručiť novým spúšťačom. Pri takomto odovzdaní sa má použiť novšia pribalená verzia.

## Hudba a používanie

MP3 má stereo výstup 44,1 kHz pri 320 kb/s. Kvalitu určuje pôvodná nahrávka. Karaoke oddeľuje nástroje pomocou modelu UVR-MDX-NET-Inst_HQ_3. Najmä pri zbore alebo silnom dozvuku môžu zostať stopy hlasov. Existujúci výsledok sa zachová a ďalší export dostane číselnú príponu.

YouTube poskytuje len záznamy, ku ktorým dovolí prístup. Pri zamietnutí sťahovania môžeš použiť miestny zvukový alebo video súbor. Spracovanie prebieha na počítači. Priama integrácia yt-dlp neposiela link ani hudbu službe na konverziu.

Podmienky YouTube a práva k skladbe aj konkrétnej nahrávke posúď samostatne. Používaj odkazy, pri ktorých je sťahovanie dovolené, a materiál, ktorý smieš upravovať a používať zamýšľaným spôsobom. Pri vlastných alebo licencovaných školských nahrávkach môžeš použiť pôvodný súbor priamo. [Podmienky YouTube](https://www.youtube.com/static?template=terms)

## Použité projekty

- Sťahovanie zabezpečuje [yt-dlp](https://github.com/yt-dlp/yt-dlp), [yt-dlp-ejs](https://github.com/yt-dlp/ejs) a [Deno](https://github.com/denoland/deno).
- Dekódovanie a export zabezpečuje [FFmpeg](https://ffmpeg.org/legal.html) cez [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg). Konkrétny binárny balík má vlastné licenčné podmienky.
- Za model ďakujeme tímu [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui), jeho vývojárom a tvorcom MDX-Net z KUIELab. Model sa sťahuje z [úložiska autorov](https://github.com/TRvlvr/model_repo/releases/tag/all_public_uvr_models) s kontrolou SHA-256. Výpočet používa [ONNX Runtime](https://github.com/microsoft/onnxruntime), NumPy a SciPy.
- Rozhranie používa [Qt for Python](https://www.qt.io/qt-for-python). Prostredie pripravuje [uv](https://github.com/astral-sh/uv). Balíky sa inštalujú od ich vydavateľov s pôvodnými licenčnými súbormi.

## Vývoj a overenie

Aplikácia používa Python 3.12. Presné verzie závislostí sú v requirements.txt. Po úprave aplikácie spusti `python scripts/make_launcher.py`, aby aj pribalená verzia obsahovala zmeny. Pre novú distribúciu zvýš číslo SEED_VERSION v skripte na generovanie spúšťača.

```powershell
uv venv --python 3.12
uv pip sync requirements.txt
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe scripts\smoke.py
```

Test vytvára vlastný zvukový signál, spúšťa export cez rozhranie, skúša kolíziu názvov a vykoná aj separáciu skutočným modelom. Vyžaduje internet pri prvom stiahnutí modelu. Dostupnosť konkrétnej skladby na YouTube treba overiť osobitne.
