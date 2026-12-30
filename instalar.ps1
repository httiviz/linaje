# Instala Linaje en Windows 10 u 11. / Installs Linaje on Windows 10 or 11.
#   irm https://raw.githubusercontent.com/httiviz/linaje/main/instalar.ps1 | iex
# No necesita administrador: queda en tu carpeta de usuario.
& {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"
    $repo = if ($env:LINAJE_REPO) { $env:LINAJE_REPO } else { "httiviz/linaje" }
    $es = (Get-Culture).TwoLetterISOLanguageName -eq "es"
    function Decir($a, $b) { if ($es) { Write-Host $a } else { Write-Host $b } }

    # Windows en ARM corre los programas de 64 bits comunes.
    if (-not [Environment]::Is64BitOperatingSystem) { throw $(if ($es) { "Linaje necesita Windows de 64 bits." } else { "Linaje needs 64-bit Windows." }) }
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $base = if ($env:LINAJE_VERSION) { "https://github.com/$repo/releases/download/$($env:LINAJE_VERSION)" } else { "https://github.com/$repo/releases/latest/download" }
    $paquete = "linaje-windows-x86_64.zip"
    $destino = Join-Path $env:LOCALAPPDATA "Programs\linaje"
    $temp = Join-Path ([IO.Path]::GetTempPath()) ("linaje-" + [Guid]::NewGuid())
    New-Item -ItemType Directory -Path $temp | Out-Null
    try {
        Invoke-WebRequest -UseBasicParsing "$base/$paquete" -OutFile "$temp\$paquete"
        Invoke-WebRequest -UseBasicParsing "$base/SHA256SUMS.txt" -OutFile "$temp\SHA256SUMS.txt"
        $linea = Get-Content "$temp\SHA256SUMS.txt" | Where-Object { $_ -match "\s\*?$([regex]::Escape($paquete))$" }
        $real = (Get-FileHash "$temp\$paquete" -Algorithm SHA256).Hash
        if (-not $linea -or ($linea -split "\s+")[0] -ne $real) { throw $(if ($es) { "La descarga llegó dañada: probá de nuevo." } else { "The download is damaged: try again." }) }
        Expand-Archive "$temp\$paquete" $temp
        New-Item -ItemType Directory -Force -Path $destino | Out-Null
        # Windows no deja pisar un programa abierto, pero sí cambiarle el nombre.
        $viejo = Join-Path $destino "linaje-anterior.exe"
        if (Test-Path $viejo) { Remove-Item $viejo -Force -ErrorAction SilentlyContinue }
        if (Test-Path "$destino\linaje.exe") { Move-Item "$destino\linaje.exe" $viejo -Force }
        Copy-Item "$temp\linaje-windows-x86_64\*" $destino -Force
        if (Test-Path $viejo) { Remove-Item $viejo -Force -ErrorAction SilentlyContinue }
    } finally { Remove-Item $temp -Recurse -Force }

    # Se lee y se guarda sin resolver lo que tenga adentro (%USERPROFILE% y demás), para no cambiar lo que ya estaba.
    $clave = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment", $true)
    $camino = $clave.GetValue("Path", "", "DoNotExpandEnvironmentNames")
    if (($camino -split ";") -notcontains $destino) {
        $clave.SetValue("Path", ((@($camino.TrimEnd(";"), $destino) | Where-Object { $_ }) -join ";"), "ExpandString")
        # Poner y sacar una variable cualquiera hace que las terminales nuevas se enteren.
        [Environment]::SetEnvironmentVariable("LINAJE_AVISO", "1", "User")
        [Environment]::SetEnvironmentVariable("LINAJE_AVISO", $null, "User")
    }
    $clave.Close()
    if (($env:Path -split ";") -notcontains $destino) { $env:Path += ";$destino" }
    Decir "Linaje quedó instalado. Escribí: linaje" "Linaje is installed. Type: linaje"
}
