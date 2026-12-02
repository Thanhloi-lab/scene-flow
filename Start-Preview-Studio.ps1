param(
  [int]$Port = 4173,
  [int]$PreviewPort = 3002
)
$ErrorActionPreference = 'Stop'
$url = "http://127.0.0.1:$Port"

try {
  $res = Invoke-WebRequest -UseBasicParsing -Uri "$url/api/health" -TimeoutSec 2
  if ($res.StatusCode -eq 200) {
    Start-Process $url
    exit 0
  }
} catch {}

$serverJs = Join-Path $PSScriptRoot 'preview-studio\server.mjs'
if (-not (Test-Path $serverJs)) { throw "Missing $serverJs" }

Start-Process -FilePath 'node' -ArgumentList @($serverJs, "--port=$Port", "--preview-port=$PreviewPort") -WorkingDirectory $PSScriptRoot
for ($i = 0; $i -lt 30; $i++) {
  Start-Sleep -Milliseconds 250
  try {
    $res = Invoke-WebRequest -UseBasicParsing -Uri "$url/api/health" -TimeoutSec 1
    if ($res.StatusCode -eq 200) {
      Start-Process $url
      exit 0
    }
  } catch {}
}
Start-Process $url
