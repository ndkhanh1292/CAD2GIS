@echo off
setlocal
call "%~dp0qgis_env.bat"
if errorlevel 1 exit /b 2
cd /d "%~dp0"
python -c "import PyQt5, osgeo.gdal" 2>nul
if errorlevel 1 exit /b 3
start "CAD2GIS" pythonw -m app.launcher %*
exit /b 0
