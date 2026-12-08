@echo off
setlocal
call "%~dp0qgis_env.bat" || exit /b 1
python -m app.cli %*
