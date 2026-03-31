import asyncio
import logging
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.models.receipt import ReceiptOcrResponse
from app.services.file_service import save_upload_to_temp_file
from app.services.image_preprocessing import load_image, preprocess_image, split_receipt_regions
from app.services.ocr_engine import run_best_effort_ocr
from app.services.qr_service import extract_qr_content
from app.services.receipt_parser import parse_receipt


logger = logging.getLogger(__name__)


def _process_receipt_bytes(*, image_bytes: bytes, expected_type: str) -> ReceiptOcrResponse:
    image = load_image(image_bytes)
    qr_content = extract_qr_content(image_bytes)
    processed_image = preprocess_image(image)
    regions = split_receipt_regions(processed_image)

    header_text = run_best_effort_ocr(regions["header"], "header", (4, 6))
    body_text = run_best_effort_ocr(regions["body"], "body", (6,))
    footer_text = run_best_effort_ocr(regions["footer"], "footer", (4, 6))

    response = parse_receipt(
        header_text=header_text,
        body_text=body_text,
        footer_text=footer_text,
        qr_content=qr_content,
        expected_type=expected_type,
    )

    if not response.tipo_comprobante:
        response.tipo_comprobante = expected_type

    return response


async def process_receipt_file(*, file: UploadFile, expected_type: str) -> ReceiptOcrResponse:
    temp_path: Path | None = None

    try:
        suffix = Path(file.filename or "receipt.png").suffix or ".png"
        temp_path = await save_upload_to_temp_file(file=file, suffix=suffix)
        image_bytes = temp_path.read_bytes()

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            None,
            lambda: _process_receipt_bytes(image_bytes=image_bytes, expected_type=expected_type),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error procesando comprobante %s", file.filename)
        raise HTTPException(status_code=500, detail="No se pudo procesar el comprobante") from exc
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)
