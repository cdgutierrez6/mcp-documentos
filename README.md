# MCP Documentos — AI-powered PDF extraction server

![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Model_Context_Protocol-000000?style=flat-square&logo=anthropic&logoColor=white)
![Claude API](https://img.shields.io/badge/Claude_Haiku_4.5-CC785C?style=flat-square&logo=anthropic&logoColor=white)
![pdfplumber](https://img.shields.io/badge/pdfplumber-1A5276?style=flat-square&logo=adobeacrobatreader&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-EE3124?style=flat-square&logo=adobe&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![openpyxl](https://img.shields.io/badge/openpyxl-217346?style=flat-square&logo=microsoftexcel&logoColor=white)

> **MCP server** — extracts, structures and exports data from PDF documents (invoices, contracts, reports) using Claude for intelligent field extraction and vision OCR, then exports to Excel or JSON. Runs over stdio for any MCP client such as Claude Desktop.

---

<details open>
<summary><h2>🇺🇸 English</h2></summary>

### Architecture

```mermaid
flowchart LR
    subgraph Client["MCP Client"]
        CD["Claude Desktop / MCP host"]
    end

    subgraph Server["mcp-documentos (stdio)"]
        S["server.py<br/>tool registry + session cache"]
        subgraph Tools["tools/"]
            PE["pdf_extractor.py<br/>invoice / contract / batch"]
        end
        subgraph Utils["utils/"]
            EX["export.py<br/>Excel + JSON"]
        end
    end

    subgraph External["External"]
        API["Claude API<br/>claude-haiku-4-5"]
    end

    subgraph IO["Files"]
        PDF["PDF input"]
        OUT["~/Documents/MCP-Outputs/mcp-documentos/<br/>.xlsx / .json"]
    end

    CD -- "JSON-RPC over stdio" --> S
    S --> PE
    S --> EX
    PDF --> PE
    PE -- "text (pdfplumber) / page image (PyMuPDF)" --> API
    API -- "structured JSON" --> PE
    EX --> OUT
```

### Features

- **Invoice extraction** — pulls structured fields from an invoice PDF: number, dates, vendor, client, line items, subtotal, tax and total. Returns strict JSON.
- **Contract extraction** — pulls key contract data: type, parties, object, start/end dates, economic value, key clauses, obligations, termination conditions and jurisdiction.
- **Dual extraction path** — digital PDFs are read as text/tables with `pdfplumber`; scanned PDFs (no selectable text) are rendered to an image with `PyMuPDF` and read by Claude vision OCR automatically.
- **Batch processing** — process an entire folder of invoice PDFs, accumulating results in the session and skipping per-file failures without aborting the whole batch.
- **Free-form summaries** — summarize any PDF (reports, proposals, manuals) with a configurable focus and length.
- **Excel export** — write accumulated invoices or contracts to a formatted `.xlsx` (styled headers, auto-fit columns) via `pandas` + `openpyxl`.
- **JSON export** — dump the accumulated session data to a UTF-8 JSON file.
- **Session tools** — inspect how many documents are cached (`session_status`) and reset the cache (`clear_session`).

### Quick Start

```bash
# 1. Clone
git clone https://github.com/cdgutierrez6/mcp-documentos.git
cd mcp-documentos

# 2. Create a virtual environment and install dependencies
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate
pip install -r requirements.txt

# (Windows shortcut) the same steps are wrapped in:
# setup.bat

# 3. Configure your API key
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# 4. Run the server (stdio)
python server.py
```

Connect it from an MCP client. For **Claude Desktop**, add this to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "documentos": {
      "command": "python",
      "args": ["C:\\path\\to\\mcp-documentos\\server.py"],
      "env": {
        "ANTHROPIC_API_KEY": "sk-ant-..."
      }
    }
  }
}
```

> Note: scanned-PDF OCR runs through Claude vision. Tesseract (referenced in `setup.bat`) is optional and only needed if you extend the server with a local OCR path.

### Project Structure

```
mcp-documentos/
├── server.py               # Entry point — registers MCP tools, dispatches calls, holds session cache
├── tools/
│   └── pdf_extractor.py     # extract_invoice_data, extract_contract_data, batch, text+tables, vision OCR
├── utils/
│   └── export.py            # invoices_to_excel, contracts_to_excel, to_json (outputs to ~/Documents/MCP-Outputs/mcp-documentos)
├── requirements.txt         # mcp, pdfplumber, PyMuPDF, pandas, openpyxl, anthropic, python-dotenv, ...
├── setup.bat                # Windows venv + install helper
├── .env.example             # ANTHROPIC_API_KEY template
└── openspec/                # OpenSpec configuration
```

### API Reference (MCP Tools)

| Tool | Description |
|------|-------------|
| `extract_invoice` | Extract structured data from an invoice PDF (number, date, vendor, client, items, subtotal, tax, total). Works with digital and scanned invoices. |
| `extract_contract` | Extract key data from a contract PDF (type, parties, object, dates, economic value, key clauses). |
| `batch_invoices` | Process every PDF in a folder as an invoice, accumulating results in the session. |
| `summarize_document` | Free-form AI summary of any PDF, with configurable `focus` and `max_length` (`corto`/`medio`/`detallado`). |
| `export_to_excel` | Export the session's `invoices` or `contracts` to a formatted `.xlsx`. |
| `export_to_json` | Export the session's `invoices`, `contracts` or `other` to a JSON file. |
| `session_status` | Report how many documents are currently cached in the session. |
| `clear_session` | Clear all cached session data. |

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `ANTHROPIC_API_KEY` | Claude API key used for field extraction, vision OCR and summaries | Yes |

### Tech Stack

- **MCP (Model Context Protocol)** — server framework and stdio transport (`mcp` Python SDK).
- **Python 3.10+** with `asyncio` — async tool server.
- **Anthropic Claude API** (`claude-haiku-4-5`) — structured field extraction, vision OCR and summarization.
- **pdfplumber** — text and table extraction from digital PDFs.
- **PyMuPDF (fitz)** — renders scanned pages to images for the vision path.
- **pandas + openpyxl** — formatted Excel export.
- **python-dotenv** — loads `ANTHROPIC_API_KEY` from `.env`.

### Author

**Cristian Daniel Gutiérrez S.** — Solutions Architect | Full-Stack Engineer

[LinkedIn](https://www.linkedin.com/in/cristian-daniel-guti%C3%A9rrez-segura) · [Portfolio](https://portafolio-frontend-wheat.vercel.app) · [cdgutierrez6@gmail.com](mailto:cdgutierrez6@gmail.com)

</details>

---

<details>
<summary><h2>🇨🇴 Español</h2></summary>

### Arquitectura

```mermaid
flowchart LR
    subgraph Client["Cliente MCP"]
        CD["Claude Desktop / host MCP"]
    end

    subgraph Server["mcp-documentos (stdio)"]
        S["server.py<br/>registro de tools + caché de sesión"]
        subgraph Tools["tools/"]
            PE["pdf_extractor.py<br/>factura / contrato / batch"]
        end
        subgraph Utils["utils/"]
            EX["export.py<br/>Excel + JSON"]
        end
    end

    subgraph External["Externo"]
        API["Claude API<br/>claude-haiku-4-5"]
    end

    subgraph IO["Archivos"]
        PDF["PDF de entrada"]
        OUT["~/Documents/MCP-Outputs/mcp-documentos/<br/>.xlsx / .json"]
    end

    CD -- "JSON-RPC sobre stdio" --> S
    S --> PE
    S --> EX
    PDF --> PE
    PE -- "texto (pdfplumber) / imagen de página (PyMuPDF)" --> API
    API -- "JSON estructurado" --> PE
    EX --> OUT
```

### Características

- **Extracción de facturas** — obtiene campos estructurados de una factura PDF: número, fechas, emisor, cliente, ítems, subtotal, impuestos y total. Devuelve JSON estricto.
- **Extracción de contratos** — obtiene datos clave del contrato: tipo, partes, objeto, fechas de inicio/fin, valor económico, cláusulas importantes, obligaciones, condiciones de terminación y jurisdicción.
- **Doble ruta de extracción** — los PDFs digitales se leen como texto/tablas con `pdfplumber`; los PDFs escaneados (sin texto seleccionable) se renderizan a imagen con `PyMuPDF` y se leen con Claude vision (OCR) de forma automática.
- **Procesamiento por lotes** — procesa una carpeta completa de facturas PDF, acumulando resultados en la sesión y saltando fallos por archivo sin abortar todo el lote.
- **Resúmenes libres** — resume cualquier PDF (reportes, propuestas, manuales) con enfoque y longitud configurables.
- **Exportación a Excel** — escribe las facturas o contratos acumulados en un `.xlsx` con formato (encabezados con estilo, ancho de columna automático) vía `pandas` + `openpyxl`.
- **Exportación a JSON** — vuelca los datos de sesión acumulados a un archivo JSON UTF-8.
- **Herramientas de sesión** — consulta cuántos documentos hay en caché (`session_status`) y reinicia la caché (`clear_session`).

### Inicio Rápido

```bash
# 1. Clonar
git clone https://github.com/cdgutierrez6/mcp-documentos.git
cd mcp-documentos

# 2. Crear entorno virtual e instalar dependencias
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate
pip install -r requirements.txt

# (Atajo Windows) los mismos pasos están en:
# setup.bat

# 3. Configurar la API key
cp .env.example .env
# edita .env y define ANTHROPIC_API_KEY=sk-ant-...

# 4. Ejecutar el servidor (stdio)
python server.py
```

Conéctalo desde un cliente MCP. Para **Claude Desktop**, agrega esto a `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "documentos": {
      "command": "python",
      "args": ["C:\\ruta\\a\\mcp-documentos\\server.py"],
      "env": {
        "ANTHROPIC_API_KEY": "sk-ant-..."
      }
    }
  }
}
```

> Nota: el OCR de PDFs escaneados corre a través de Claude vision. Tesseract (referenciado en `setup.bat`) es opcional y solo se necesita si extiendes el servidor con una ruta de OCR local.

### Estructura del Proyecto

```
mcp-documentos/
├── server.py               # Entry point — registra tools MCP, despacha llamadas, mantiene la caché de sesión
├── tools/
│   └── pdf_extractor.py     # extract_invoice_data, extract_contract_data, batch, texto+tablas, OCR por visión
├── utils/
│   └── export.py            # invoices_to_excel, contracts_to_excel, to_json (salidas a ~/Documents/MCP-Outputs/mcp-documentos)
├── requirements.txt         # mcp, pdfplumber, PyMuPDF, pandas, openpyxl, anthropic, python-dotenv, ...
├── setup.bat                # Helper de venv + instalación para Windows
├── .env.example             # Plantilla de ANTHROPIC_API_KEY
└── openspec/                # Configuración de OpenSpec
```

### Referencia de API (Tools MCP)

| Tool | Descripción |
|------|-------------|
| `extract_invoice` | Extrae datos estructurados de una factura PDF (número, fecha, emisor, cliente, ítems, subtotal, impuestos, total). Funciona con facturas digitales y escaneadas. |
| `extract_contract` | Extrae datos clave de un contrato PDF (tipo, partes, objeto, fechas, valor económico, cláusulas importantes). |
| `batch_invoices` | Procesa todos los PDFs de una carpeta como facturas, acumulando resultados en la sesión. |
| `summarize_document` | Resumen libre con IA de cualquier PDF, con `focus` y `max_length` configurables (`corto`/`medio`/`detallado`). |
| `export_to_excel` | Exporta las `invoices` o `contracts` de la sesión a un `.xlsx` con formato. |
| `export_to_json` | Exporta las `invoices`, `contracts` u `other` de la sesión a un archivo JSON. |
| `session_status` | Reporta cuántos documentos hay actualmente en caché de sesión. |
| `clear_session` | Limpia todos los datos de sesión en caché. |

### Variables de Entorno

| Variable | Descripción | Requerida |
|----------|-------------|-----------|
| `ANTHROPIC_API_KEY` | API key de Claude usada para extracción de campos, OCR por visión y resúmenes | Sí |

### Tecnologías

- **MCP (Model Context Protocol)** — framework del servidor y transporte stdio (SDK `mcp` de Python).
- **Python 3.10+** con `asyncio` — servidor de tools asíncrono.
- **Anthropic Claude API** (`claude-haiku-4-5`) — extracción estructurada de campos, OCR por visión y resúmenes.
- **pdfplumber** — extracción de texto y tablas de PDFs digitales.
- **PyMuPDF (fitz)** — renderiza páginas escaneadas a imágenes para la ruta de visión.
- **pandas + openpyxl** — exportación a Excel con formato.
- **python-dotenv** — carga `ANTHROPIC_API_KEY` desde `.env`.

### Autor

**Cristian Daniel Gutiérrez S.** — Arquitecto de Soluciones | Ingeniero Full-Stack

[LinkedIn](https://www.linkedin.com/in/cristian-daniel-guti%C3%A9rrez-segura) · [Portafolio](https://portafolio-frontend-wheat.vercel.app) · [cdgutierrez6@gmail.com](mailto:cdgutierrez6@gmail.com)

</details>
