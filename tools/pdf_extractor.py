"""
Extracción de datos desde PDFs: facturas, contratos, formularios.
Usa pdfplumber para texto/tablas y Claude Vision para PDFs escaneados.
"""
import os
import base64
from pathlib import Path
import pdfplumber
import anthropic


def _claude():
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def extract_text_and_tables(pdf_path: str) -> dict:
    """
    Extrae texto y tablas de un PDF digital (no escaneado).

    Returns:
        Dict con 'text' (str), 'tables' (list de list), 'pages' (int)
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {pdf_path}")

    all_text = []
    all_tables = []

    with pdfplumber.open(path) as pdf:
        n_pages = len(pdf.pages)
        for page in pdf.pages:
            text = page.extract_text() or ""
            all_text.append(text)

            tables = page.extract_tables()
            for table in tables:
                if table:
                    all_tables.append(table)

    return {
        "pages": n_pages,
        "text": "\n\n".join(all_text),
        "tables": all_tables,
        "has_text": bool(any(all_text)),
        "table_count": len(all_tables),
    }


def extract_invoice_data(pdf_path: str) -> dict:
    """
    Extrae datos estructurados de una factura usando IA.
    Funciona tanto con PDFs digitales como escaneados.

    Returns:
        Dict con campos de la factura: número, fecha, vendedor, cliente,
        items, subtotal, impuestos, total.
    """
    # Primero intentar extracción de texto
    raw = extract_text_and_tables(pdf_path)
    text_content = raw["text"]

    # Si no hay texto (PDF escaneado), usar visión
    if not raw["has_text"] or len(text_content.strip()) < 50:
        return _extract_invoice_with_vision(pdf_path)

    prompt = f"""Analiza este texto de factura y extrae los datos en formato JSON estricto.

Texto de la factura:
{text_content[:4000]}

Devuelve EXACTAMENTE este JSON (sin markdown, sin texto extra):
{{
  "invoice_number": "número de factura o null",
  "date": "fecha en formato YYYY-MM-DD o null",
  "due_date": "fecha de vencimiento en YYYY-MM-DD o null",
  "vendor": {{
    "name": "nombre del emisor",
    "nit_ruc": "número de identificación fiscal",
    "address": "dirección",
    "email": "email",
    "phone": "teléfono"
  }},
  "client": {{
    "name": "nombre del receptor",
    "nit_ruc": "número de identificación fiscal",
    "address": "dirección"
  }},
  "items": [
    {{"description": "descripción", "quantity": 1, "unit_price": 0.0, "total": 0.0}}
  ],
  "subtotal": 0.0,
  "tax_rate": 0.0,
  "tax_amount": 0.0,
  "total": 0.0,
  "currency": "COP/USD/MXN/etc",
  "payment_method": "método de pago o null",
  "notes": "notas adicionales o null"
}}"""

    import json
    message = _claude().messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    try:
        result = json.loads(message.content[0].text.strip())
        result["_source"] = "text_extraction"
        result["_file"] = str(Path(pdf_path).name)
        return result
    except json.JSONDecodeError:
        return {"error": "No se pudo parsear la respuesta", "raw": message.content[0].text, "_file": str(Path(pdf_path).name)}


def _extract_invoice_with_vision(pdf_path: str) -> dict:
    """Extrae datos de factura escaneada usando Claude Vision."""
    import fitz  # PyMuPDF
    import json

    doc = fitz.open(pdf_path)
    page = doc[0]
    pix = page.get_pixmap(dpi=200)
    img_bytes = pix.tobytes("png")
    img_b64 = base64.standard_b64encode(img_bytes).decode()
    doc.close()

    prompt = """Analiza esta imagen de factura y extrae los datos en formato JSON estricto.
Devuelve EXACTAMENTE el mismo JSON schema que se te pediría para una factura de texto.
Sin markdown, sin texto extra, solo el JSON."""

    message = _claude().messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": img_b64}},
                {"type": "text", "text": prompt},
            ],
        }],
    )
    try:
        result = json.loads(message.content[0].text.strip())
        result["_source"] = "vision_ocr"
        result["_file"] = str(Path(pdf_path).name)
        return result
    except json.JSONDecodeError:
        return {"error": "OCR fallido", "raw": message.content[0].text[:500], "_file": str(Path(pdf_path).name)}


def extract_contract_data(pdf_path: str) -> dict:
    """
    Extrae datos clave de un contrato: partes, objeto, fechas, valor, cláusulas importantes.
    """
    raw = extract_text_and_tables(pdf_path)
    text = raw["text"][:6000]  # Primeras 6000 chars

    prompt = f"""Analiza este contrato y extrae la información clave en JSON.

Texto del contrato:
{text}

Devuelve EXACTAMENTE este JSON:
{{
  "contract_type": "tipo de contrato (arrendamiento, servicios, laboral, etc.)",
  "parties": [
    {{"role": "contratante/contratista/arrendador/etc", "name": "nombre", "id": "identificación"}}
  ],
  "object": "objeto o propósito del contrato en 1-2 frases",
  "start_date": "YYYY-MM-DD o null",
  "end_date": "YYYY-MM-DD o null",
  "duration": "duración en texto (ej: 12 meses)",
  "value": {{"amount": 0.0, "currency": "COP/USD", "frequency": "mensual/anual/único"}},
  "key_clauses": ["cláusula importante 1", "cláusula importante 2"],
  "obligations_party_a": ["obligación 1", "obligación 2"],
  "obligations_party_b": ["obligación 1", "obligación 2"],
  "termination_conditions": "condiciones de terminación",
  "jurisdiction": "jurisdicción o ley aplicable",
  "signed": true
}}"""

    import json
    message = _claude().messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    try:
        result = json.loads(message.content[0].text.strip())
        result["_file"] = str(Path(pdf_path).name)
        return result
    except json.JSONDecodeError:
        return {"error": "No se pudo parsear", "raw": message.content[0].text[:300]}


def batch_extract_invoices(folder_path: str) -> list[dict]:
    """
    Procesa todos los PDFs en una carpeta como facturas.

    Args:
        folder_path: Ruta a la carpeta con los PDFs

    Returns:
        Lista de dicts con los datos de cada factura
    """
    folder = Path(folder_path)
    if not folder.exists():
        raise FileNotFoundError(f"Carpeta no encontrada: {folder_path}")

    pdfs = list(folder.glob("*.pdf")) + list(folder.glob("*.PDF"))
    results = []

    for pdf in pdfs:
        try:
            data = extract_invoice_data(str(pdf))
            results.append(data)
        except Exception as e:
            results.append({"_file": pdf.name, "error": str(e)})

    return results
