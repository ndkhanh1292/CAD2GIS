@echo off
rem Dong goi CAD2GIS: tao dist\CAD2GIS_Setup_<ver>.exe (Inno Setup 6) va dist\CAD2GIS_<ver>_portable.zip
setlocal
cd /d "%~dp0.."
for /f "tokens=2 delims==" %%V in ('findstr /b "__version__" app\__init__.py') do set "VER=%%~V"
set "VER=%VER: =%"
set "VER=%VER:"=%"
echo Phien ban: %VER%
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo Khong tim thay Inno Setup 6 & exit /b 1)
for /d /r %%D in (__pycache__) do if exist "%%D" rd /s /q "%%D"
if not exist dist mkdir dist
"%ISCC%" /Qp /DAppVersion=%VER% packaging\CAD2GIS.iss || exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -File packaging\make_zip.ps1 -Version %VER% || exit /b 1
echo.
echo Xong. Ket qua trong thu muc dist\
dir /b dist
