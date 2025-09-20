import os
import subprocess
import uuid
from pathlib import Path
from yt_dlp import YoutubeDL
from pydub import AudioSegment

from .config import settings

Path(settings.OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.TMP_DIR).mkdir(parents=True, exist_ok=True)


def download_video_extract_audio(url: str) -> dict:
    """Download video using yt-dlp and extract audio file (wav) path and metadata.

    Returns: {"video_path": ..., "audio_path": ..., "duration": seconds}
    """
    uid = uuid.uuid4().hex[:8]
    out_template = os.path.join(settings.TMP_DIR, f"{uid}.%(ext)s")
    ydl_opts = {
        "outtmpl": out_template,
        "format": "bestaudio/best",
        "quiet": True,
        "no_warnings": True
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # typical filename
        filename = ydl.prepare_filename(info)
    # convert to wav using ffmpeg
    audio_in = None
    # find audio file (mp3/m4a/webm) saved by yt-dlp
    for ext in ("webm", "m4a", "mp3", "mkv", "mp4", "opus"):
        candidate = f"{os.path.splitext(filename)[0]}.{ext}"
        if os.path.exists(candidate):
            audio_in = candidate
            break
    if audio_in is None:
        # fallback to filename (some variants already audio)
        audio_in = filename

    audio_out = os.path.join(settings.TMP_DIR, f"{uid}.wav")
    # ffmpeg -y -i audio_in -ar 16000 -ac 1 audio_out
    cmd = [
        "ffmpeg", "-y", "-i", audio_in,
        "-ar", "16000", "-ac", "1", audio_out
    ]
    subprocess.check_call(cmd)

    return {
        "video_path": filename,
        "audio_path": audio_out,
        "duration": info.get("duration", 0),
        "title": info.get("title")
    }


def concat_audios(audio_parts: list, out_path: str):
    """Concatenate a list of wav files (same format) into out_path using pydub."""
    combined = None
    for p in audio_parts:
        seg = AudioSegment.from_file(p)
        if combined is None:
            combined = seg
        else:
            combined += seg
    combined.export(out_path, format="wav")


def replace_audio_in_video(video_path: str, new_audio_path: str, output_path: str):
    """Replace audio track in video (keep original video stream)."""
    cmd = [
        "ffmpeg", "-y", "-i", video_path, "-i", new_audio_path,
        "-c:v", "copy", "-map", "0:v:0", "-map", "1:a:0",
        "-shortest", output_path
    ]
    subprocess.check_call(cmd)
    return output_path