# Phat hanh ban moi len GitHub (cac may dung CAD2GIS se thay ban moi o tab 4. Cap nhat).
# Truoc khi chay:  1) sua __version__ trong app\__init__.py   2) them muc "## <phien ban>" vao CHANGELOG.md
# Chay:  powershell -ExecutionPolicy Bypass -File packaging\release.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$git = "git"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { $git = "C:\Program Files\Git\cmd\git.exe" }

$ver = (Select-String -Path app\__init__.py -Pattern '__version__\s*=\s*"([^"]+)"').Matches[0].Groups[1].Value
$tag = "v$ver"
Write-Host "Phien ban: $ver"

# Noi dung thay doi = muc "## <ver>" trong CHANGELOG.md
$log = Get-Content CHANGELOG.md -Raw -Encoding UTF8
$m = [regex]::Match($log, "(?ms)^## $([regex]::Escape($ver))\s*\r?\n(.*?)(?=^## |\z)")
if (-not $m.Success) { throw "CHANGELOG.md chua co muc '## $ver'" }
$notes = Join-Path $env:TEMP "cad2gis_notes_$ver.md"
[IO.File]::WriteAllText($notes, $m.Groups[1].Value.Trim() + "`n`n**Cài đặt:** tải ``CAD2GIS_Setup_$ver.exe`` bên dưới. Máy đã cài CAD2GIS thì vào tab *4. Cập nhật*.", (New-Object Text.UTF8Encoding $false))

# PowerShell 5.1: chu stderr cua chuong trinh ngoai bi coi la loi khi "Stop" -> tu kiem tra ma thoat
$ErrorActionPreference = "Continue"
function Check($what) { if ($LASTEXITCODE -ne 0) { Write-Host "LOI: $what"; exit 1 } }

$tags = & gh release list --limit 200 --json tagName --jq ".[].tagName"
if ($tags -contains $tag) { Write-Host "Release $tag da ton tai. Hay tang so phien ban."; exit 1 }

cmd /c packaging\build.bat; Check "build"
& $git add -A
if (& $git status --porcelain) { & $git commit -q -m "CAD2GIS $ver"; Check "git commit" }
cmd /c "`"$git`" push -q origin main 2>&1"; Check "git push"
& gh release create $tag "dist\CAD2GIS_Setup_$ver.exe" "dist\CAD2GIS_${ver}_portable.zip" `
    --title "CAD2GIS $ver" --notes-file $notes --target main; Check "gh release create"
Write-Host "Da phat hanh $tag"
