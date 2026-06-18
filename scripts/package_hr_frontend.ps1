param(
  [string]$BasePath = "/HR/"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$FrontendRoot = Join-Path $RepoRoot "app\frontend"
$DistRoot = Join-Path $FrontendRoot "dist"
$ArtifactsRoot = Join-Path $RepoRoot "artifacts"
$PackageRoot = Join-Path $ArtifactsRoot "teemails-HR"
$HrPackageRoot = Join-Path $PackageRoot "HR"
$ZipPath = Join-Path $ArtifactsRoot "teemails-HR.zip"

Write-Host "Packaging Meridian HRIS for $BasePath" -ForegroundColor Cyan

Push-Location $FrontendRoot
try {
  $env:VITE_BASE_PATH = $BasePath
  npm run build
}
finally {
  Pop-Location
}

$IndexPath = Join-Path $DistRoot "index.html"
if (!(Test-Path $IndexPath)) {
  throw "Build failed: dist\index.html was not created."
}

$indexHtml = Get-Content $IndexPath -Raw
$ExpectedBase = $BasePath
if (-not $ExpectedBase.EndsWith("/")) {
  $ExpectedBase = "$ExpectedBase/"
}

if ($indexHtml -notmatch [regex]::Escape($ExpectedBase)) {
  throw "Build verification failed: dist\index.html does not appear to reference $ExpectedBase assets."
}

if (Test-Path $PackageRoot) {
  Remove-Item $PackageRoot -Recurse -Force
}

New-Item -ItemType Directory -Force $HrPackageRoot | Out-Null
Copy-Item -Path (Join-Path $DistRoot "*") -Destination $HrPackageRoot -Recurse -Force

$StaticConfigLines = @(
  "{",
  "  ""navigationFallback"": {",
  "    ""rewrite"": ""/HR/index.html"",",
  "    ""exclude"": [",
  "      ""/HR/assets/*"",",
  "      ""/HR/favicon.svg"",",
  "      ""/HR/web.config""",
  "    ]",
  "  }",
  "}"
)

$StaticConfig = $StaticConfigLines -join [Environment]::NewLine
Set-Content -Path (Join-Path $PackageRoot "staticwebapp.config.json") -Value $StaticConfig -Encoding UTF8

if (Test-Path $ZipPath) {
  Remove-Item $ZipPath -Force
}

Compress-Archive -Path (Join-Path $PackageRoot "*") -DestinationPath $ZipPath -Force

Write-Host ""
Write-Host "Package created:" -ForegroundColor Green
Write-Host "  $PackageRoot"
Write-Host "  $ZipPath"
Write-Host ""
Write-Host "Deploy the HR folder to teemails.com/HR." -ForegroundColor Green
