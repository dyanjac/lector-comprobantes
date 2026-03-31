import asyncio
import logging
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.services.file_service import save_upload_to_temp_file
from app.services.ocr_engine import run_tesseract_bytes


logger = logging.getLogger(__name__)


def _run_generic_ocr(image_bytes: bytes) -> str:
    return run_tesseract_bytes(image_bytes=image_bytes, psm=6, language="eng")


async def process_generic_file(file: UploadFile) -> dict[str, str]:
    temp_path: Path | None = None

    try:
        suffix = Path(file.filename or "image.png").suffix or ".png"
        temp_path = await save_upload_to_temp_file(file=file, suffix=suffix)
        image_bytes = temp_path.read_bytes()

        loop = asyncio.get_running_loop()
        text = await loop.run_in_executor(None, lambda: _run_generic_ocr(image_bytes))
        return {
            "filename": file.filename or temp_path.name,
            "text": text,
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error en OCR generico para %s", file.filename)
        raise HTTPException(status_code=500, detail="No se pudo procesar el archivo") from exc
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)
