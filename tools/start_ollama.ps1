$ErrorActionPreference = "Stop"

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  Write-Output "ERROR: ollama no esta instalado o no esta en PATH."
  exit 1
}

$running = Get-Process -Name "ollama" -ErrorAction SilentlyContinue
if (-not $running) {
  Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Minimized
}

for ($i = 0; $i -lt 15; $i++) {
  try {
    $r = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:11434/api/tags" -TimeoutSec 4
    Write-Output "OLLAMA_STATUS=OK HTTP=$($r.StatusCode)"
    exit 0
  } catch {
    Start-Sleep -Seconds 2
  }
}

Write-Output "OLLAMA_STATUS=ERROR Timeout esperando a http://127.0.0.1:11434"
exit 1
