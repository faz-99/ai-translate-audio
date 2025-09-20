import os
import uuid
import subprocess
from celery import Celery
from .config import settings
from .utils import download_video_extract_audio, concat_audios, replace_audio_in_video
import openai
import time

openai.api_key = settings.OPENAI_API_KEY

celery = Celery(__name__, broker=settings.REDIS_URL, backend=settings.REDIS_URL)


@celery.task(bind=True)
def process_video_translate(self, url: str, target_lang: str = "en"):
    """Full pipeline:
      1. download video + extract audio
      2. transcribe audio (Whisper)
      3. translate transcript
      4. synthesize TTS per chunk
      5. stitch TTS segments
      6. replace audio in video
      7. return result URL/path
    """
    job_id = self.request.id or uuid.uuid4().hex
    tmp_dir = os.path.join(settings.TMP_DIR, job_id)
    os.makedirs(tmp_dir, exist_ok=True)

    meta = download_video_extract_audio(url)
    audio_wav = meta["audio_path"]
    video_path = meta["video_path"]

    # 2) Transcribe using OpenAI Whisper (speech-to-text) - chunk-based
    # We'll call openai.Audio.transcriptions or speech to text endpoint

    # If audio longer than allowed, chunk it using ffmpeg by time slices
    duration = meta.get("duration", 0)
    max_chunk_seconds = 300  # 5 minutes per chunk (configurable)
    chunks = []
    if duration and duration > max_chunk_seconds:
        # create time-based chunks
        num = int(duration // max_chunk_seconds) + 1
        for i in range(num):
            start = i * max_chunk_seconds
            out_chunk = os.path.join(tmp_dir, f"chunk_{i}.wav")
            cmd = [
                "ffmpeg", "-y", "-i", audio_wav,
                "-ss", str(start), "-t", str(max_chunk_seconds), out_chunk
            ]
            subprocess.check_call(cmd)
            chunks.append(out_chunk)
    else:
        chunks = [audio_wav]

    transcriptions = []
    for idx, c in enumerate(chunks):
        # use OpenAI whisper api: openai.Audio.transcribe
        with open(c, "rb") as fh:
            # field name depends on openai library version. This example uses openai.Audio.transcriptions
            res = openai.Audio.transcriptions.create(file=fh, model="whisper-1")
        text = res.get("text")
        transcriptions.append({"chunk": c, "text": text})

    # 3) Translate: we will translate each chunk using OpenAI completion
    translated_parts = []
    for t in transcriptions:
        txt = t["text"]
        # ask the model to translate to target_lang preserving sentence boundaries
        prompt = f"Translate the following text to {target_lang}. Keep punctuation.\n\n{txt}"
        completion = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a translator."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=4000
        )
        translated_text = completion["choices"][0]["message"]["content"].strip()
        translated_parts.append({"chunk": t["chunk"], "translated": translated_text})

    # 4) Synthesize TTS for each translated chunk
    tts_parts = []
    for i, part in enumerate(translated_parts):
        text = part["translated"]
        out_wav = os.path.join(tmp_dir, f"tts_{i}.wav")
        # Example using ElevenLabs TTS HTTP API (simple). You can replace with any TTS.
        if settings.ELEVEN_API_KEY:
            import requests
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.ELEVEN_VOICE}"
            headers = {
                "xi-api-key": settings.ELEVEN_API_KEY,
                "Content-Type": "application/json"
            }
            payload = {"text": text, "voice_settings": {"stability": 0.75, "similarity_boost": 0.75}}
            r = requests.post(url, json=payload, headers=headers)
            if r.status_code == 200:
                with open(out_wav, "wb") as fh:
                    fh.write(r.content)
            else:
                # fallback: generate silent audio of same length
                from pydub import AudioSegment
                silent = AudioSegment.silent(duration=1000)
                silent.export(out_wav, format="wav")
        else:
            # fallback: use gpt TTS via openai (if available) or create placeholder
            # We'll create placeholder silent 1-second audio to keep pipeline
            from pydub import AudioSegment
            silent = AudioSegment.silent(duration=1000)
            silent.export(out_wav, format="wav")
        tts_parts.append(out_wav)

    # 5) stitch tts_parts into final audio
    final_audio = os.path.join(settings.OUTPUT_DIR, f"{job_id}_translated.wav")
    concat_audios(tts_parts, final_audio)

    # 6) replace audio in original video
    output_video = os.path.join(settings.OUTPUT_DIR, f"{job_id}_translated.mp4")
    replace_audio_in_video(video_path, final_audio, output_video)

    # 7) return result
    return {"job_id": job_id, "output_video": output_video}