from pathlib import Path

from fastapi import APIRouter, File, UploadFile, HTTPException, Form

from app.services import loader, preprocessing

router = APIRouter(prefix="/api/data", tags=["data"])


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(None), files: list[UploadFile] = File(None)):
    if file:
        content = await file.read()
        import zipfile
        import io
        try:
            with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
                file_list = []
                for name in zf.namelist():
                    if name.endswith("/"):
                        continue
                    file_list.append((Path(name).name or "image.jpg", zf.read(name)))
                if file_list:
                    out = loader.save_upload_files(file_list)
                    return out
                out = loader.save_upload(content, file.filename or "archive.zip")
                out["_debug"] = "zip opened but file_list empty"
                return out
        except zipfile.BadZipFile as e:
            out = loader.save_upload(content, file.filename or "archive.zip")
            out["_debug"] = f"BadZipFile: {e}"
            return out
        except Exception as e:
            out = loader.save_upload(content, file.filename or "archive.zip")
            out["_debug"] = f"zip error: {type(e).__name__}: {e}"
            return out
    if files and len(files) > 0:
        file_list = []
        for f in files:
            body = await f.read()
            file_list.append((f.filename or "image.jpg", body))
        try:
            return loader.save_upload_files(file_list)
        except ValueError as e:
            raise HTTPException(400, str(e))
    raise HTTPException(400, "Передайте file (архив) или files (список изображений)")


@router.post("/process")
async def process_dataset(upload_id: str = Form(...)):
    try:
        return preprocessing.process_upload(upload_id)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))


@router.get("/uploads")
def list_uploads():
    return preprocessing.list_uploads()


@router.get("/processed")
def list_processed():
    return preprocessing.list_processed()
