@echo off
rem Nap moi truong Python + GDAL + Qt5 cua QGIS 3.x (QGIS 4.x dung Qt6, khong co PyQt5).
rem Thu tu tim: bien CAD2GIS_QGIS -> file qgis_path.txt -> C:\Program Files\QGIS 3* (ban moi nhat) -> OSGeo4W
set "QGIS_ROOT="
if defined CAD2GIS_QGIS call :try "%CAD2GIS_QGIS%"
if not defined QGIS_ROOT if exist "%~dp0qgis_path.txt" (
  for /f "usebackq delims=" %%P in ("%~dp0qgis_path.txt") do if not defined QGIS_ROOT call :try "%%~P"
)
if not defined QGIS_ROOT (
  for /f "delims=" %%D in ('dir /b /ad /on "%ProgramFiles%\QGIS*" 2^>nul') do call :try "%ProgramFiles%\%%D" keep_last
)
if not defined QGIS_ROOT call :try "C:\OSGeo4W"
if not defined QGIS_ROOT call :try "C:\OSGeo4W64"
if not defined QGIS_ROOT (
  echo Khong tim thay QGIS 3.x co PyQt5. Hay cai QGIS 3.44 LTR ^(qgis.org^) hoac ghi duong dan thu muc QGIS vao qgis_path.txt
  exit /b 2
)
call "%QGIS_ROOT%\bin\o4w_env.bat"
if exist "%QGIS_ROOT%\apps\qt5\plugins" set "QT_PLUGIN_PATH=%QGIS_ROOT%\apps\qt5\plugins"
if exist "%QGIS_ROOT%\apps\Qt5\bin" set "PATH=%QGIS_ROOT%\apps\Qt5\bin;%PATH%"
set "PYTHONPATH=%~dp0;%PYTHONPATH%"
set "PYTHONIOENCODING=utf-8"
exit /b 0

:try
rem %1 = thu muc QGIS; hop le neu co bin\o4w_env.bat va apps\Python*\Lib\site-packages\PyQt5
if not exist "%~1\bin\o4w_env.bat" exit /b 0
for /f "delims=" %%Y in ('dir /b /ad "%~1\apps\Python3*" 2^>nul') do (
  if exist "%~1\apps\%%Y\Lib\site-packages\PyQt5\__init__.py" set "QGIS_ROOT=%~1"
)
exit /b 0
