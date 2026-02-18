from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api import inference, data
from app.config import BASE_DIR

app = FastAPI(title="Ship classification API", version="1.0")
app.include_router(inference.router)
app.include_router(data.router)

static_dir = BASE_DIR / "app" / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
def index():
    return FileResponse(static_dir / "index.html")


@app.get("/inference")
def inference_page():
    return FileResponse(static_dir / "inference.html")


@app.get("/data")
def data_page():
    return FileResponse(static_dir / "data.html")
