@echo off
title Penguin Logistics - no cierres esta ventana mientras uses la app
cd /d "%~dp0"
rem Si Penguin Logistics ya está abierta, solo abre el navegador y termina (evita el error de puerto ocupado).
powershell -NoProfile -Command "try{if((Invoke-WebRequest http://localhost:8501/_stcore/health -UseBasicParsing -TimeoutSec 2).Content -eq 'ok'){exit 0}}catch{};exit 1"
if %errorlevel%==0 (start "" http://localhost:8501 & exit /b)
echo.
echo   Iniciando Penguin Logistics... el navegador se abrira solo en unos segundos.
echo   Para apagar la app, cierra esta ventana.
echo.
rem Abre el navegador cuando el servidor ya responde (en segundo plano).
start "" /min powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 60;$i++){try{if((Invoke-WebRequest http://localhost:8501/_stcore/health -UseBasicParsing -TimeoutSec 2).Content -eq 'ok'){Start-Process http://localhost:8501;break}}catch{};Start-Sleep 1}"
rem headless=true evita que Streamlit pida un correo y se quede esperando.
".venv\Scripts\python.exe" -m streamlit run ui\streamlit_app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false
echo.
echo   Penguin Logistics se detuvo. Revisa el mensaje de arriba.
pause
