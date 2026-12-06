# Aplica la personalizacion con los colores de colores.json.
#   .\instalar.ps1            todo: fuentes, carpetas y colores de los mods
#   .\instalar.ps1 colores    solo los colores de los mods (rapido)
#   .\instalar.ps1 iconos     solo las carpetas
#   .\instalar.ps1 fondo <imagen>   propone colores.json sacando la paleta de tu fondo de pantalla
# Correr sin administrador: pide permiso solo para la parte que lo necesita.
param([string]$Que = 'todo', [string]$Imagen)
$ErrorActionPreference = 'Stop'
$raiz = $PSScriptRoot
$herr = Join-Path $raiz 'herramientas'

function Find-Python {
    foreach ($c in 'py', 'python') {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source -notlike '*WindowsApps*') {
            $exe = & $c -c 'import sys; print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe) { return $exe.Trim() }
        }
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Host 'Hace falta Python. Instalando con winget...'
    winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
    $env:PATH = [Environment]::GetEnvironmentVariable('PATH', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('PATH', 'User')
    $py = Find-Python
    if (-not $py) { Write-Host 'No encontre Python despues de instalarlo. Cierra y abre la terminal y vuelve a correr esto.'; exit 1 }
}
& $py -c 'import PIL' 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Instalando Pillow (para dibujar los iconos)...'
    & $py -m pip install --user --quiet pillow
}

if ($Que -eq 'fondo') {
    if (-not $Imagen) { Write-Host 'Uso: .\instalar.ps1 fondo C:\ruta\a\tu-fondo.png'; exit 1 }
    if (Test-Path "$raiz\colores.json") { Copy-Item "$raiz\colores.json" "$raiz\colores.anterior.json" -Force }
    & $py "$herr\paleta.py" desde-fondo $Imagen "$raiz\colores.json"
    Write-Host ''
    Write-Host 'Mira paleta-vista.png. Si te gusta, corre .\instalar.ps1 (tu colores.json anterior quedo en colores.anterior.json).'
    exit 0
}
if ($Que -notin 'todo', 'colores', 'iconos') { Write-Host "No conozco '$Que'. Usa: todo, colores, iconos o fondo."; exit 1 }

# La parte con administrador: registro de Windhawk, fuentes y carpetas en ProgramData.
$log = Join-Path $env:TEMP 'vacio-instalar.log'
Remove-Item $log -ErrorAction SilentlyContinue
$p = Start-Process $py -Verb RunAs -Wait -PassThru -WindowStyle Hidden `
    -ArgumentList "`"$herr\vacio.py`"", $Que, '--log', "`"$log`""
if (Test-Path $log) { Get-Content $log }
if ($p.ExitCode -ne 0) { Write-Host 'Algo fallo (mira arriba).'; exit 1 }

# Recargar el Explorador y borrar la cache de iconos (como tu usuario, no como administrador).
if ($Que -in 'todo', 'iconos') {
    Write-Host 'Reiniciando el Explorador para ver las carpetas nuevas...'
    Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $cache = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Explorer'
    Remove-Item "$cache\thumbcache_*.db", "$cache\iconcache_*.db" -Force -ErrorAction SilentlyContinue
    if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }
    Start-Sleep -Seconds 5
    ie4uinit.exe -show
}
Write-Host 'Listo.'
