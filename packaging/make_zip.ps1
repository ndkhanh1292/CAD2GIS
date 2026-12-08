# Tao ban portable (giai nen la dung): dist\CAD2GIS_<ver>_portable.zip
param([string]$Version = "1.0.0")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$stage = Join-Path $env:TEMP "cad2gis_zip_$Version"
$dst = Join-Path $stage "CAD2GIS"
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force $dst | Out-Null

$items = @("app", "rules", "sample\mau_dia_hinh.dxf", "tools", "CAD2GIS.bat", "CAD2GIS.vbs",
           "cad2gis_cli.bat", "qgis_env.bat", "TaoLoiTat.bat", "XoaLoiTat.bat", "README.md")
foreach ($i in $items) {
    $src = Join-Path $root $i
    $to = Join-Path $dst $i
    New-Item -ItemType Directory -Force (Split-Path -Parent $to) | Out-Null
    Copy-Item -Recurse -Force $src $to
}
Get-ChildItem $dst -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Copy-Item (Join-Path $dst "README.md") (Join-Path $dst "HuongDan.txt")

$zip = Join-Path $root "dist\CAD2GIS_${Version}_portable.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path $dst -DestinationPath $zip
Remove-Item -Recurse -Force $stage
Write-Host "Da tao $zip"
