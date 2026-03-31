import asyncio

from fastapi import APIRouter, File, UploadFile

from app.models.receipt import ReceiptOcrResponse
from app.services.receipt_service import process_receipt_file
from app.services.simple_ocr_service import process_generic_file


router = APIRouter()


@router.get("/teseract-api")
async def teseract_api_root() -> dict[str, object]:
    return {
        "service": "teseract-api",
        "version": "2.0.0",
        "endpoints": [
            "/ocr",
            "/ocr/batch",
            "/ocr/factura",
            "/ocr/boleta",
        ],
    }


@router.post("/ocr")
async def ocr(file: UploadFile = File(...)) -> dict[str, str]:
    return await process_generic_file(file)


@router.post("/ocr/batch")
async def ocr_batch(files: list[UploadFile] = File(...)) -> dict[str, list[dict[str, str]]]:
    tasks = [process_generic_file(file) for file in files]
    results = await asyncio.gather(*tasks)
    return {"results": results}


@router.post("/ocr/factura", response_model=ReceiptOcrResponse)
async def ocr_factura(file: UploadFile = File(...)) -> ReceiptOcrResponse:
    return await process_receipt_file(file=file, expected_type="FACTURA")


@router.post("/ocr/boleta", response_model=ReceiptOcrResponse)
async def ocr_boleta(file: UploadFile = File(...)) -> ReceiptOcrResponse:
    return await process_receipt_file(file=file, expected_type="BOLETA")
