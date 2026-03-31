import re

from app.models.receipt import ClientData, ReceiptItem, ReceiptOcrResponse, ReceiptTotals
from app.services.text_normalizer import normalize_amount, normalize_line, normalize_text


RECEIPT_NUMBER_PATTERN = re.compile(r"\b([FB][A-Z0-9]{2,4})\s*[-:]\s*(\d{1,8})\b")
DATE_PATTERN = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{2,4})\b")
RUC_PATTERN = re.compile(r"\b(10\d{9}|20\d{9})\b")
DOCUMENT_PATTERN = re.compile(r"\b(\d{8}|\d{11})\b")


def detect_receipt_type(header_text: str, expected_type: str | None) -> str | None:
    upper_text = header_text.upper()
    if "FACTURA" in upper_text:
        return "FACTURA"
    if "BOLETA" in upper_text:
        return "BOLETA"
    return expected_type


def extract_business_name(lines: list[str]) -> str | None:
    ignore_tokens = ("RUC", "FACTURA", "BOLETA", "FECHA", "SEÑOR", "SENOR")
    for line in lines[:6]:
        normalized = normalize_line(line)
        if len(normalized) < 5:
            continue
        if any(token in normalized.upper() for token in ignore_tokens):
            continue
        return normalized
    return None


def extract_series_and_number(header_text: str) -> tuple[str | None, str | None]:
    match = RECEIPT_NUMBER_PATTERN.search(header_text.upper())
    if match:
        return match.group(1), match.group(2)

    fallback_match = re.search(r"\b([FB]\d{3})[- ]?(\d{1,8})\b", header_text.upper())
    if fallback_match:
        return fallback_match.group(1), fallback_match.group(2)

    return None, None


def extract_client_data(header_text: str, body_text: str) -> ClientData:
    combined_text = f"{header_text}\n{body_text}"
    document_match = None
    document_patterns = [
        r"(?:DNI|DOC(?:UMENTO)?(?:\s+DE\s+IDENTIDAD)?)\s*[:\-]\s*(\d{8}|\d{11})",
        r"RUC\s+CLIENTE\s*[:\-]\s*(\d{11})",
        r"(?:CLIENTE|SEÑOR\(ES\)|SEÑOR|SENOR).{0,40}?(\d{8}|\d{11})",
    ]
    for pattern in document_patterns:
        document_match = re.search(pattern, combined_text, flags=re.IGNORECASE)
        if document_match:
            break

    client_name = None
    name_patterns = [
        r"(?:CLIENTE|SEÑOR\(ES\)|SEÑOR\(A\)|SEÑOR|SENOR)\s*[:\-]\s*(.+)",
        r"(?:RAZON SOCIAL|DENOMINACION)\s*[:\-]\s*(.+)",
    ]

    for pattern in name_patterns:
        match = re.search(pattern, combined_text, flags=re.IGNORECASE)
        if match:
            client_name = normalize_line(match.group(1))
            break

    return ClientData(
        nombre=client_name,
        documento=document_match.group(1) if document_match else None,
    )


def extract_totals(footer_text: str) -> ReceiptTotals:
    normalized_footer = normalize_text(footer_text)

    def find_amount(label_pattern: str) -> float | None:
        match = re.search(label_pattern, normalized_footer, flags=re.IGNORECASE)
        return normalize_amount(match.group(1)) if match else None

    gravada = find_amount(r"(?:TOTAL\s+VENTA\s+GRAVADA|OP\.?\s+GRAVADA|GRAVADA)\s*[:\-]?\s*([0-9., ]+)")
    igv = find_amount(r"\bIGV\b\s*[:\-]?\s*([0-9., ]+)")
    total = find_amount(r"(?:IMPORTE\s+TOTAL|TOTAL\s+A\s+PAGAR)\s*[:\-]?\s*([0-9., ]+)")
    if total is None:
        total_lines = []
        for raw_line in normalized_footer.splitlines():
            line = normalize_line(raw_line)
            if not line:
                continue
            upper_line = line.upper()
            if "GRAVADA" in upper_line or "SUBTOTAL" in upper_line:
                continue
            if "TOTAL" in upper_line:
                line_match = re.search(r"([0-9][0-9., ]*)$", line)
                amount = normalize_amount(line_match.group(1)) if line_match else None
                if amount is not None:
                    total_lines.append(amount)
        if total_lines:
            total = total_lines[-1]

    letras_match = re.search(r"(?:SON|IMPORTE\s+EN\s+LETRAS)\s*[:\-]?\s*(.+)", normalized_footer, flags=re.IGNORECASE)
    monto_en_letras = normalize_line(letras_match.group(1)) if letras_match else None

    additional_lines = []
    for raw_line in normalized_footer.splitlines():
        line = normalize_line(raw_line)
        if not line:
            continue
        if any(token in line.upper() for token in ["BCP", "BBVA", "INTERBANK", "CUENTA", "CCI", "BANCO"]):
            additional_lines.append(line)

    return ReceiptTotals(
        gravada=gravada,
        igv=igv,
        total=total,
        monto_en_letras=monto_en_letras,
        datos_adicionales=additional_lines,
    )


def is_probable_item_line(line: str) -> bool:
    normalized = normalize_line(line)
    if len(normalized) < 8:
        return False
    if normalized.upper().startswith(("TOTAL", "SUBTOTAL", "IGV", "SON ")):
        return False
    return len(re.findall(r"\d+[.,]?\d*", normalized)) >= 2


def parse_item_line(line: str) -> ReceiptItem | None:
    normalized = normalize_line(line)
    match = re.match(
        r"^(?P<qty>\d+(?:[.,]\d+)?)\s+(?P<desc>.+?)\s+(?P<unit>\d+(?:[.,]\d{1,2})?)\s+(?P<total>\d+(?:[.,]\d{1,2})?)$",
        normalized,
    )
    if match:
        return ReceiptItem(
            cantidad=normalize_amount(match.group("qty")),
            descripcion=normalize_line(match.group("desc")),
            precio_unitario=normalize_amount(match.group("unit")),
            total=normalize_amount(match.group("total")),
        )

    tokens = normalized.split()
    numeric_tokens = [token for token in tokens if normalize_amount(token) is not None]
    if len(numeric_tokens) < 2:
        return None

    quantity = normalize_amount(tokens[0])
    total = normalize_amount(numeric_tokens[-1])
    unit_price = normalize_amount(numeric_tokens[-2]) if len(numeric_tokens) >= 2 else None
    if quantity is None or total is None:
        return None

    description_tokens = tokens[1:]
    while description_tokens and normalize_amount(description_tokens[-1]) is not None:
        description_tokens.pop()

    description = normalize_line(" ".join(description_tokens))
    if not description:
        return None

    return ReceiptItem(
        cantidad=quantity,
        descripcion=description,
        precio_unitario=unit_price,
        total=total,
    )


def extract_items(body_text: str) -> list[ReceiptItem]:
    items: list[ReceiptItem] = []
    for raw_line in body_text.splitlines():
        if not is_probable_item_line(raw_line):
            continue
        item = parse_item_line(raw_line)
        if item:
            items.append(item)
    return items


def parse_receipt(
    *,
    header_text: str,
    body_text: str,
    footer_text: str,
    qr_content: str | None,
    expected_type: str | None,
) -> ReceiptOcrResponse:
    normalized_header = normalize_text(header_text)
    normalized_body = normalize_text(body_text)
    normalized_footer = normalize_text(footer_text)
    header_lines = [line for line in normalized_header.splitlines() if normalize_line(line)]

    receipt_type = detect_receipt_type(header_text=normalized_header, expected_type=expected_type)
    ruc_match = RUC_PATTERN.search(normalized_header)
    serie, numero = extract_series_and_number(normalized_header)
    date_match = DATE_PATTERN.search(normalized_header)

    return ReceiptOcrResponse(
        tipo_comprobante=receipt_type,
        ruc_emisor=ruc_match.group(1) if ruc_match else None,
        razon_social=extract_business_name(header_lines),
        serie=serie,
        numero=numero,
        fecha_emision=date_match.group(1) if date_match else None,
        cliente=extract_client_data(header_text=normalized_header, body_text=normalized_body),
        items=extract_items(normalized_body),
        totales=extract_totals(normalized_footer),
        qr=qr_content,
    )
