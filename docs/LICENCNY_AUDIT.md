# Licenčný audit – 6.12.2026

Stav: otvorený; distribučné schválenie zatiaľ neudelené. Autor aplikácie Miloš Krupa / B3D; tento dokument nemení licenciu vlastného kódu. EduPage mimo rozsahu.

## Opatrenia
- Qt/PySide6/Shiboken: pri použití LGPL zachovať licenčné texty, umožniť výmenu knižníc a ladenie ich úprav, poskytnúť príslušné zdrojové kódy podľa podmienok distribúcie. https://www.qt.io/licensing/open-source-lgpl-obligations
- FFmpeg: samostatný proces, overiť konkrétnu binárku cez -version a -buildconf, licenciu a zdrojové kódy vrátane konfigurácie. https://ffmpeg.org/legal.html
- Mutagen GPL-2.0-or-later: voliteľný pre yt-dlp, najmä pre náhľady. Odstrániť z budúceho lockfile po overení, že export a YouTube fungujú bez neho. https://github.com/yt-dlp/yt-dlp#dependencies
- UVR-MDX-NET-Inst_HQ_3: upstream UVR README výslovne povoľuje používanie vlastných modelov vývojármi tretích strán podľa MIT s uvedením autorov: https://github.com/Anjok07/ultimatevocalremovergui#license . Zrkadlo https://huggingface.co/notabilia/uvr5-models/commit/d2940fdfa8d6347ca9b864b0ebae69aa3db906d7 identifikuje presný súbor SHA-256 317554b07fe1ea5279a77f2b1520a41ea4b93432560c4ffd08792c30fddf9adc a uvádza MIT a pôvod UVR. Model ponechať; zachovať oznámenia autorov. Zrkadlo nie je samostatným držiteľom práv.
- Inventár všetkých 23 položiek requirements.txt: získať licenčné súbory presných Windows wheelov vrátane pribalených natívnych knižníc, Pythonu a uv. Uchovať oznámenia a zdrojové odkazy. Samostatné sťahovanie od vydavateľa nezaručuje automatický súlad.
- Práva k hudbe a podmienky YouTube ostávajú samostatnou otázkou.

## Podmienka uzavretia
Potvrdené licencie presných artefaktov, splnené povinnosti, doložené oznámenia modelu a regresný test odstránenia Mutagen, funkčný regresný test. Tento záznam nie je právne schválenie ani potvrdenie splnenia povinností.
