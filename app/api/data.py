from fastapi import APIRouter, File, UploadFile, HTTPException, Form

from app.services import loader, preprocessing

router = APIRouter(prefix="/api/data", tags=["data"])


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(None), files: list[UploadFile] = File(None)):
    if files and len(files) > 0:
        file_list = []
        for f in files:
            body = await f.read()
            file_list.append((f.filename or "image.jpg", body))
        try:
            out = loader.save_upload_files(file_list)
            return out
        except ValueError as e:
            raise HTTPException(400, str(e))
    if file:
        content = await file.read()
        try:
            out = loader.save_upload(content, file.filename or "archive.zip")
            return out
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
