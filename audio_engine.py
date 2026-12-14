"""Audio export for the desktop application. All processing happens locally."""
import logging
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import imageio_ffmpeg
import numpy as np
from scipy import fft
from scipy.signal.windows import hann
import onnxruntime as ort
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError, match_filter_func

MODEL = "UVR-MDX-NET-Inst_HQ_3.onnx"
MODEL_URL = "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/" + MODEL
MODEL_HASH = "317554b07fe1ea5279a77f2b1520a41ea4b93432560c4ffd08792c30fddf9adc"
RATE = 44100
MAX_SOURCE_BYTES = 512 * 1024 * 1024
MAX_MODEL_BYTES = 256 * 1024 * 1024
MAX_DURATION_SECONDS = 1800
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def youtube_url(value):
    parts = urlsplit(value.strip())
    host = parts.hostname
    video = ""
    if parts.scheme in {"http", "https"} and not parts.username and not parts.password:
        if host == "youtu.be":
            video = parts.path.strip("/")
        elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
            if parts.path == "/watch":
                video = parse_qs(parts.query).get("v", [""])[0]
            elif parts.path.startswith(("/shorts/", "/live/", "/embed/")):
                video = parts.path.split("/", 2)[2].rstrip("/")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{11}", video):
        raise ValueError("Vlož odkaz na konkrétne video na YouTube.")
    return "https://www.youtube.com/watch?v=" + video


def ffmpeg(*args):
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)]
    try:
        result = subprocess.run(cmd, capture_output=True, creationflags=FLAGS, timeout=600)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Spracovanie zvuku prekročilo časový limit.") from exc
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise RuntimeError("Spracovanie zvuku zlyhalo. " + detail[-900:])


def get_model(cache, progress):
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / MODEL
    def valid(path):
        with path.open("rb") as file:
            return hashlib.file_digest(file, "sha256").hexdigest() == MODEL_HASH
    if target.exists() and valid(target):
        return target
    progress("Sťahujem model pre karaoke…", -1)
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as file:
        tmp = Path(file.name)
    try:
        with urllib.request.urlopen(MODEL_URL, timeout=60) as response, tmp.open("wb") as file:  # nosec B310 - fixed HTTPS URL, SHA-256 checked before use
            size = int(response.headers.get("Content-Length", 0))
            while block := response.read(1024 * 1024):
                if file.tell() + len(block) > MAX_MODEL_BYTES:
                    raise RuntimeError("Model prekročil povolenú veľkosť.")
                file.write(block)
                progress("Sťahujem model pre karaoke…", int(file.tell()*100/size) if size else -1)
        if not valid(tmp):
            raise RuntimeError("Kontrola stiahnutého modelu zlyhala. Skús to znova.")
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)
    return target


def fetch_track(url, work, progress):
    def hook(info):
        total = info.get("total_bytes") or info.get("total_bytes_estimate")
        done = info.get("downloaded_bytes") or 0
        if done > MAX_SOURCE_BYTES:
            raise DownloadError("Skladba prekročila povolenú veľkosť.")
        progress("Sťahujem skladbu z YouTube…", min(100, int(done*100/total)) if total else -1)
    deno = Path(sys.executable).parent / ("deno.exe" if os.name == "nt" else "deno")
    opts = dict(logger=logging.getLogger("yt-dlp"), fixup="never", format="bestaudio/best", noplaylist=True, quiet=True, noprogress=True,
                compat_opts={"no-certifi"}, socket_timeout=25, retries=2, progress_hooks=[hook],
                outtmpl=str(work / "source.%(ext)s"),
                max_filesize=MAX_SOURCE_BYTES,
                match_filter=match_filter_func("!is_live & duration <= 1800"),
                js_runtimes={"deno": {"path": str(deno)}})
    progress("Načítavam skladbu z YouTube…", -1)
    try:
        with YoutubeDL(opts) as downloader:
            data = downloader.extract_info(youtube_url(url), download=True)
            path = Path(downloader.prepare_filename(data))
            if not path.is_file():
                raise ValueError("Vyber ukončené video so zvukovou stopou.")
            return path, data.get("title") or "Skladba"
    except DownloadError as exc:
        raise RuntimeError("YouTube skladbu neposkytol. Skontroluj odkaz alebo vyber súbor z počítača.\n\n" + str(exc)) from exc


def separate(source, work, model, progress):
    progress("Pripravujem zvuk pre karaoke…", -1)
    raw = work / "original.f32"
    ffmpeg("-i", source, "-map", "0:a:0", "-ar", RATE, "-ac", 2, "-t", MAX_DURATION_SECONDS + 1, "-f", "f32le", raw)
    if raw.stat().st_size > MAX_DURATION_SECONDS * RATE * 2 * 4:
        raise ValueError("Skladba je dlhšia ako 30 minút.")
    if raw.stat().st_size == 0:
        raise ValueError("Súbor neobsahuje zvuk.")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = min(4, os.cpu_count() or 1)
    opts.inter_op_num_threads = 1
    model_session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
    input_name = model_session.get_inputs()[0].name
    window_size, hop, edge = 6144, 1024, 12*1024
    chunk = 255*hop
    stride = chunk - 2*edge
    window = hann(window_size, sym=False).astype("f")
    signal = np.memmap(raw, dtype="<f4", mode="r").reshape(-1, 2)
    result = work / "music.f32"
    peak = 0.
    with result.open("wb") as output:
        for start in range(0, len(signal), stride):
            first = start-edge
            left, right = max(first, 0), min(first+chunk, len(signal))
            block = np.pad(signal[left:right].T, ((0, 0), (left-first, first+chunk-right)))
            block = np.pad(block, ((0, 0), (window_size//2, window_size//2)), mode="reflect")
            frames = np.lib.stride_tricks.sliding_window_view(block, window_size, axis=1)[:, ::hop]
            spec = fft.rfft(frames*window).transpose(0, 2, 1)[:, :3072]
            features = np.ascontiguousarray(np.stack([spec.real, spec.imag], axis=1).reshape(1, 4, 3072, 256))
            features[:, :, :3] = 0
            pred = model_session.run(None, {input_name: features})[0].reshape(2, 2, 3072, 256)
            spec = np.pad(pred[:, 0]+1j*pred[:, 1], ((0, 0), (0, 1), (0, 0)))
            frames = fft.irfft(spec.transpose(0, 2, 1))*window
            recovered = np.zeros_like(block)
            weight = np.zeros(block.shape[1], dtype="f")
            for t in range(256):
                span = slice(t*hop, t*hop+window_size)
                recovered[:, span] += frames[:, t]
                weight[span] += window*window
            end = min(start+stride, len(signal))
            offset = window_size//2+edge
            keep = slice(offset, offset+end-start)
            audio = recovered[:, keep]/weight[keep]
            if not np.isfinite(audio).all():
                raise RuntimeError("Model vrátil neplatný zvuk.")
            peak = max(peak, float(np.max(np.abs(audio))))
            output.write(audio.T.astype("<f4", copy=False).tobytes())
            progress("Oddeľujem spev od hudby…", round(end*100/len(signal)))
    return ["-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", result], f"volume={min(1.022, .955/max(peak, 1e-10))}"


def filename(title):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title)[:110].strip(" .") or "Skladba"
    if re.match(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)", name, re.I):
        name = "_" + name
    return name


def export(source, online, karaoke, directory, cache, progress, percent=100, track=None):
    if not 50 <= percent <= 150:
        raise ValueError("Tempo musí byť od 50 do 150 %.")
    directory = Path(directory)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if online:
            path, title = track or fetch_track(source, work, progress)
        else:
            path = Path(source)
            if not path.is_file():
                raise ValueError("Vyber zvukový alebo video súbor z počítača.")
            title = path.stem
        if path.stat().st_size > MAX_SOURCE_BYTES:
            raise ValueError("Súbor je väčší ako 512 MiB.")
        filters = []
        if karaoke:
            args, volume = separate(path, work, get_model(cache, progress), progress)
            filters.append(volume)
        else:
            args = ["-i", path]
        if percent != 100:
            filters.append(f"atempo={percent / 100:.2f}")
        if filters:
            args.extend(["-af", ",".join(filters)])
        progress("Ukladám MP3…", -1)
        with tempfile.NamedTemporaryFile(dir=directory, suffix=".mp3", delete=False) as file:
            prepared = Path(file.name)
        try:
            ffmpeg(*args, "-map", "0:a:0", "-map_metadata", "-1", "-c:a", "libmp3lame",
                   "-b:a", "320k", "-ar", RATE, "-ac", 2, prepared)
            stem = filename(title) + (" – karaoke" if karaoke else "")
            if percent != 100:
                stem += f" – {percent} %"
            index = 1
            while True:
                suffix = "" if index == 1 else f" ({index})"
                target = directory / (stem + suffix + ".mp3")
                try:
                    if os.name == "nt":
                        os.rename(prepared, target)
                    else:
                        os.link(prepared, target)
                    return target
                except FileExistsError:
                    index += 1
        finally:
            prepared.unlink(missing_ok=True)
