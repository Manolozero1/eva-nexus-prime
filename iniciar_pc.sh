#!/bin/bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$ROOT/.venv"

echo "================================================"
echo "   EVA-NEXUS PC - Iniciando..."
echo "================================================"

if [ ! -f "$ROOT/.env" ]; then
    cp "$ROOT/.env.example" "$ROOT/.env"
    echo "[AVISO] Se creó .env desde la plantilla. Por favor edítalo."
fi

if [ ! -d "$VENV" ]; then
    echo "[INFO] Creando entorno virtual..."
    python3 -m venv "$VENV"
fi

source "$VENV/bin/activate"
echo "[INFO] Instalando/Actualizando dependencias..."
pip install -r "$ROOT/requirements.txt" -q

echo "[INFO] Arrancando EVA..."
python3 "$ROOT/main.py"
