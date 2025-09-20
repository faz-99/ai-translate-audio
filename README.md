# Audio Translate — Full Working Project

This is a complete, runnable project that takes a video link (YouTube or direct URL), extracts audio, transcribes it, translates the transcript into a target language, synthesizes translated audio, and re-muxes the translated audio back into the video.

## Quick Run (local, without Docker)

1. Install system deps: `sudo apt update && sudo apt install -y ffmpeg redis-server python3-venv`
2. Start Redis: `redis-server &`
3. Create venv: `python3 -m venv venv && source venv/bin/activate`
4. Install requirements: `pip install -r backend/app/requirements.txt`
5. Put your `.env` file in `backend/app/.env` (copy from `.env.example`)
6. Start the FastAPI server: `cd backend/app && uvicorn main:app --reload --host 0.0.0.0 --port 8000`
7. Start Celery worker in another terminal: `celery -A tasks.celery worker --loglevel=info` (run from `backend/app`)
8. Open `frontend/index.html` in a browser and submit a YouTube link

## Docker Run

1. Copy `.env.example` to `backend/.env` and fill in your API keys
2. Run: `cd backend && docker-compose up --build`
3. Open `frontend/index.html` in a browser

## Requirements

- OpenAI API key (for Whisper transcription and GPT translation)
- ElevenLabs API key (optional, for TTS - will use silent audio as fallback)
- ffmpeg installed on system
- Redis server

## How it works

1. User submits video URL and target language
2. System downloads video and extracts audio using yt-dlp
3. Audio is transcribed using OpenAI Whisper
4. Transcript is translated using OpenAI GPT
5. Translated text is converted to speech using ElevenLabs TTS
6. New audio is muxed back into original video
7. User gets download link for translated video