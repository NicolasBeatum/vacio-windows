# Aplica la personalizacion con los colores de colores.json. Necesita administrador (lo llama instalar.ps1).
#
#   python vacio.py todo     fuentes + carpetas + ajustes de los mods
#   python vacio.py colores  solo los ajustes de los mods (rapido, para probar colores)
#   python vacio.py iconos   solo las carpetas
# Opcional: --log <archivo> (ademas de mostrarlo, lo escribe ahi).
import json
import os
import re
import shutil
import sys
import time
import urllib.request
import winreg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paleta import cargar, hexc  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDHAWK = r'SOFTWARE\Windhawk'
DATOS = os.path.join(os.environ.get('ProgramData', r'C:\ProgramData'), 'Vacio')
FUENTES = [
    ('PixelifySans-wght.ttf', 'Pixelify Sans (TrueType)',
     'https://raw.githubusercontent.com/google/fonts/main/ofl/pixelifysans/PixelifySans%5Bwght%5D.ttf'),
    ('VT323-Regular.ttf', 'VT323 Regular (TrueType)',
     'https://raw.githubusercontent.com/google/fonts/main/ofl/vt323/VT323-Regular.ttf'),
]
_log = None


def say(msg):
    print(msg, flush=True)
    if _log:
        with open(_log, 'a', encoding='utf-8') as fh:
            fh.write(msg + '\n')


def hklm(path, write=False):
    acc = winreg.KEY_READ | (winreg.KEY_SET_VALUE if write else 0) | winreg.KEY_WOW64_64KEY
    return winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, acc)


def mod_instalado(mod):
    try:
        winreg.CloseKey(hklm(rf'{WINDHAWK}\Engine\Mods\{mod}'))
        return True
    except OSError:
        return False


def tocar_mod(mod):
    """Hace que el mod vuelva a leer sus ajustes sin reiniciar nada."""
    with hklm(rf'{WINDHAWK}\Engine\Mods\{mod}', True) as k:
        winreg.SetValueEx(k, 'SettingsChangeTime', 0, winreg.REG_DWORD, int(time.time()) & 0xFFFFFFFF)


# ---------------------------------------------------------------- fuentes
def fuentes():
    carpeta = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'Fonts')
    for archivo, nombre, url in FUENTES:
        destino = os.path.join(carpeta, archivo)
        if not os.path.exists(destino):
            try:
                with urllib.request.urlopen(url, timeout=60) as r, open(destino, 'wb') as fh:
                    shutil.copyfileobj(r, fh)
            except Exception as e:  # sin internet: no es grave, se ve con la fuente de Windows
                say(f'  no se pudo bajar {archivo}: {e}')
                continue
        with hklm(r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts', True) as k:
            winreg.SetValueEx(k, nombre, 0, winreg.REG_SZ, archivo)
        say(f'ok  fuente {nombre}')


# ---------------------------------------------------------------- carpetas
def iconos(pal_path):
    import iconos as gen
    os.makedirs(DATOS, exist_ok=True)
    # Carpeta nueva cada vez: Windows deja las DLL anteriores en uso hasta reiniciar.
    tema = os.path.join(DATOS, 'tema-' + time.strftime('%Y%m%d-%H%M%S'))
    sys.argv = ['iconos.py', pal_path, tema]
    gen.main()
    with hklm(r'SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer', True) as k:
        si = winreg.CreateKeyEx(k, 'Shell Icons', 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY)
        winreg.SetValueEx(si, '3', 0, winreg.REG_SZ, os.path.join(tema, 'carpeta-3.ico') + ',0')
        winreg.SetValueEx(si, '4', 0, winreg.REG_SZ, os.path.join(tema, 'carpeta-4.ico') + ',0')
        winreg.CloseKey(si)
    say('ok  carpetas en ' + tema)
    if mod_instalado('icon-resource-redirect'):
        with hklm(rf'{WINDHAWK}\Engine\Mods\icon-resource-redirect\Settings', True) as k:
            winreg.SetValueEx(k, 'themePaths[0]', 0, winreg.REG_SZ, tema)
            winreg.SetValueEx(k, 'allResourceRedirect', 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(k, 'disableThumbnails', 0, winreg.REG_DWORD, 0)
        tocar_mod('icon-resource-redirect')
        say('ok  Resource Redirect apunta al tema nuevo')
    else:
        say('FALTA el mod "Resource Redirect": sin el, solo cambian las carpetas normales (no las con fotos ni el .zip)')
    # Borrar temas viejos (los que siguen en uso quedan para la proxima vez).
    for d in os.listdir(DATOS):
        p = os.path.join(DATOS, d)
        if d.startswith('tema-') and p != tema and os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)


# ---------------------------------------------------------------- ajustes de los mods
def colores(pal):
    def valor(v):
        if not isinstance(v, str):
            return winreg.REG_DWORD, int(v) & 0xFFFFFFFF
        m = re.fullmatch(r'\{\{(\w+)\.([rgb])\}\}', v)
        if m:
            return winreg.REG_DWORD, hexc(pal[m.group(1)])['rgb'.index(m.group(2))]
        return winreg.REG_SZ, re.sub(r'\{\{(\w+)\}\}', lambda mm: pal[mm.group(1)].lstrip('#').upper(), v)

    faltan = []
    for archivo in sorted(os.listdir(os.path.join(RAIZ, 'ajustes'))):
        with open(os.path.join(RAIZ, 'ajustes', archivo), encoding='utf-8') as fh:
            datos = json.load(fh)
        mod = datos['mod']
        if not mod_instalado(mod):
            faltan.append(mod)
            continue
        with hklm(rf'{WINDHAWK}\Engine\Mods\{mod}', True) as k:
            st = winreg.CreateKeyEx(k, 'Settings', 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY)
            for n, v in datos['ajustes'].items():
                t, vv = valor(v)
                winreg.SetValueEx(st, n, 0, t, vv)
            winreg.CloseKey(st)
            # Estos dos se meten en todos los programas; en Windhawk mismo pueden botar la isla.
            if mod in ('translucent-windows', 'auto-custom-titlebar-colors'):
                winreg.SetValueEx(k, 'ExcludeCustom', 0, winreg.REG_SZ, 'windhawk.exe')
        tocar_mod(mod)
        say(f'ok  {mod} ({len(datos["ajustes"])} ajustes)')
    lanzador()
    # Que Windhawk no muestre su ventanita de "procesos" a los 2 s (salia jugando).
    try:
        with hklm(rf'{WINDHAWK}\Settings', True) as k:
            winreg.SetValueEx(k, 'ModTasksDialogDelay', 0, winreg.REG_DWORD, 30000)
    except OSError:
        pass
    for mod in faltan:
        say(f'FALTA el mod {mod} (instalalo en Windhawk y vuelve a correr esto)')


def lanzador():
    """Si hay un lanzador.png (o .ico, .jpg, .bmp, .gif) junto a colores.json, la isla lo usa de icono."""
    mod = 'local@mac-island-dock-fork'
    imagen = next((os.path.join(RAIZ, 'lanzador' + e) for e in ('.png', '.ico', '.jpg', '.jpeg', '.bmp', '.gif')
                   if os.path.exists(os.path.join(RAIZ, 'lanzador' + e))), None)
    if not imagen or not mod_instalado(mod):
        return
    os.makedirs(DATOS, exist_ok=True)
    destino = os.path.join(DATOS, 'lanzador' + os.path.splitext(imagen)[1].lower())
    shutil.copyfile(imagen, destino)
    with hklm(rf'{WINDHAWK}\Engine\Mods\{mod}\Settings', True) as k:
        winreg.SetValueEx(k, 'vacio.launcherIcon', 0, winreg.REG_SZ, 'image')
        winreg.SetValueEx(k, 'vacio.launcherImage', 0, winreg.REG_SZ, destino)
        for n, v in (('vacio.launcherImageSize', 100), ('vacio.launcherImageCrisp', 1)):
            try:
                winreg.QueryValueEx(k, n)
            except OSError:  # (ajuste nuevo: si ya existe, se respeta el que eligio en Windhawk)
                winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, v)
    tocar_mod(mod)
    say(f'ok  icono del lanzador: {os.path.basename(imagen)}')


def main():
    global _log
    args = sys.argv[1:]
    if '--log' in args:
        i = args.index('--log')
        _log = args[i + 1]
        del args[i:i + 2]
    que = args[0] if args else 'todo'
    pal_path = os.path.join(RAIZ, 'colores.json')
    try:
        pal = cargar(pal_path)
        try:
            winreg.CloseKey(hklm(rf'{WINDHAWK}\Engine\Mods'))
        except OSError:
            say('Windhawk no esta instalado (o no tiene mods). Mira el README.')
            return 1
        if que == 'todo':
            fuentes()
        if que in ('todo', 'iconos'):
            iconos(pal_path)
        if que in ('todo', 'colores'):
            colores(pal)
        say('LISTO')
        return 0
    except Exception as e:
        import traceback
        say('ERROR: ' + ''.join(traceback.format_exception(e)))
        return 1


if __name__ == '__main__':
    sys.exit(main())
