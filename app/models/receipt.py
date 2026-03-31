from typing import Literal

from pydantic import BaseModel, Field


class ClientData(BaseModel):
    nombre: str | None = None
    documento: str | None = None


class ReceiptItem(BaseModel):
    cantidad: float | None = None
    descripcion: str
    precio_unitario: float | None = None
    total: float | None = None


class ReceiptTotals(BaseModel):
    gravada: float | None = None
    igv: float | None = None
    total: float | None = None
    monto_en_letras: str | None = None
    datos_adicionales: list[str] = Field(default_factory=list)


class ReceiptOcrResponse(BaseModel):
    tipo_comprobante: Literal["FACTURA", "BOLETA"] | str | None = None
    ruc_emisor: str | None = None
    razon_social: str | None = None
    serie: str | None = None
    numero: str | None = None
    fecha_emision: str | None = None
    cliente: ClientData = Field(default_factory=ClientData)
    items: list[ReceiptItem] = Field(default_factory=list)
    totales: ReceiptTotals = Field(default_factory=ReceiptTotals)
    qr: str | None = None
