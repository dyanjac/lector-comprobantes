FROM jitesoft/tesseract-ocr:5-5.5.2

USER root

RUN apt-get update && apt-get install -y \
    python3 \
    python3-venv \
    tesseract-ocr-spa

ENV TESSDATA_PREFIX=/usr/share/tesseract-ocr/4.00/tessdata/

RUN python3 -m venv /venv
ENV PATH="/venv/bin:$PATH"

RUN pip install --no-cache-dir fastapi uvicorn python-multipart pillow aiofiles

WORKDIR /app

COPY . /app

EXPOSE 8000

ENTRYPOINT []

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]