import io
import zipfile
import shutil
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime

from app.config import UPLOADS_DIR, DB_PATH, IMAGE_EXTENSIONS

DATA_DIR = DB_PATH.parent
DATA_DIR.mkdir(parents=True, exist_ok=True)


def _init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS uploads (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            path TEXT NOT NULL,
            file_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS processed (
            id TEXT PRIMARY KEY,
            upload_id TEXT NOT NULL,
            path TEXT NOT NULL,
            file_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (upload_id) REFERENCES uploads(id)
        )
    """)
    conn.commit()
    conn.close()


def _get_conn():
    _init_db()
    return sqlite3.connect(DB_PATH)


def save_upload(file_content: bytes, filename: str) -> dict:
    upload_id = str(uuid.uuid4())
    ext = Path(filename).suffix.lower()
    if ext == ".zip":
        return _extract_zip(file_content, upload_id, filename)
    if ext in IMAGE_EXTENSIONS:
        return _save_single(file_content, upload_id, filename)
    raise ValueError(f"Неподдерживаемый формат: {ext}")


def save_upload_files(files: list[tuple[str, bytes]]) -> dict:
    if not files:
        raise ValueError("Нет файлов")
    upload_id = str(uuid.uuid4())
    dest = UPLOADS_DIR / upload_id
    dest.mkdir(parents=True, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    count = 0
    for i, (filename, content) in enumerate(files):
        ext = Path(filename).suffix.lower()
        if ext not in IMAGE_EXTENSIONS:
            ext = ".jpg"
        name = f"image_{ts}_{i}{ext}"
        (dest / name).write_bytes(content)
        count += 1
    rel_path = str(Path("uploads") / upload_id)
    conn = _get_conn()
    conn.execute(
        "INSERT INTO uploads (id, name, path, file_count, created_at) VALUES (?, ?, ?, ?, ?)",
        (upload_id, "files", rel_path, count, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    return {"id": upload_id, "path": rel_path, "file_count": count}


def _extract_zip(content: bytes, upload_id: str, filename: str) -> dict:
    dest = UPLOADS_DIR / upload_id
    dest.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
        for name in zf.namelist():
            if zf.getinfo(name).is_dir:
                continue
            ext = Path(name).suffix.lower()
            if ext and ext not in IMAGE_EXTENSIONS:
                continue
            safe_name = Path(name).name or "image.jpg"
            zf.extract(name, dest)
            extracted_path = dest / name
            target = dest / safe_name
            if extracted_path != target:
                if target.exists():
                    target.unlink()
                try:
                    shutil.move(str(extracted_path), str(target))
                except shutil.Error:
                    pass
            count += 1
    for d in sorted(dest.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if d.is_dir() and d != dest:
            try:
                d.rmdir()
            except OSError:
                pass
    rel_path = str(Path("uploads") / upload_id)
    conn = _get_conn()
    conn.execute(
        "INSERT INTO uploads (id, name, path, file_count, created_at) VALUES (?, ?, ?, ?, ?)",
        (upload_id, filename, rel_path, count, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    return {"id": upload_id, "path": rel_path, "file_count": count}


def _save_single(content: bytes, upload_id: str, filename: str) -> dict:
    dest = UPLOADS_DIR / upload_id
    dest.mkdir(parents=True, exist_ok=True)
    safe = Path(filename).name or "image.jpg"
    (dest / safe).write_bytes(content)
    rel_path = str(Path("uploads") / upload_id)
    conn = _get_conn()
    conn.execute(
        "INSERT INTO uploads (id, name, path, file_count, created_at) VALUES (?, ?, ?, ?, ?)",
        (upload_id, filename, rel_path, 1, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    return {"id": upload_id, "path": rel_path, "file_count": 1}
