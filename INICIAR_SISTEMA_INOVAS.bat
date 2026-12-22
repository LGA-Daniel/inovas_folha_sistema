@echo off
title INOVAS PE - Sistema Offline de Folha e Prestacao de Contas
echo ========================================================================
echo   INOVAS PE - Instituto de Inovacao e Assistencia em Saude de Pernambuco
echo   Iniciando Servidor Local Offline (http://127.0.0.1:5050)...
echo ========================================================================
cd /d "%~dp0"
python -m pip install -r requirements.txt --quiet
python app.py
pause
