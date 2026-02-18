from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from app.services.model import predict

router = APIRouter(prefix="/api", tags=["inference"])


@router.post("/predict")
async def predict_single(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "Ожидается изображение")
    body = await file.read()
    if not body:
        raise HTTPException(400, "Пустой файл")
    try:
        label, confidence = predict(body)
        return {"class": label, "confidence": round(confidence, 4), "filename": file.filename}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/predict/batch")
async def predict_batch(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(400, "Нет файлов")
    results = []
    for f in files:
        if not f.content_type or not f.content_type.startswith("image/"):
            results.append({"filename": f.filename, "error": "не изображение"})
            continue
        body = await f.read()
        if not body:
            results.append({"filename": f.filename, "error": "пустой файл"})
            continue
        try:
            label, confidence = predict(body)
            results.append({"filename": f.filename, "class": label, "confidence": round(confidence, 4)})
        except Exception as e:
            results.append({"filename": f.filename, "error": str(e)})
    return {"results": results}
