# NEXODUM TV - Comprobacion de compatibilidad (SOLO LECTURA: no instala ni modifica nada)
$ErrorActionPreference = "SilentlyContinue"
Set-Location $PSScriptRoot
$out = New-Object System.Collections.Generic.List[string]
$fails = 0; $warns = 0
function R($estado, $item, $detalle) {
  $script:out.Add(("[{0}] {1}: {2}" -f $estado, $item, $detalle))
  if ($estado -eq "FALLA") { $script:fails++ } elseif ($estado -eq "AVISO") { $script:warns++ }
}

$os = Get-CimInstance Win32_OperatingSystem
$build = [int]$os.BuildNumber
if ($os.OSArchitecture -match "64" -and $build -ge 19044) { R "OK" "Windows" "$($os.Caption) (compilacion $build, 64 bits)" }
else { R "FALLA" "Windows" "$($os.Caption) compilacion $build - se necesita Windows 10 22H2 / 11 de 64 bits" }

$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$cores = (Get-CimInstance Win32_Processor | Measure-Object NumberOfCores -Sum).Sum
if ($cores -ge 4) { R "OK" "Procesador" "$($cpu.Name.Trim()) - $cores nucleos" }
elseif ($cores -ge 2) { R "AVISO" "Procesador" "$($cpu.Name.Trim()) - $cores nucleos (justo; cerrar otros programas)" }
else { R "FALLA" "Procesador" "$cores nucleo(s): insuficiente" }

$ram = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
if ($ram -ge 8) { R "OK" "Memoria" "$ram GB" } elseif ($ram -ge 6) { R "AVISO" "Memoria" "$ram GB (minimo 8 GB recomendado)" } else { R "FALLA" "Memoria" "$ram GB: insuficiente" }

$disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($env:SystemDrive)'"
$free = [math]::Round($disk.FreeSpace / 1GB, 0)
if ($free -ge 25) { R "OK" "Disco libre" "$free GB" } else { R "FALLA" "Disco libre" "$free GB (se necesitan 25 GB)" }

$virt = $cpu.VirtualizationFirmwareEnabled
$hyp = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent
if ($virt -or $hyp) { R "OK" "Virtualizacion" "habilitada" } else { R "FALLA" "Virtualizacion" "deshabilitada en BIOS/UEFI (Intel VT-x / AMD-V). Docker la necesita; pedir a sistemas que la active" }

$wsl = wsl.exe --status 2>&1 | Out-String
if ($LASTEXITCODE -eq 0 -and $wsl -match "2") { R "OK" "WSL 2" "instalado" } else { R "AVISO" "WSL 2" "no instalado: Docker Desktop lo instala (requiere permisos de administrador y un reinicio)" }

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$inAdmins = (whoami /groups | Select-String "S-1-5-32-544") -ne $null
if ($admin -or $inAdmins) { R "OK" "Permisos" "el usuario es administrador del equipo" } else { R "AVISO" "Permisos" "sin permisos de administrador: la instalacion de Docker Desktop la debe hacer sistemas" }

$docker = Get-Command docker
if ($docker) { R "OK" "Docker" "ya instalado ($((docker --version) -join ' '))" } else { R "INFO" "Docker" "no instalado todavia" }

$panel = ((Get-Content .env | Select-String "^NEXODUM_API=") -replace "^NEXODUM_API=https?://", "" -replace "/.*$", "")
if (-not $panel) { $panel = "nexodumnoticias.com" }
foreach ($t in @(@("a.rtmps.youtube.com", 443, "Salida a YouTube (RTMPS)"), @($panel, 443, "Panel NEXODUM"), @("registry-1.docker.io", 443, "Descarga de componentes"))) {
  $ok = Test-NetConnection -ComputerName $t[0] -Port $t[1] -InformationLevel Quiet -WarningAction SilentlyContinue
  if ($ok) { R "OK" $t[2] "$($t[0]):$($t[1]) accesible" } else { R "FALLA" $t[2] "$($t[0]):$($t[1]) bloqueado (firewall o proxy de la red)" }
}
$proxy = (Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings").ProxyEnable
if ($proxy -eq 1) { R "AVISO" "Proxy" "la red usa proxy: puede bloquear la transmision continua; consultar a sistemas" } else { R "OK" "Proxy" "sin proxy" }

$wired = Get-NetAdapter | Where-Object { $_.Status -eq "Up" -and $_.MediaType -match "802.3" -and $_.InterfaceDescription -notmatch "Virtual|Hyper-V|VPN" }
if ($wired) { R "OK" "Conexion" "por cable ($($wired[0].LinkSpeed))" } else { R "AVISO" "Conexion" "solo Wi-Fi: se recomienda cable para 24/7" }

$sleep = (powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE | Select-String "Current AC Power Setting Index|corriente alterna" | Select-Object -Last 1) -replace ".*:\s*", ""
if ($sleep -and [Convert]::ToInt32($sleep.Trim(), 16) -eq 0) { R "OK" "Suspension" "desactivada con corriente" } else { R "AVISO" "Suspension" "la computadora se suspende sola: durante la prueba mantenerla activa (no se modifico ninguna politica)" }

$bat = Get-CimInstance Win32_Battery
if ($bat) { R "AVISO" "Equipo portatil" "mantenerlo enchufado durante la emision" }

$res = if ($fails -gt 0) { "NO COMPATIBLE TODAVIA ($fails falla(s), $warns aviso(s))" } elseif ($warns -gt 0) { "COMPATIBLE CON AVISOS ($warns)" } else { "COMPATIBLE" }
$head = @("NEXODUM TV - Informe de compatibilidad", "Equipo: $env:COMPUTERNAME  Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm')", "RESULTADO: $res", "")
$all = $head + $out + @("", "Velocidad de subida: medir en https://fast.com (Mostrar mas informacion). Se necesitan 6 Mbps o mas.", "Este control no instalo ni modifico nada en el equipo.")
$all | ForEach-Object { Write-Host $_ }
[IO.File]::WriteAllLines("$PSScriptRoot\informe-compatibilidad.txt", $all)
Write-Host "`nInforme guardado en: $PSScriptRoot\informe-compatibilidad.txt"
