import os
from dotenv import load_dotenv
load_dotenv()

class Settings:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    ELEVEN_API_KEY = os.getenv("ELEVEN_API_KEY")
    ELEVEN_VOICE = os.getenv("ELEVEN_VOICE", "alloy")
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    OUTPUT_DIR = os.getenv("OUTPUT_DIR", "/tmp/output")
    TMP_DIR = os.getenv("TMP_DIR", "/tmp/tmp")
    BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")

settings = Settings()