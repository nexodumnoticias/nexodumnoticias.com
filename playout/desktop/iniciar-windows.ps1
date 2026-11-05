$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Write-Host "`n=== NEXODUM TV - Servidor de emision 24/7 ===`n"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  Write-Host "Falta Docker Desktop. Se abre la pagina de descarga: instalalo, abrilo y volve a ejecutar este archivo."
  Start-Process "https://www.docker.com/products/docker-desktop/"
  exit 1
}
docker info *> $null
if ($LASTEXITCODE -ne 0) { Write-Host "Abri Docker Desktop, espera a que diga 'Engine running' y volve a ejecutar."; exit 1 }

$envText = (Get-Content .env -Raw) -replace "`r", ""
if ($envText -notmatch "(?m)^OUTPUT_URL=rtmps://\S+") {
  $sec = Read-Host "Pega la CLAVE DE TRANSMISION de YouTube Studio (no se muestra al escribir)" -AsSecureString
  $key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)).Trim()
  if ($key -notmatch "^[\w-]{8,}$") { Write-Host "La clave no parece valida. Volve a ejecutar."; exit 1 }
  $envText = $envText -replace "(?m)^OUTPUT_URL=.*$", "OUTPUT_URL=rtmps://a.rtmps.youtube.com:443/live2/$key"
}
if ($envText -notmatch "(?m)^OBS_PASSWORD=\S{12,}") {
  $pw = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 20 | ForEach-Object { [char]$_ })
  $envText = $envText -replace "(?m)^OBS_PASSWORD=.*$", "OBS_PASSWORD=$pw"
}
[IO.File]::WriteAllText("$PSScriptRoot\.env", $envText)

$pw = ([regex]::Match($envText, "(?m)^OBS_PASSWORD=(\S+)")).Groups[1].Value
$hash = [Convert]::ToBase64String([Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::UTF8.GetBytes($pw)))
[IO.File]::WriteAllText("$PSScriptRoot\mediamtx.yml", (Get-Content mediamtx.yml.template -Raw).Replace("__OBS_PASSWORD_SHA256__", $hash))

# No se modifican politicas del equipo: solo se avisa si la computadora puede suspenderse
Write-Host "Recorda: durante la emision la computadora no debe suspenderse ni apagarse."

docker compose up -d --build
if ($LASTEXITCODE -ne 0) { Write-Host "No se pudo iniciar. Envia una captura de esta ventana."; exit 1 }

Write-Host "`nLISTO: NEXODUM TV esta emitiendo hacia YouTube Live."
Write-Host "Mira el estado en el panel: NEXODUM TV > Emision 24/7."
Write-Host "`nPara directos desde OBS (en esta computadora):"
Write-Host "  Servidor: rtmp://127.0.0.1:1935/live"
Write-Host "  Clave:    studio?user=obs&pass=$pw"
Write-Host "`nDeja Docker Desktop configurado para iniciar con Windows (Settings > General)."
