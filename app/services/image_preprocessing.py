from io import BytesIO

from PIL import Image, ImageFilter, ImageOps


def load_image(image_bytes: bytes) -> Image.Image:
    image = Image.open(BytesIO(image_bytes))
    return image.convert("RGB")


def preprocess_image(image: Image.Image) -> Image.Image:
    processed_image = image.convert("L")
    processed_image = ImageOps.autocontrast(processed_image)

    width, height = processed_image.size
    shortest_side = min(width, height)
    if shortest_side < 1200:
        scale = max(2, int(1200 / max(shortest_side, 1)))
        processed_image = processed_image.resize(
            (width * scale, height * scale),
            Image.Resampling.LANCZOS,
        )

    processed_image = processed_image.filter(ImageFilter.MedianFilter(size=3))
    processed_image = processed_image.filter(ImageFilter.SHARPEN)
    processed_image = processed_image.filter(ImageFilter.UnsharpMask(radius=1.5, percent=180, threshold=3))
    return processed_image.point(lambda pixel: 255 if pixel > 170 else 0)


def split_receipt_regions(image: Image.Image) -> dict[str, Image.Image]:
    width, height = image.size
    header_limit = int(height * 0.28)
    footer_start = int(height * 0.78)

    return {
        "header": image.crop((0, 0, width, header_limit)),
        "body": image.crop((0, header_limit, width, footer_start)),
        "footer": image.crop((0, footer_start, width, height)),
    }
