import logging
from io import BytesIO

from PIL import Image


logger = logging.getLogger(__name__)

try:
    from pyzbar.pyzbar import decode as decode_qr
except Exception:
    decode_qr = None


def extract_qr_content(image_bytes: bytes) -> str | None:
    if decode_qr is None:
        logger.info("pyzbar no esta disponible; se omite deteccion QR")
        return None

    image = Image.open(BytesIO(image_bytes))
    decoded_items = decode_qr(image)
    if not decoded_items:
        return None

    first_item = decoded_items[0]
    return first_item.data.decode("utf-8", errors="ignore").strip() or None
