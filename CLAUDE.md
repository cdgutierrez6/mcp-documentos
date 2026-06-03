# MCP Documentos Server — CLAUDE.md

## Descripción del Proyecto
Servidor MCP para extracción, estructuración y exportación de datos desde documentos PDF (facturas, contratos, formularios). Usa Claude API para OCR inteligente y extracción de campos. Exporta a Excel o JSON.

## Stack
| Capa | Tecnología |
|------|-----------|
| Protocolo | MCP (Model Context Protocol) — `mcp` Python SDK |
| Lenguaje | Python 3.10+ |
| Runtime | stdio_server |
| AI / OCR | Anthropic Claude API (vision + análisis de documentos) |
| PDF | PyMuPDF / pdfplumber (extracción de texto y tablas) |
| Export | openpyxl / pandas (Excel), json (stdlib) |
| Config | python-dotenv |

## Estructura
```
mcp-documentos/
├── server.py               # Entry point — registra tools MCP
├── tools/
│   └── pdf_extractor.py    # Extracción de facturas, contratos, batch
├── utils/
│   └── export.py           # invoices_to_excel, contracts_to_excel, to_json
├── requirements.txt
└── setup.bat
```

## Herramientas MCP disponibles
| Tool | Descripción |
|------|-------------|
| `extract_invoice` | Extrae datos de una factura PDF (número, fecha, total, emisor, receptor, items) |
| `extract_contract` | Extrae datos clave de un contrato PDF (partes, fechas, cláusulas, montos) |
| `batch_invoices` | Procesa una carpeta entera de facturas en batch |
| `export_to_excel` | Exporta los datos extraídos a Excel (.xlsx) |
| `export_to_json` | Exporta los datos extraídos a JSON |
| `summarize_document` | Resumen libre de cualquier documento PDF con IA |

## Flujo de uso típico
```
# Factura individual
extract_invoice("path/factura.pdf") → datos estructurados

# Batch de facturas
batch_invoices("path/carpeta/") → lista de facturas extraídas
export_to_excel(data) → facturas.xlsx

# Contrato
extract_contract("path/contrato.pdf") → campos clave
```

## Comandos
```bash
# Setup
setup.bat

# Instalar
pip install -r requirements.txt

# Correr
python server.py
```

## Variables de Entorno (.env)
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Convenciones
- Claude API se usa para entender el documento — no depender solo de regex
- PDFs escaneados (imagen) → usar Claude vision para extracción
- PDFs con texto seleccionable → extraer texto primero con PyMuPDF, luego Claude para estructurar
- Resultados → siempre como dict Python serializable a JSON
- Errores de extracción → retornar `{"error": "...", "raw_text": "..."}` para debugging

## GitHub
Repo: `cdgutierrez6/mcp-documentos` (crear si no existe)
Branch default: `main`

## Estado actual
v1.0 — funcional para facturas y contratos estándar.

## Reglas de trabajo
1. Nunca hardcodear paths de PDF — siempre como parámetro de la tool
2. Batch processing → manejar errores por archivo sin abortar el batch completo
3. Añadir `.gitignore` para `venv/`, `*.pdf`, `*.xlsx` de pruebas
