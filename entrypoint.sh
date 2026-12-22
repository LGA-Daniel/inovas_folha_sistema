#!/bin/sh
set -e

mkdir -p /app/exports

echo "Inicializando schema e dados iniciais no PostgreSQL..."
python -c "from database import init_db; init_db()"

echo "Iniciando Sistema Folha & Prestação de Contas INOVAS PE (Streamlit) na porta ${STREAMLIT_SERVER_PORT:-8501}..."
exec streamlit run streamlit_app.py \
    --server.address="${STREAMLIT_SERVER_ADDRESS:-0.0.0.0}" \
    --server.port="${STREAMLIT_SERVER_PORT:-8501}" \
    --server.headless=true \
    --browser.gatherUsageStats=false
