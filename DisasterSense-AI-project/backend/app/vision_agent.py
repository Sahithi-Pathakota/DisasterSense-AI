"""Optional CLIP image classification for research demonstrations only."""
from functools import lru_cache
from io import BytesIO
import base64
import re

MODEL_ID = "openai/clip-vit-base-patch32"
LABELS = ["a photo of flooding", "a photo of wildfire or smoke",
          "a photo of earthquake damage", "a photo of a storm or cyclone",
          "a photo of a landslide", "a normal scene without visible disaster damage"]


def decode_image(data_url: str) -> bytes:
    match = re.fullmatch(r"data:image/(?:jpeg|png|webp|gif);base64,([A-Za-z0-9+/=]+)", data_url)
    if not match:
        raise ValueError("Use a base64 JPG, PNG, WebP or GIF image.")
    try:
        raw = base64.b64decode(match.group(1), validate=True)
    except ValueError as exc:
        raise ValueError("Invalid image encoding.") from exc
    if not raw or len(raw) > 3 * 1024 * 1024:
        raise ValueError("Image must be at most 3 MB.")
    return raw


@lru_cache(maxsize=1)
def _classifier():
    from transformers import pipeline
    return pipeline("zero-shot-image-classification", model=MODEL_ID, device=-1)


def analyze_image(data_url: str) -> dict:
    from PIL import Image, UnidentifiedImageError
    raw = decode_image(data_url)
    try:
        with Image.open(BytesIO(raw)) as image:
            if image.width * image.height > 20_000_000:
                raise ValueError("Image exceeds the 20 megapixel limit.")
            image = image.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Image could not be decoded.") from exc
    predictions = _classifier()(image, candidate_labels=LABELS)
    return {"model": MODEL_ID, "method": "Zero-shot CLIP image classification",
            "predictions": [{"label": p["label"], "score": round(p["score"], 4)} for p in predictions],
            "note": "Relative label scores are not calibrated probabilities or verified damage assessments."}
