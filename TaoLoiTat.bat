@echo off
rem Tao loi tat CAD2GIS tren Desktop, Start Menu va menu chuot phai "Send to".
rem Chay lai file nay neu di chuyen thu muc ung dung.
setlocal
set "APPDIR=%~dp0"
set "APPDIR=%APPDIR:~0,-1%"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell;" ^
  "$targets = @([Environment]::GetFolderPath('Desktop'), (Join-Path ([Environment]::GetFolderPath('Programs')) ''), [Environment]::GetFolderPath('SendTo'));" ^
  "foreach ($t in $targets) {" ^
  "  $lnk = $ws.CreateShortcut((Join-Path $t 'CAD2GIS.lnk'));" ^
  "  $lnk.TargetPath = \"$env:WINDIR\System32\wscript.exe\";" ^
  "  $lnk.Arguments = '\"%APPDIR%\CAD2GIS.vbs\"';" ^
  "  $lnk.WorkingDirectory = '%APPDIR%';" ^
  "  $lnk.IconLocation = '%APPDIR%\app\icon.ico,0';" ^
  "  $lnk.Description = 'Chuyen ban ve DWG/DXF sang MapInfo TAB va MicroStation DGN';" ^
  "  $lnk.Save(); Write-Host ('Da tao: ' + $lnk.FullName) }"
endlocal
