"""
MCP Documentos Server — v1.0
Extrae, estructura y exporta datos desde PDFs (facturas, contratos, formularios).

Herramientas:
  - extract_invoice     : Extrae datos de una factura PDF
  - extract_contract    : Extrae datos clave de un contrato PDF
  - batch_invoices      : Procesa una carpeta entera de facturas
  - export_to_excel     : Exporta los datos extraídos a Excel
  - export_to_json      : Exporta los datos extraídos a JSON
  - summarize_document  : Resumen libre de cualquier documento PDF
"""
import os
import json
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

load_dotenv()

from tools.pdf_extractor import (
    extract_invoice_data, extract_contract_data,
    batch_extract_invoices, extract_text_and_tables,
)
from utils.export import invoices_to_excel, contracts_to_excel, to_json

import anthropic

app = Server("mcp-documentos")

# Caché de sesión
_session_data: dict = {"invoices": [], "contracts": [], "other": []}


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="extract_invoice",
            description=(
                "Extrae datos estructurados de una factura PDF: número, fecha, "
                "emisor, cliente, items, subtotal, impuestos y total. "
                "Funciona con facturas digitales y escaneadas."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Ruta completa al archivo PDF de la factura"},
                },
                "required": ["file_path"],
            },
        ),
        types.Tool(
            name="extract_contract",
            description=(
                "Extrae datos clave de un contrato PDF: tipo, partes, objeto, "
                "fechas, valor económico y cláusulas importantes."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Ruta completa al archivo PDF del contrato"},
                },
                "required": ["file_path"],
            },
        ),
        types.Tool(
            name="batch_invoices",
            description=(
                "Procesa todos los PDFs en una carpeta como facturas. "
                "Extrae los datos de cada una y los acumula en sesión."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "folder_path": {"type": "string", "description": "Ruta a la carpeta con los PDFs"},
                },
                "required": ["folder_path"],
            },
        ),
        types.Tool(
            name="summarize_document",
            description=(
                "Genera un resumen libre de cualquier documento PDF: "
                "reportes, propuestas, manuales, presentaciones, etc."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Ruta al PDF"},
                    "focus": {
                        "type": "string",
                        "description": "Qué aspectos priorizar en el resumen (ej: 'fechas y compromisos', 'cifras financieras')",
                        "default": "puntos principales",
                    },
                    "max_length": {"type": "string", "enum": ["corto", "medio", "detallado"], "default": "medio"},
                },
                "required": ["file_path"],
            },
        ),
        types.Tool(
            name="export_to_excel",
            description="Exporta los datos acumulados en sesión a un archivo Excel.",
            inputSchema={
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["invoices", "contracts"], "default": "invoices"},
                    "filename": {"type": "string", "description": "Nombre del archivo (sin extensión). Opcional."},
                },
                "required": [],
            },
        ),
        types.Tool(
            name="export_to_json",
            description="Exporta los datos acumulados en sesión a JSON.",
            inputSchema={
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["invoices", "contracts", "other"], "default": "invoices"},
                    "filename": {"type": "string"},
                },
                "required": [],
            },
        ),
        types.Tool(
            name="session_status",
            description="Muestra cuántos documentos hay procesados en sesión.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="clear_session",
            description="Limpia los datos de sesión.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    global _session_data

    # ── extract_invoice ─────────────────────────────────────────────────
    if name == "extract_invoice":
        try:
            data = extract_invoice_data(arguments["file_path"])
            _session_data["invoices"].append(data)
            return [types.TextContent(type="text", text=(
                f"✅ Factura extraída: {data.get('_file', '')}\n\n"
                + json.dumps(data, ensure_ascii=False, indent=2, default=str)
            ))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error: {e}")]

    # ── extract_contract ────────────────────────────────────────────────
    elif name == "extract_contract":
        try:
            data = extract_contract_data(arguments["file_path"])
            _session_data["contracts"].append(data)
            return [types.TextContent(type="text", text=(
                f"✅ Contrato extraído: {data.get('_file', '')}\n\n"
                + json.dumps(data, ensure_ascii=False, indent=2, default=str)
            ))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error: {e}")]

    # ── batch_invoices ──────────────────────────────────────────────────
    elif name == "batch_invoices":
        try:
            results = batch_extract_invoices(arguments["folder_path"])
            ok = [r for r in results if "error" not in r]
            err = [r for r in results if "error" in r]
            _session_data["invoices"].extend(ok)
            return [types.TextContent(type="text", text=(
                f"✅ Procesadas {len(ok)}/{len(results)} facturas.\n"
                f"{'❌ Errores en: ' + ', '.join(e.get('_file','') for e in err) if err else ''}\n\n"
                f"Total en sesión: {len(_session_data['invoices'])} facturas\n\n"
                f"Vista previa primera factura:\n"
                + json.dumps(ok[0] if ok else {}, ensure_ascii=False, indent=2, default=str)
            ))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error: {e}")]

    # ── summarize_document ──────────────────────────────────────────────
    elif name == "summarize_document":
        try:
            raw = extract_text_and_tables(arguments["file_path"])
            text = raw["text"][:5000]
            focus = arguments.get("focus", "puntos principales")
            length_map = {"corto": "3-5 puntos clave", "medio": "1 párrafo por sección", "detallado": "resumen exhaustivo"}
            length = length_map.get(arguments.get("max_length", "medio"), "1 párrafo por sección")

            client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
            message = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=800,
                messages=[{"role": "user", "content": (
                    f"Resume este documento enfocándote en: {focus}\n"
                    f"Nivel de detalle: {length}\n\n"
                    f"Documento:\n{text}"
                )}],
            )
            fname = Path(arguments["file_path"]).name
            summary = message.content[0].text.strip()
            _session_data["other"].append({"_file": fname, "summary": summary})
            return [types.TextContent(type="text", text=f"📄 Resumen de {fname}:\n\n{summary}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error: {e}")]

    # ── export_to_excel ─────────────────────────────────────────────────
    elif name == "export_to_excel":
        doc_type = arguments.get("type", "invoices")
        data = _session_data.get(doc_type, [])
        if not data:
            return [types.TextContent(type="text", text=f"⚠️ No hay {doc_type} en sesión.")]
        try:
            if doc_type == "invoices":
                path = invoices_to_excel(data, arguments.get("filename"))
            else:
                path = contracts_to_excel(data, arguments.get("filename"))
            return [types.TextContent(type="text", text=f"✅ Excel generado: {path}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error: {e}")]

    # ── export_to_json ──────────────────────────────────────────────────
    elif name == "export_to_json":
        doc_type = arguments.get("type", "invoices")
        data = _session_data.get(doc_type, [])
        if not data:
            return [types.TextContent(type="text", text=f"⚠️ No hay {doc_type} en sesión.")]
        try:
            path = to_json(data, arguments.get("filename"))
            return [types.TextContent(type="text", text=f"✅ JSON generado: {path}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error: {e}")]

    # ── session_status ──────────────────────────────────────────────────
    elif name == "session_status":
        inv = len(_session_data["invoices"])
        con = len(_session_data["contracts"])
        oth = len(_session_data["other"])
        if not (inv + con + oth):
            return [types.TextContent(type="text", text="📭 Sesión vacía.")]
        return [types.TextContent(type="text", text=(
            f"📊 Documentos en sesión:\n"
            f"  🧾 Facturas: {inv}\n"
            f"  📋 Contratos: {con}\n"
            f"  📄 Otros: {oth}"
        ))]

    # ── clear_session ───────────────────────────────────────────────────
    elif name == "clear_session":
        _session_data = {"invoices": [], "contracts": [], "other": []}
        return [types.TextContent(type="text", text="🗑️ Sesión limpiada.")]

    return [types.TextContent(type="text", text=f"❌ Herramienta desconocida: {name}")]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
