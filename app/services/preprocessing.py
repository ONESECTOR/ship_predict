import sqlite3
import uuid
from pathlib import Path
from datetime import datetime
from PIL import Image

from app.config import UPLOADS_DIR, PROCESSED_DIR, DB_PATH, IMAGE_EXTENSIONS, PREPROCESS_SIZE

IMAGE_MEAN = [0.485 * 255, 0.456 * 255, 0.406 * 255]
IMAGE_STD = [0.229 * 255, 0.224 * 255, 0.225 * 255]


def _get_conn():
    return sqlite3.connect(DB_PATH)


def process_upload(upload_id: str) -> dict:
    upload_path = UPLOADS_DIR / upload_id
    if not upload_path.is_dir():
        raise FileNotFoundError(f"Загрузка {upload_id} не найдена")
    conn = _get_conn()
    row = conn.execute("SELECT id, path, file_count FROM uploads WHERE id = ?", (upload_id,)).fetchone()
    conn.close()
    if not row:
        raise FileNotFoundError(f"Запись о загрузке {upload_id} не найдена")
    process_id = str(uuid.uuid4())
    out_dir = PROCESSED_DIR / process_id
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for p in upload_path.iterdir():
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        try:
            img = Image.open(p).convert("RGB")
            img = img.resize(PREPROCESS_SIZE, Image.Resampling.LANCZOS)
            out_path = out_dir / f"{p.stem}_processed{p.suffix}"
            img.save(out_path, quality=85)
            count += 1
        except Exception:
            continue
    rel_path = str(Path("processed") / process_id)
    conn = _get_conn()
    conn.execute(
        "INSERT INTO processed (id, upload_id, path, file_count, created_at) VALUES (?, ?, ?, ?, ?)",
        (process_id, upload_id, rel_path, count, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    return {"id": process_id, "upload_id": upload_id, "path": rel_path, "file_count": count}


def list_uploads():
    conn = _get_conn()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS uploads (id TEXT PRIMARY KEY, name TEXT, path TEXT, file_count INTEGER, created_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS processed (id TEXT PRIMARY KEY, upload_id TEXT, path TEXT, file_count INTEGER, created_at TEXT)"
    )
    rows = conn.execute(
        "SELECT id, name, path, file_count, created_at FROM uploads ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "path": r[2], "file_count": r[3], "created_at": r[4]} for r in rows]


def list_processed():
    conn = _get_conn()
    conn.execute("CREATE TABLE IF NOT EXISTS uploads (id TEXT PRIMARY KEY, name TEXT, path TEXT, file_count INTEGER, created_at TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS processed (id TEXT PRIMARY KEY, upload_id TEXT, path TEXT, file_count INTEGER, created_at TEXT)")
    rows = conn.execute(
        "SELECT id, upload_id, path, file_count, created_at FROM processed ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [{"id": r[0], "upload_id": r[1], "path": r[2], "file_count": r[3], "created_at": r[4]} for r in rows]
