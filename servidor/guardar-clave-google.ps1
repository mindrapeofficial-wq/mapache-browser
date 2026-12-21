# Guarda la clave de la Navegacion segura de Google para la proxima compilacion de Mapache.
# Copia la clave (Ctrl+C) y ejecuta este archivo; si el portapapeles no tiene una clave, la pide sin mostrarla.
# Se guarda en MAPACHE\claves\safebrowsing.dat, que no va a git. La clave no se muestra en pantalla.
$ErrorActionPreference = 'Stop'
$destino = Join-Path (Split-Path $PSScriptRoot -Parent) 'claves\safebrowsing.dat'
$patron = '^AIza[0-9A-Za-z_-]{35}$'

$clave = ''
try { $clave = (Get-Clipboard -Raw).Trim() } catch { }
$delPortapapeles = $clave -match $patron
if (-not $delPortapapeles) {
    $segura = Read-Host 'Pega la clave de Google (no se vera al escribir)' -AsSecureString
    $clave = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($segura)).Trim()
}
if ($clave -notmatch $patron) {
    Write-Host 'Eso no parece una clave de Google (empiezan por AIza y tienen 39 caracteres). No se ha guardado nada.' -ForegroundColor Red
    exit 1
}
New-Item -ItemType Directory -Force (Split-Path $destino) | Out-Null
[IO.File]::WriteAllText($destino, $clave, (New-Object Text.UTF8Encoding $false))
if ($delPortapapeles) { Set-Clipboard -Value ' ' }
Write-Host "Clave guardada en $destino. Entrara en la proxima compilacion de Mapache." -ForegroundColor Green
