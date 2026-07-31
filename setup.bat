@echo off
echo ============================================
echo   MCP Documentos - Setup automatico
echo ============================================
python -m venv venv
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
echo.
echo NOTA: Para PDFs escaneados necesitas Tesseract OCR.
echo Descargalo desde: https://github.com/UB-Mannheim/tesseract/wiki
echo.
echo Setup completado! Agrega tu ANTHROPIC_API_KEY al archivo .env
pause
