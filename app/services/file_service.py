from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import HTTPException, UploadFile


ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "image/bmp",
    "application/octet-stream",
}


async def save_upload_to_temp_file(file: UploadFile, suffix: str = ".bin") -> Path:
    if not file.filename:
        raise HTTPException(status_code=400, detail="El archivo debe tener nombre")

    if file.content_type and file.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Tipo de archivo no soportado")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="El archivo esta vacio")

    with NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        temp_file.write(content)
        return Path(temp_file.name)
