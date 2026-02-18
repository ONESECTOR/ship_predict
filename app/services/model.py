import torch
from torchvision import models, transforms
from PIL import Image
import io
from pathlib import Path

from app.config import MODELS_DIR, CONFIDENCE_THRESHOLD

SHIP_INDEX_TO_RU = {
    403: "авианосец",
    437: "парусное судно",
    449: "лодочный сарай",
    460: "мол / волнолом",
    472: "каноэ",
    484: "катамаран / яхта",
    510: "контейнеровоз",
    536: "причал",
    554: "пожарный катер",
    576: "гондола",
    625: "спасательная шлюпка",
    628: "лайнер / круизное судно",
    693: "гребная лодка",
    694: "колёсный пароход",
    718: "причал",
    780: "шхуна",
    814: "катер / моторная лодка",
    833: "подводная лодка",
    871: "тримаран",
    913: "кораблекрушение",
    914: "ял",
}

SHIP_INDICES = set(SHIP_INDEX_TO_RU.keys())
IMAGE_MEAN = [0.485, 0.456, 0.406]
IMAGE_STD = [0.229, 0.224, 0.225]

_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=IMAGE_MEAN, std=IMAGE_STD),
])

_model = None


def _get_model():
    global _model
    if _model is None:
        _model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
        _model.eval()
    return _model


def predict(image_bytes: bytes) -> tuple[str, float]:
    model = _get_model()
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    x = _transform(img).unsqueeze(0)
    with torch.no_grad():
        logits = model(x)
    probs = torch.softmax(logits, dim=1).squeeze()
    top_probs, top_idxs = torch.topk(probs, min(5, probs.shape[0]))
    top_probs = top_probs.tolist()
    top_idxs = top_idxs.tolist()
    for prob, idx in zip(top_probs, top_idxs):
        if idx in SHIP_INDICES and prob >= CONFIDENCE_THRESHOLD:
            return SHIP_INDEX_TO_RU[idx], prob
    for prob, idx in zip(top_probs, top_idxs):
        if idx in SHIP_INDICES:
            return SHIP_INDEX_TO_RU[idx] + " (низкая уверенность)", prob
    prob_top = top_probs[0]
    if prob_top < 0.2:
        return (
            "корабль не распознан. Модель обучена на фотографиях — схематичные или векторные изображения часто не определяются. Загрузите фото реального судна.",
            prob_top,
        )
    return "корабль не распознан", prob_top
