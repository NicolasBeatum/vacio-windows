# Para el dueno del repo: copia los ajustes de los mods de Windhawk de ESTE PC a ajustes/*.json,
# cambiando cada color que este en colores.json por su nombre ({{acento}}, {{fondo}}, ...).
# Asi otra persona los aplica con sus colores. Correr despues de cambiar algo en Windhawk:
#   python herramientas\exportar-ajustes.py
import json
import os
import re
import sys
import winreg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paleta import cargar  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = [
    'local@mac-island-dock-fork',
    'windows-11-start-menu-styler',
    'window-border-customizer',
    'caption-buttons-customizer',
    'auto-custom-titlebar-colors',
    'translucent-windows',
    'icon-resource-redirect',
]
# Ajustes que dependen del PC (los pone instalar.ps1 o no aplican a otro).
OMITIR = {'themePaths[0]', 'vacio.winTOpens', 'vacio.launcherImage'}
# Si dos nombres tienen el mismo color, gana el que esta primero.
PREFERENCIA = ['borde_ventana', 'borde_ventana_inactiva', 'superficie', 'superficie_inactiva', 'elemento',
               'lanzador', 'borde_claro', 'texto_bandeja', 'base_explorador', 'fondo', 'acento', 'acento2',
               'rojo', 'amarillo', 'texto', 'carpetas']


def main():
    pal = cargar(os.path.join(RAIZ, 'colores.json'))
    por_hex = {}
    for k in PREFERENCIA:
        por_hex.setdefault(pal[k].lstrip('#').upper(), k)
    hex6 = re.compile(r'(?<![0-9A-Fa-f])([0-9A-Fa-f]{2})?([0-9A-Fa-f]{6})(?![0-9A-Fa-f])')

    def tokenizar(v):
        def rep(m):
            k = por_hex.get(m.group(2).upper())
            return (m.group(1) or '') + ('{{' + k + '}}' if k else m.group(2))
        # solo dentro de "#...." o si el valor entero es un hex (p. ej. "142024")
        if re.fullmatch(r'[0-9A-Fa-f]{6}', v):
            k = por_hex.get(v.upper())
            return '{{' + k + '}}' if k else v
        return re.sub(r'#' + hex6.pattern, lambda m: '#' + rep(m), v)

    os.makedirs(os.path.join(RAIZ, 'ajustes'), exist_ok=True)
    for mod in MODS:
        try:
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf'SOFTWARE\Windhawk\Engine\Mods\{mod}\Settings')
        except OSError:
            print('no esta instalado:', mod)
            continue
        vals = {}
        i = 0
        while True:
            try:
                n, v, t = winreg.EnumValue(k, i)
            except OSError:
                break
            i += 1
            if n not in OMITIR:
                vals[n] = (v, t)
        # La imagen propia del lanzador la pone cada uno con su lanzador.png (ver README).
        if vals.get('vacio.launcherIcon', ('',))[0] == 'image':
            vals['vacio.launcherIcon'] = ('pixel', winreg.REG_SZ)
        out = {}
        for n in sorted(vals):
            v, t = vals[n]
            if t == winreg.REG_DWORD:
                # componentes r/g/b de un color "....hex" (auto-custom-titlebar-colors)
                m = re.fullmatch(r'(.*)\.([rgb])', n)
                if m and (m.group(1) + '.hex') in vals:
                    tok = tokenizar(str(vals[m.group(1) + '.hex'][0]))
                    mm = re.fullmatch(r'\{\{(\w+)\}\}', tok)
                    if mm:
                        out[n] = '{{' + mm.group(1) + '.' + m.group(2) + '}}'
                        continue
                out[n] = v
            else:
                out[n] = tokenizar(str(v))
        with open(os.path.join(RAIZ, 'ajustes', mod.replace('local@', '') + '.json'), 'w', encoding='utf-8') as fh:
            json.dump({'mod': mod, 'ajustes': out}, fh, indent=1, ensure_ascii=False)
            fh.write('\n')
        usados = sorted(set(re.findall(r'\{\{(\w+)', json.dumps(out))))
        print(f'{mod}: {len(out)} ajustes, colores: {", ".join(usados) or "-"}')


if __name__ == '__main__':
    main()
