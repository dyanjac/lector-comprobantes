from fastapi import FastAPI

from app.api.routes.ocr import router as ocr_router
from app.core.logging_config import configure_logging


configure_logging()

app = FastAPI(
    title="Tesseract API",
    description="OCR generico y especializado para comprobantes electronicos.",
    version="2.0.0",
)
app.include_router(ocr_router)
