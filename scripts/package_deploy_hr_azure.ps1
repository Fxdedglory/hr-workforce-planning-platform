param(
  [switch]$Deploy,
  [string]$ResourceGroup = "rg-teemails-portfolio-dev-wcus",
  [string]$WebApp = "app-teemails-hr-dev"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$FrontendRoot = Join-Path $RepoRoot "app\frontend"
$ServerSource = Join-Path $RepoRoot "app\server\server.js"

$PackageRoot = Join-Path $RepoRoot "artifacts\azure-hr-appservice-events"
$AppRoot = Join-Path $PackageRoot "package"
$ZipPath = Join-Path $PackageRoot "hr-appservice-events.zip"
$HrStaticSource = Join-Path $RepoRoot "artifacts\teemails-HR\HR"

if (!(Test-Path $ServerSource)) {
  throw "Missing source server: $ServerSource"
}

Write-Host "Building HR frontend..." -ForegroundColor Cyan

Push-Location $FrontendRoot
try {
  npm run build
}
finally {
  Pop-Location
}

Write-Host "Packaging static HR frontend..." -ForegroundColor Cyan
powershell -ExecutionPolicy Bypass -File (Join-Path $RepoRoot "scripts\package_hr_frontend.ps1")

if (!(Test-Path (Join-Path $HrStaticSource "index.html"))) {
  throw "Missing packaged HR static app: $HrStaticSource\index.html"
}

Remove-Item $AppRoot -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $AppRoot | Out-Null
New-Item -ItemType Directory -Force (Join-Path $AppRoot "HR") | Out-Null

Copy-Item -Path (Join-Path $HrStaticSource "*") -Destination (Join-Path $AppRoot "HR") -Recurse -Force
Remove-Item (Join-Path $AppRoot "HR\web.config") -Force -ErrorAction SilentlyContinue

Copy-Item $ServerSource (Join-Path $AppRoot "server.js") -Force

@"
{
  "name": "teemails-hr-azure-app",
  "version": "1.2.0",
  "private": true,
  "type": "commonjs",
  "scripts": {
    "start": "node server.js"
  }
}
"@ | Set-Content (Join-Path $AppRoot "package.json") -Encoding UTF8

$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (!(Test-Path $PythonExe)) {
  $PythonExe = "python"
}

$ZipScript = Join-Path $PackageRoot "create_posix_zip.py"

@"
from pathlib import Path
import zipfile
import sys

root = Path(r"$AppRoot")
zip_path = Path(r"$ZipPath")

if zip_path.exists():
    zip_path.unlink()

with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for file_path in root.rglob("*"):
        if file_path.is_file():
            arcname = file_path.relative_to(root).as_posix()
            zf.write(file_path, arcname)

with zipfile.ZipFile(zip_path, "r") as zf:
    names = zf.namelist()

bad = [name for name in names if "\\" in name]
if bad:
    print("Bad ZIP entries:")
    print("\\n".join(bad))
    sys.exit(1)

required = ["server.js", "package.json", "HR/index.html"]
missing = [item for item in required if item not in names]

if missing:
    print("Missing required entries:")
    print("\\n".join(missing))
    sys.exit(1)

(zip_path.parent / "zip_entries.txt").write_text("\\n".join(names), encoding="utf-8")
print(f"Created {zip_path}")
"@ | Set-Content $ZipScript -Encoding UTF8

& $PythonExe $ZipScript

if ($LASTEXITCODE -ne 0) {
  throw "POSIX ZIP creation failed."
}

Write-Host "Package ready:" -ForegroundColor Green
Write-Host "  $ZipPath"

if (!$Deploy) {
  Write-Host ""
  Write-Host "Package-only mode complete. To deploy, run with -Deploy." -ForegroundColor Yellow
  exit 0
}

Write-Host ""
Write-Host "Deploying HR Azure App Service..." -ForegroundColor Cyan

az webapp deploy `
  --resource-group $ResourceGroup `
  --name $WebApp `
  --src-path $ZipPath `
  --type zip `
  --clean true `
  --restart true

Start-Sleep -Seconds 25

$hostName = az webapp show `
  --resource-group $ResourceGroup `
  --name $WebApp `
  --query defaultHostName `
  -o tsv

$urls = @(
  "https://$hostName/HR/",
  "https://$hostName/HR/workers",
  "https://$hostName/HR/payroll",
  "https://$hostName/HR/administration",
  "https://$hostName/api/hr/health",
  "https://$hostName/api/hr/events/recent?limit=5"
)

foreach ($url in $urls) {
  try {
    $response = Invoke-WebRequest -Uri $url -UseBasicParsing -MaximumRedirection 5

    [PSCustomObject]@{
      Url = $url
      Status = $response.StatusCode
      Meridian = $response.Content -match "Meridian HRIS"
      Ok = $response.Content -match '"ok"'
      Events = $response.Content -match '"events"'
      OldHR = $response.Content -match "HR Workforce Planning Platform"
    }
  }
  catch {
    [PSCustomObject]@{
      Url = $url
      Status = "ERROR"
      Meridian = $false
      Ok = $false
      Events = $false
      OldHR = $false
      Error = $_.Exception.Message
    }
  }
}
