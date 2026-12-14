# Hudba do triedy

**Created by Miloš Krupa · B3D**

Hudobný sprievod na vyučovanie, školské besiedky a vystúpenia. Aplikácia je určená najmä učiteľkám a učiteľom základných škôl aj ľuďom, ktorí s počítačom len začínajú.

![Úvodná obrazovka aplikácie Hudba do triedy s výberom skladby, režimu karaoke a cieľového priečinka](docs/hudba-do-triedy.png)

1. Vložte odkaz na YouTube alebo vyberte súbor z počítača.
2. Zvoľte **Pôvodnú skladbu** alebo **Karaoke bez spevu**. Pri súbore z počítača sa predvolí karaoke.
3. Ak chcete zmeniť tempo, kliknite na **Spomaliť / zrýchliť…**. Po načítaní sa spustí pôvodná nahrávka aj pri voľbe karaoke. Horným posuvníkom nájdete napríklad refrén. Dolným meníte tempo počas prehrávania od 50 do 150 %. Tlačidlo **Pôvodné tempo** obnoví 100 %.
4. Kliknite na **Použiť tempo**. Zmena zdroja vráti tempo na 100 %.
5. Vyberte priečinok a stlačte **Uložiť MP3** alebo **Vytvoriť karaoke MP3**. Hotovú skladbu si môžete hneď prehrať.

## Spustenie na Windows 10/11 x64

1. Stiahni [HudbaDoTriedy.exe](https://github.com/B3dsk/YT-KARAOKE-AND-MORE/releases/latest/download/HudbaDoTriedy.exe) a otvor ho dvojklikom. Ten istý súbor môžeš poslať učiteľke.
2. Prvé spustenie vyžaduje internet. Spúšťač pripraví súkromné prostredie aplikácie v používateľskom profile. Python, Git ani Visual Studio nemusíš inštalovať. Počas prípravy nechaj okno otvorené.
3. Pri prvom karaoke aplikácia stiahne približne 64 MiB modelu. Po príprave prostredia aj modelu funguje spracovanie miestnych súborov aj offline.

Školské vydanie používa iba kód vložený do EXE. Novú verziu schvaľuje a vymieňa správca. Inštalované Windows balíky majú pripnuté SHA-256. Pre školu použite [ZIP s dokumentáciou a licenčnou evidenciou](https://github.com/B3dsk/YT-KARAOKE-AND-MORE/releases/latest/download/HudbaDoTriedy-pre-skolu.zip). Verejne dôveryhodný podpis vydavateľa zatiaľ chýba. [Pokyny pre správcu](docs/PRE_SKOLSKE_IT.md).

## Hudba a používanie

MP3 má stereo výstup 44,1 kHz pri 320 kb/s. Kvalitu určuje pôvodná nahrávka. Karaoke oddeľuje nástroje pomocou modelu UVR-MDX-NET-Inst_HQ_3. Najmä pri zbore alebo silnom dozvuku môžu zostať stopy hlasov. Existujúci výsledok sa zachová a ďalší export dostane číselnú príponu.


Podmienky YouTube a práva k skladbe aj konkrétnej nahrávke posúď samostatne. 

Používaj odkazy, pri ktorých je sťahovanie dovolené, a materiál, ktorý smieš upravovať a používať zamýšľaným spôsobom. Pri vlastných alebo licencovaných školských nahrávkach môžeš použiť pôvodný súbor priamo. [Podmienky YouTube](https://www.youtube.com/static?template=terms)

## Použité projekty

- Sťahovanie zabezpečuje [yt-dlp](https://github.com/yt-dlp/yt-dlp), [yt-dlp-ejs](https://github.com/yt-dlp/ejs) a [Deno](https://github.com/denoland/deno).
- Dekódovanie a export zabezpečuje [FFmpeg](https://ffmpeg.org/legal.html) cez [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg). Konkrétny binárny balík má vlastné licenčné podmienky.
- Za model ďakujeme tímu [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui), jeho vývojárom a tvorcom MDX-Net z KUIELab. Model sa sťahuje z [úložiska autorov](https://github.com/TRvlvr/model_repo/releases/tag/all_public_uvr_models) s kontrolou SHA-256. Výpočet používa [ONNX Runtime](https://github.com/microsoft/onnxruntime), NumPy a SciPy.
- Rozhranie používa [Qt for Python](https://www.qt.io/qt-for-python). Prostredie pripravuje [uv](https://github.com/astral-sh/uv). Balíky sa inštalujú od ich vydavateľov s pôvodnými licenčnými súbormi.

