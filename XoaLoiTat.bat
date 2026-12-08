@echo off
rem Xoa cac loi tat CAD2GIS da tao boi TaoLoiTat.bat (khong xoa thu muc ung dung).
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "foreach ($t in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('SendTo'))) {" ^
  "  $p = Join-Path $t 'CAD2GIS.lnk'; if (Test-Path $p) { Remove-Item $p; Write-Host ('Da xoa: ' + $p) } }"
