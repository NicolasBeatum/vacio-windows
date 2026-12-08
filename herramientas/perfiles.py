# Perfiles de configuracion: guarda y vuelve a poner TODO lo de Windhawk en un archivo.
#   - Los ajustes de cada mod (la isla con sus vacio.*, el dock, Inicio, puntitos, bordes...).
#   - Lo que la isla guarda por su cuenta (orden, tema, fuentes, iconos fijados en la bandeja...).
# No guarda notificaciones ni notas. Los perfiles quedan en la carpeta perfiles\ del repo.
#
#   python perfiles.py guardar <nombre>     (no necesita administrador)
#   python perfiles.py cargar <nombre>      (necesita administrador; lo pide perfil.ps1)
#   python perfiles.py lista
# Opcional: --log <archivo>.
import json
import os
import re
import sys
import time
import winreg

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(RAIZ, 'perfiles')
MODS = r'SOFTWARE\Windhawk\Engine\Mods'
ISLA = 'local@mac-island-dock-fork'
GUARDADO_ISLA = rf'SOFTWARE\Windhawk\Engine\ModsWritable\{ISLA}\LocalStorage'
# Lo de la isla que no es configuracion: avisos, notas, datos de la sesion.
NO_ISLA = re.compile(r'^(notification|unread|explorerPartPid|aiCustom|alarms|whatsNew|notes|tasks|events)', re.I)
_log = None


def say(msg):
    print(msg, flush=True)
    if _log:
        with open(_log, 'a', encoding='utf-8') as fh:
            fh.write(msg + '\n')


def abrir(path, escribir=False):
    acc = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    if escribir:
        acc |= winreg.KEY_SET_VALUE
    return winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, acc)


def leer(path):
    out = {}
    try:
        with abrir(path) as k:
            i = 0
            while True:
                try:
                    n, v, t = winreg.EnumValue(k, i)
                except OSError:
                    break
                i += 1
                if isinstance(v, bytes):
                    v = {'hex': v.hex()}
                out[n] = [t, v]
    except OSError:
        pass
    return out


def escribir(k, n, t, v):
    if isinstance(v, dict):
        v = bytes.fromhex(v['hex'])
    winreg.SetValueEx(k, n, 0, t, v)


def mods_instalados():
    with abrir(MODS) as k:
        i, out = 0, []
        while True:
            try:
                out.append(winreg.EnumKey(k, i))
            except OSError:
                return out
            i += 1


def archivo(nombre):
    limpio = re.sub(r'[^\w\- ]', '', nombre).strip()
    if not limpio:
        raise SystemExit('Ese nombre no sirve: usa letras, numeros, espacios o guiones.')
    return os.path.join(CARPETA, limpio + '.json')


def guardar(nombre):
    datos = {'nombre': nombre, 'fecha': time.strftime('%Y-%m-%d %H:%M'), 'mods': {}, 'isla': {}}
    for mod in mods_instalados():
        ajustes = leer(rf'{MODS}\{mod}\Settings')
        if ajustes:
            datos['mods'][mod] = ajustes
    datos['isla'] = {n: v for n, v in leer(GUARDADO_ISLA).items() if not NO_ISLA.match(n)}
    os.makedirs(CARPETA, exist_ok=True)
    with open(archivo(nombre), 'w', encoding='utf-8') as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
    say(f'Guardado "{nombre}": {len(datos["mods"])} mods y {len(datos["isla"])} ajustes de la isla')
    say('  ' + archivo(nombre))


def tocar(mod):
    with abrir(rf'{MODS}\{mod}', True) as k:
        winreg.SetValueEx(k, 'SettingsChangeTime', 0, winreg.REG_DWORD, int(time.time()) & 0x7FFFFFFF)


def cargar(nombre):
    with open(archivo(nombre), encoding='utf-8') as fh:
        datos = json.load(fh)
    instalados = set(mods_instalados())
    isla_apagada = False
    if datos.get('isla') and ISLA in instalados:
        # La isla lee lo suyo solo al arrancar: se apaga, se escribe y se vuelve a prender.
        with abrir(rf'{MODS}\{ISLA}', True) as k:
            winreg.SetValueEx(k, 'Disabled', 0, winreg.REG_DWORD, 1)
        isla_apagada = True
        time.sleep(3)
    try:
        for mod, ajustes in datos['mods'].items():
            if mod not in instalados:
                say(f'FALTA el mod {mod}: sus ajustes no se pusieron')
                continue
            path = rf'{MODS}\{mod}\Settings'
            # Se borran los que hay, para que quede igual que el perfil (sin restos de otro).
            with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, path, 0,
                                    winreg.KEY_ALL_ACCESS | winreg.KEY_WOW64_64KEY) as k:
                for n in list(leer(path)):
                    winreg.DeleteValue(k, n)
                for n, (t, v) in ajustes.items():
                    escribir(k, n, t, v)
            tocar(mod)
            say(f'ok  {mod} ({len(ajustes)} ajustes)')
        if isla_apagada:
            with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, GUARDADO_ISLA, 0,
                                    winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
                for n, (t, v) in datos['isla'].items():
                    escribir(k, n, t, v)
            say(f'ok  isla ({len(datos["isla"])} ajustes propios)')
    finally:
        if isla_apagada:
            with abrir(rf'{MODS}\{ISLA}', True) as k:
                winreg.SetValueEx(k, 'Disabled', 0, winreg.REG_DWORD, 0)
    say(f'Perfil "{datos["nombre"]}" puesto (guardado el {datos["fecha"]})')


def lista():
    if not os.path.isdir(CARPETA) or not os.listdir(CARPETA):
        say('No hay perfiles. Guarda uno con: .\\perfil.ps1 guardar <nombre>')
        return
    for f in sorted(os.listdir(CARPETA)):
        if f.endswith('.json'):
            with open(os.path.join(CARPETA, f), encoding='utf-8') as fh:
                d = json.load(fh)
            say(f'{d["nombre"]:<24} {d["fecha"]}')


def main():
    global _log
    args = sys.argv[1:]
    if '--log' in args:
        i = args.index('--log')
        _log = args[i + 1]
        del args[i:i + 2]
    try:
        if args[:1] == ['lista'] or not args:
            lista()
        elif args[0] in ('guardar', 'cargar') and len(args) > 1:
            (guardar if args[0] == 'guardar' else cargar)(' '.join(args[1:]))
        else:
            say('Uso: perfiles.py guardar|cargar <nombre>, o lista')
            return 1
        return 0
    except FileNotFoundError:
        say('No existe ese perfil. Mira los que hay con: .\\perfil.ps1 lista')
        return 1
    except Exception as e:
        import traceback
        say('ERROR: ' + ''.join(traceback.format_exception(e)))
        return 1


if __name__ == '__main__':
    sys.exit(main())
