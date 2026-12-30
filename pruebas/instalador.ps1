# Prueba instalar.ps1 con un paquete recién armado, sin publicar nada. Cambia el PATH de quien la corre: es para una máquina de pruebas.
# Uso: pruebas\instalador.ps1 paquete\linaje-windows-x86_64.zip
param([string]$paquete)
$ErrorActionPreference = "Stop"
$instalador = Get-Content (Join-Path $PSScriptRoot "..\instalar.ps1") -Raw -Encoding UTF8
$publicado = Join-Path ([IO.Path]::GetTempPath()) ("publicado-" + [Guid]::NewGuid())
New-Item -ItemType Directory $publicado | Out-Null
Copy-Item $paquete $publicado
$zip = Join-Path $publicado (Split-Path $paquete -Leaf)
"$((Get-FileHash $zip -Algorithm SHA256).Hash.ToLower())  $(Split-Path $paquete -Leaf)" | Out-File "$publicado\SHA256SUMS.txt" -Encoding ascii
# En vez de ir a GitHub, trae lo que está en la carpeta.
function global:Invoke-WebRequest([Parameter(Position = 0)]$Uri, $OutFile, [switch]$UseBasicParsing) {
    if ($Uri -notlike "https://github.com/httiviz/linaje/releases/*") { throw "dirección rara: $Uri" }
    Copy-Item (Join-Path $publicado ($Uri -split "/")[-1]) $OutFile
}
$destino = Join-Path $env:LOCALAPPDATA "Programs\linaje"
function Bien($que, $ok) { if (-not $ok) { throw "MAL   $que" }; Write-Host "bien  $que" }

$clave = Get-Item "HKCU:\Environment"
$antes = $clave.GetValue("Path", "", "DoNotExpandEnvironmentNames")
# Si ya estaba, queda igual.
$esperado = if (($antes -split ";") -contains $destino) { $antes } else { (@($antes.TrimEnd(";"), $destino) | Where-Object { $_ }) -join ";" }
Invoke-Expression $instalador
linaje --help | Out-Null
Bien "instala y queda en el PATH" ($LASTEXITCODE -eq 0 -and (Get-Command linaje).Source -eq "$destino\linaje.exe")
$ahora = (Get-Item "HKCU:\Environment").GetValue("Path", "", "DoNotExpandEnvironmentNames")
Bien "no cambia lo que ya había en el PATH" ($ahora -eq $esperado)

# Otro programa con el mismo nombre, abierto: Windows no deja pisarlo.
Copy-Item "$env:SystemRoot\System32\PING.EXE" "$destino\linaje.exe" -Force
$abierto = Start-Process "$destino\linaje.exe" "-n 60 127.0.0.1" -PassThru -WindowStyle Hidden
Start-Sleep 2
Invoke-Expression $instalador
$ayuda = linaje --help | Out-String
Bien "se actualiza aunque esté abierto" (-not $abierto.HasExited -and $ayuda -match "Linaje")
Stop-Process -Id $abierto.Id
$abierto.WaitForExit()
Invoke-Expression $instalador
Bien "y a la siguiente saca el anterior" (-not (Test-Path "$destino\linaje-anterior.exe"))
$otra = (Get-Item "HKCU:\Environment").GetValue("Path", "", "DoNotExpandEnvironmentNames")
Bien "no se repite en el PATH" ($otra -eq $ahora)

Remove-Item $destino -Recurse -Force
[IO.File]::AppendAllText($zip, "x")
$fallo = ""
try { Invoke-Expression $instalador } catch { $fallo = "$_" }
Bien "rechaza una descarga dañada" ($fallo -match "damaged|dañada" -and -not (Test-Path $destino))
