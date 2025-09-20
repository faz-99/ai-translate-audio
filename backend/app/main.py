from fastapi import FastAPI, BackgroundTasks, File, UploadFile, Form
from pydantic import BaseModel
from .tasks import process_video_translate
from .config import settings
import os
from fastapi.responses import FileResponse, JSONResponse

app = FastAPI(title="Audio Translate API")

class SubmitRequest(BaseModel):
    url: str
    target_lang: str = "en"


@app.post("/submit")
async def submit_job(req: SubmitRequest):
    # enqueue job
    task = process_video_translate.delay(req.url, req.target_lang)
    return {"task_id": task.id, "status": "queued"}


@app.get("/status/{task_id}")
def status(task_id: str):
    res = process_video_translate.AsyncResult(task_id)
    return {"id": task_id, "state": res.state, "result": res.result}


@app.get("/download/{filename}")
def download(filename: str):
    path = os.path.join(settings.OUTPUT_DIR, filename)
    if not os.path.exists(path):
        return JSONResponse(status_code=404, content={"error": "not found"})
    return FileResponse(path, media_type="video/mp4", filename=filename)