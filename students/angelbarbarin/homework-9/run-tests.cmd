@echo off
REM Lanzador: verificacion rapida (smoke) y, si pasa, la ejecucion completa de las pruebas.
cd /d "%~dp0"
echo === Verificacion rapida (smoke) ===
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run-all.ps1" -Smoke
if errorlevel 1 (
  echo.
  echo La verificacion rapida fallo. Revisa results\smoke\run-console.log
  pause
  exit /b 1
)
echo.
echo === Ejecucion completa (~20 min) ===
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run-all.ps1"
echo.
echo Terminado. Puedes cerrar esta ventana.
pause
