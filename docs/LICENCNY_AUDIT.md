# Licenčný audit – 6.12.2026

Stav: otvorený; distribučné schválenie zatiaľ neudelené. Autor aplikácie Miloš Krupa / B3D; tento dokument nemení licenciu vlastného kódu. EduPage mimo rozsahu.

## Opatrenia
- Qt/PySide6/Shiboken: pri použití LGPL zachovať licenčné texty, umožniť výmenu knižníc a ladenie ich úprav, poskytnúť príslušné zdrojové kódy podľa podmienok distribúcie. https://www.qt.io/licensing/open-source-lgpl-obligations
- FFmpeg: samostatný proces, overiť konkrétnu binárku cez -version a -buildconf, licenciu a zdrojové kódy vrátane konfigurácie. https://ffmpeg.org/legal.html
- Mutagen GPL-2.0-or-later: voliteľný pre yt-dlp, najmä pre náhľady. Odstrániť z budúceho lockfile po overení, že export a YouTube fungujú bez neho. https://github.com/yt-dlp/yt-dlp#dependencies
- UVR-MDX-NET-Inst_HQ_3: verejné zrkadlá uvádzajú MIT, iné uvádzajú nejasnú licenciu váh. Vyžiadať alebo nájsť jednoznačné potvrdenie od držiteľa práv pre konkrétne váhy; alternatívne použiť model s explicitnou licenciou a znovu otestovať kvalitu. https://github.com/TRvlvr/model_repo/releases/tag/all_public_uvr_models
- Inventár všetkých 23 položiek requirements.txt: získať licenčné súbory presných Windows wheelov vrátane pribalených natívnych knižníc, Pythonu a uv. Uchovať oznámenia a zdrojové odkazy. Samostatné sťahovanie od vydavateľa nezaručuje automatický súlad.
- Práva k hudbe a podmienky YouTube ostávajú samostatnou otázkou.

## Podmienka uzavretia
Potvrdené licencie presných artefaktov, splnené povinnosti, odstránené nejasnosti modelu a Mutagen, funkčný regresný test. Tento záznam nie je právne schválenie ani potvrdenie splnenia povinností.
