# Perfiles de configuracion: guarda o vuelve a poner todos los ajustes de Windhawk (mods + isla).
#   .\perfil.ps1 guardar <nombre>   guarda como esta ahora todo (en perfiles\<nombre>.json)
#   .\perfil.ps1 cargar <nombre>    lo vuelve a poner (pide permiso de administrador)
#   .\perfil.ps1 lista              muestra los perfiles guardados
param([string]$Accion = 'lista', [Parameter(ValueFromRemainingArguments)][string[]]$Nombre)
$ErrorActionPreference = 'Stop'
$script = Join-Path $PSScriptRoot 'herramientas\perfiles.py'

function Find-Python {
    foreach ($c in 'py', 'python') {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if ($cmd) {
            $exe = & $c -c 'import sys; print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe) { return $exe.Trim() }
        }
    }
    return $null
}
$py = Find-Python
if (-not $py) { Write-Host 'Hace falta Python: corre primero .\instalar.ps1'; exit 1 }
$n = ($Nombre -join ' ').Trim()

if ($Accion -eq 'cargar') {
    if (-not $n) { Write-Host 'Uso: .\perfil.ps1 cargar <nombre>'; exit 1 }
    $log = Join-Path $env:TEMP 'vacio-perfil.log'
    Remove-Item $log -ErrorAction SilentlyContinue
    $p = Start-Process $py -Verb RunAs -Wait -PassThru -WindowStyle Hidden `
        -ArgumentList "`"$script`"", 'cargar', "`"$n`"", '--log', "`"$log`""
    if (Test-Path $log) { Get-Content $log }
    exit $p.ExitCode
}
& $py $script $Accion $n
