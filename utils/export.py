"""
Exportación de datos extraídos a Excel y CSV.
"""
import json
from datetime import datetime
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

_DOCS = Path.home() / "Documents" / "MCP-Outputs" / "mcp-documentos"


def _output_path(filename: str) -> Path:
    today = datetime.now().strftime("%Y-%m-%d")
    folder = _DOCS / today
    folder.mkdir(parents=True, exist_ok=True)
    return folder / filename


def invoices_to_excel(invoices: list[dict], filename: str = None) -> str:
    """
    Exporta lista de facturas extraídas a Excel con formato.
    Cada factura en una fila con sus campos principales.
    """
    if not invoices:
        raise ValueError("No hay facturas para exportar")

    rows = []
    for inv in invoices:
        vendor = inv.get("vendor") or {}
        client = inv.get("client") or {}
        rows.append({
            "Archivo": inv.get("_file", ""),
            "N° Factura": inv.get("invoice_number", ""),
            "Fecha": inv.get("date", ""),
            "Vencimiento": inv.get("due_date", ""),
            "Emisor": vendor.get("name", "") if isinstance(vendor, dict) else str(vendor),
            "NIT Emisor": vendor.get("nit_ruc", "") if isinstance(vendor, dict) else "",
            "Cliente": client.get("name", "") if isinstance(client, dict) else str(client),
            "NIT Cliente": client.get("nit_ruc", "") if isinstance(client, dict) else "",
            "Subtotal": inv.get("subtotal", 0),
            "IVA": inv.get("tax_amount", 0),
            "Total": inv.get("total", 0),
            "Moneda": inv.get("currency", ""),
            "Método Pago": inv.get("payment_method", ""),
            "Fuente": inv.get("_source", ""),
        })

    df = pd.DataFrame(rows)
    fname = filename or f"facturas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    if not fname.endswith(".xlsx"):
        fname += ".xlsx"
    path = _output_path(fname)

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Facturas")
        ws = writer.sheets["Facturas"]

        # Formato encabezado
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", start_color="1F3864")
            cell.alignment = Alignment(horizontal="center")

        # Autofit columnas
        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 3, 45)

    return str(path)


def contracts_to_excel(contracts: list[dict], filename: str = None) -> str:
    """Exporta resumen de contratos extraídos a Excel."""
    rows = []
    for c in contracts:
        value = c.get("value") or {}
        rows.append({
            "Archivo": c.get("_file", ""),
            "Tipo": c.get("contract_type", ""),
            "Objeto": c.get("object", "")[:100],
            "Partes": "; ".join(p.get("name", "") for p in (c.get("parties") or [])),
            "Inicio": c.get("start_date", ""),
            "Fin": c.get("end_date", ""),
            "Duración": c.get("duration", ""),
            "Valor": value.get("amount", 0) if isinstance(value, dict) else 0,
            "Moneda": value.get("currency", "") if isinstance(value, dict) else "",
            "Frecuencia": value.get("frequency", "") if isinstance(value, dict) else "",
            "Jurisdicción": c.get("jurisdiction", ""),
            "Firmado": "Sí" if c.get("signed") else "No",
        })

    fname = filename or f"contratos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    if not fname.endswith(".xlsx"):
        fname += ".xlsx"
    path = _output_path(fname)

    df = pd.DataFrame(rows)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Contratos")
        ws = writer.sheets["Contratos"]
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", start_color="375623")
            cell.alignment = Alignment(horizontal="center")
        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 3, 50)

    return str(path)


def to_json(data: list[dict], filename: str = None) -> str:
    fname = filename or f"documentos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    if not fname.endswith(".json"):
        fname += ".json"
    path = _output_path(fname)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    return str(path)
