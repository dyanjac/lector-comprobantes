import logging
import subprocess
from io import BytesIO

from fastapi import HTTPException
from PIL import Image


logger = logging.getLogger(__name__)
OCR_LANGUAGE = "spa+eng"


def image_to_png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def run_tesseract_bytes(image_bytes: bytes, psm: int = 6, language: str = OCR_LANGUAGE) -> str:
    command = [
        "tesseract",
        "stdin",
        "stdout",
        "-l",
        language,
        "--psm",
        str(psm),
    ]

    try:
        completed_process = subprocess.run(
            command,
            input=image_bytes,
            capture_output=True,
            check=True,
        )
        return completed_process.stdout.decode("utf-8", errors="ignore")
    except FileNotFoundError as exc:
        logger.exception("No se encontro el binario de tesseract")
        raise HTTPException(status_code=500, detail="Tesseract no esta disponible") from exc
    except subprocess.CalledProcessError as exc:
        logger.exception("Fallo la ejecucion de Tesseract: %s", exc.stderr.decode("utf-8", errors="ignore"))
        raise HTTPException(status_code=500, detail="Error ejecutando OCR") from exc


def score_ocr_text(text: str, region: str) -> int:
    normalized_text = " ".join(text.upper().split())
    score = len(normalized_text)

    if region == "header":
        header_tokens = ["RUC", "FACTURA", "BOLETA", "FECHA", "F001", "B001"]
        score += sum(20 for token in header_tokens if token in normalized_text)
    elif region == "footer":
        footer_tokens = ["IGV", "TOTAL", "SON", "GRAVADA"]
        score += sum(20 for token in footer_tokens if token in normalized_text)

    return score


def run_best_effort_ocr(image: Image.Image, region: str, psm_candidates: tuple[int, ...]) -> str:
    image_bytes = image_to_png_bytes(image)
    best_text = ""
    best_score = -1

    for psm in psm_candidates:
        text = run_tesseract_bytes(image_bytes=image_bytes, psm=psm)
        score = score_ocr_text(text=text, region=region)
        if score > best_score:
            best_text = text
            best_score = score

    return best_text
