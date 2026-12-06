# Genera las carpetas de Windows 11 en los colores de colores.json, para el mod "Resource Redirect".
#
# Saca los iconos originales del propio Windows (imageres.dll, zipfldr.dll, explorer.exe), los recolorea
# por brillo y arma DLLs de solo recursos (sin Visual Studio: el PE se escribe aqui mismo).
#
# Uso: python iconos.py <colores.json> <carpeta de salida>
# Salida: imageres.dll, zipfldr.dll, explorer.exe (DLLs de recursos), theme.ini, carpeta-3.ico,
#         carpeta-4.ico (para "Shell Icons") y vista.png.
import colorsys
import ctypes
import io
import json
import os
import struct
import sys
from ctypes import wintypes

from PIL import Image, ImageChops, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paleta import cargar, hexc, mix  # noqa: E402

# ---------------------------------------------------------------- leer iconos de un archivo de Windows
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.LoadLibraryExW.restype = wintypes.HMODULE
k32.LoadLibraryExW.argtypes = [wintypes.LPCWSTR, wintypes.HANDLE, wintypes.DWORD]
k32.FindResourceW.restype = ctypes.c_void_p
k32.FindResourceW.argtypes = [wintypes.HMODULE, ctypes.c_void_p, ctypes.c_void_p]
k32.LoadResource.restype = ctypes.c_void_p
k32.LoadResource.argtypes = [wintypes.HMODULE, ctypes.c_void_p]
k32.LockResource.restype = ctypes.c_void_p
k32.LockResource.argtypes = [ctypes.c_void_p]
k32.SizeofResource.restype = wintypes.DWORD
k32.SizeofResource.argtypes = [wintypes.HMODULE, ctypes.c_void_p]
k32.FreeLibrary.argtypes = [wintypes.HMODULE]


def _res(h, typ, name):
    key = ctypes.c_wchar_p(name) if isinstance(name, str) else ctypes.c_void_p(name)
    r = k32.FindResourceW(h, key, ctypes.c_void_p(typ))
    if not r:
        raise RuntimeError(f'no se encontro el recurso {name}')
    p = k32.LockResource(k32.LoadResource(h, r))
    return ctypes.string_at(p, k32.SizeofResource(h, r))


def sacar_grupo(archivo, grupo):
    """Devuelve {tamano: (imagen RGBA, 'PNG' o 'BMP')} del grupo de icono."""
    h = k32.LoadLibraryExW(archivo, None, 0x2 | 0x20)  # LOAD_LIBRARY_AS_DATAFILE | AS_IMAGE_RESOURCE
    if not h:
        raise RuntimeError(f'no se pudo abrir {archivo}')
    try:
        g = _res(h, 14, grupo)
        frames = {}
        for i in range(struct.unpack_from('<H', g, 4)[0]):
            w, hh, _, _, _, bpp, _, rid = struct.unpack_from('<BBBBHHIH', g, 6 + i * 14)
            data = _res(h, 3, rid)
            s = w or 256
            if data[:4] == b'\x89PNG':
                frames[s] = (Image.open(io.BytesIO(data)).convert('RGBA'), 'PNG')
            else:
                ico = struct.pack('<HHH', 0, 1, 1) + struct.pack('<BBBBHHII', w, hh, 0, 0, 1, bpp, len(data), 22) + data
                frames[s] = (Image.open(io.BytesIO(ico)).convert('RGBA'), 'BMP')
        return frames
    finally:
        k32.FreeLibrary(h)


# ---------------------------------------------------------------- recolorear
def rampa(color):
    c = hexc(color)
    return [(0.00, mix(c, (0, 0, 0), 0.72)), (0.35, mix(c, (0, 0, 0), 0.45)), (0.65, mix(c, (0, 0, 0), 0.18)),
            (0.88, c), (1.00, mix(c, (255, 255, 255), 0.45))]


def en_rampa(R, t):
    t = min(1.0, max(0.0, t))
    for (t0, c0), (t1, c1) in zip(R, R[1:]):
        if t <= t1:
            return mix(c0, c1, (t - t0) / (t1 - t0))
    return R[-1][1]


def lum(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def hls(r, g, b):
    return colorsys.rgb_to_hls(r / 255, g / 255, b / 255)


def recolor_todo(im, R, lo, hi):
    """Carpetas: todo el icono, segun el brillo (conserva forma, degradado y alfa)."""
    im = im.copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (*en_rampa(R, (lum(r, g, b) - lo) / (hi - lo)), a)
    return im


def es_amarillo(r, g, b):
    h, _, s = hls(r, g, b)
    return 0.06 <= h <= 0.17 and s > 0.35


def recolor_amarillo(im, R):
    """Zip y Explorador: solo lo amarillo de la carpeta."""
    im = im.copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and es_amarillo(r, g, b):
                px[x, y] = (*en_rampa(R, (lum(r, g, b) - 150) / 90), a)
    return im


def cierre_blanco(im, oscuro):
    """El cierre del .zip en blanco, con un borde oscuro para que resalte."""
    px = im.load()
    w, h = im.size
    m = Image.new('L', im.size, 0)
    mm = m.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 40:
                continue
            _, l, s = hls(r, g, b)
            if s < 0.18 and l > 0.35:
                mm[x, y] = 255
                k = min(1.0, lum(r, g, b) / 200)
                v = int(255 * (0.55 + 0.45 * k))
                px[x, y] = (v, v, v, a)
    if w >= 32:
        em = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)), m).load()
        for y in range(h):
            for x in range(w):
                if em[x, y] and px[x, y][3] > 0:
                    px[x, y] = (*oscuro, px[x, y][3])
    return im


def base_explorador(im, color):
    """Cambia el azul de la base del icono del Explorador."""
    c = hexc(color)
    im = im.copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            h, l, s = hls(r, g, b)
            if 0.5 <= h <= 0.7 and s > 0.3:
                k = l / 0.5
                px[x, y] = (*(mix(c, (0, 0, 0), 1 - k) if k < 1 else mix(c, (255, 255, 255), min(1, k - 1))), a)
    return im


# ---------------------------------------------------------------- escribir iconos y DLLs
def blob(im, kind):
    """Un tamano del icono tal como lo guarda Windows: PNG, o BMP de 32 bits con mascara AND."""
    if kind == 'PNG':
        b = io.BytesIO()
        im.save(b, 'PNG')
        return b.getvalue()
    s = im.width
    px = im.load()
    rows, mask = bytearray(), bytearray()
    stride = ((s + 31) // 32) * 4
    for y in range(s - 1, -1, -1):
        row = bytearray(stride)
        for x in range(s):
            r, g, b, a = px[x, y]
            rows += bytes((b, g, r, a))
            if a == 0:
                row[x // 8] |= 0x80 >> (x % 8)
        mask += row
    return struct.pack('<IiiHHIIiiII', 40, s, s * 2, 1, 32, 0, 0, 0, 0, 0, 0) + bytes(rows) + bytes(mask)


def frames_a_blobs(frames):
    # Mismo orden y formato que el original (la miniatura de carpetas depende de eso).
    return [(s, blob(im, kind)) for s, (im, kind) in sorted(frames.items(), key=lambda kv: -kv[0])]


def escribir_ico(blobs, path):
    out = bytearray(struct.pack('<HHH', 0, 1, len(blobs)))
    off = 6 + 16 * len(blobs)
    for s, d in blobs:
        out += struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32, len(d), off)
        off += len(d)
    for _, d in blobs:
        out += d
    with open(path, 'wb') as f:
        f.write(out)


def escribir_dll(grupos, path):
    """DLL x64 de solo recursos. grupos: {id o nombre: [(tamano, blob)]} -> RT_GROUP_ICON + RT_ICON."""
    LANG = 0x0409
    iconos = []      # (id de RT_ICON, datos)
    grupos_dat = []  # (nombre, datos de GRPICONDIR)
    nid = 1
    for nombre, blobs in grupos.items():
        g = bytearray(struct.pack('<HHH', 0, 1, len(blobs)))
        for s, d in blobs:
            g += struct.pack('<BBBBHHIH', s % 256, s % 256, 0, 0, 1, 32, len(d), nid)
            iconos.append((nid, d))
            nid += 1
        grupos_dat.append((nombre, bytes(g)))

    RVA = 0x1000
    tipos = [(3, iconos), (14, grupos_dat)]

    def orden(entradas):  # nombres primero (en mayusculas, ordenados), despues ids ascendentes
        nombres = sorted([e for e in entradas if isinstance(e[0], str)], key=lambda e: e[0].upper())
        ids = sorted([e for e in entradas if not isinstance(e[0], str)], key=lambda e: e[0])
        return nombres, ids

    # Tamano de cada parte para calcular offsets.
    def dir_size(n):
        return 16 + 8 * n

    n_dirs = 1 + len(tipos) + sum(len(e) for _, e in tipos)  # raiz + tipo + nombre (cada nombre -> idioma)
    # Disposicion: [raiz][dirs de tipo][dirs de nombre][dirs de idioma][entradas de datos][cadenas][datos]
    raiz_sz = dir_size(len(tipos))
    tipo_sz = [dir_size(len(e)) for _, e in tipos]
    nombre_dirs = [x for _, e in tipos for x in orden(e)[0] + orden(e)[1]]
    lang_sz = dir_size(1)
    off = raiz_sz
    tipo_off = []
    for s in tipo_sz:
        tipo_off.append(off)
        off += s
    lang_off = {}
    for i in range(len(nombre_dirs)):
        lang_off[i] = off
        off += lang_sz
    data_entry_off = {}
    for i in range(len(nombre_dirs)):
        data_entry_off[i] = off
        off += 16
    cadenas = {}
    for nombre, _ in nombre_dirs:
        if isinstance(nombre, str) and nombre not in cadenas:
            cadenas[nombre] = off
            off += 2 + 2 * len(nombre)
    off = (off + 7) & ~7
    datos_off = {}
    for i, (_, d) in enumerate(nombre_dirs):
        datos_off[i] = off
        off = (off + len(d) + 7) & ~7
    total = off

    rsrc = bytearray(total)

    def put_dir(at, entradas):  # entradas: [(nombre o id, offset, es_subdir)]
        n_nom = sum(1 for e in entradas if isinstance(e[0], str))
        struct.pack_into('<IIHHHH', rsrc, at, 0, 0, 0, 0, n_nom, len(entradas) - n_nom)
        for k, (nombre, destino, sub) in enumerate(entradas):
            nm = (0x80000000 | cadenas[nombre]) if isinstance(nombre, str) else nombre
            struct.pack_into('<II', rsrc, at + 16 + 8 * k, nm, destino | (0x80000000 if sub else 0))

    put_dir(0, [(t, tipo_off[i], True) for i, (t, _) in enumerate(tipos)])
    idx = 0
    for i, (_, e) in enumerate(tipos):
        nombres, ids = orden(e)
        ent = []
        for nombre, _ in nombres + ids:
            ent.append((nombre, lang_off[idx], True))
            idx += 1
        put_dir(tipo_off[i], ent)
    for i, (_, d) in enumerate(nombre_dirs):
        put_dir(lang_off[i], [(LANG, data_entry_off[i], False)])
        struct.pack_into('<IIII', rsrc, data_entry_off[i], RVA + datos_off[i], len(d), 0, 0)
        rsrc[datos_off[i]:datos_off[i] + len(d)] = d
    for nombre, at in cadenas.items():
        u = nombre.upper()
        struct.pack_into('<H', rsrc, at, len(u))
        rsrc[at + 2:at + 2 + 2 * len(u)] = u.encode('utf-16-le')

    FA, SA = 0x200, 0x1000
    raw = (len(rsrc) + FA - 1) // FA * FA
    img = SA + (len(rsrc) + SA - 1) // SA * SA
    dos = bytearray(64)
    dos[0:2] = b'MZ'
    struct.pack_into('<I', dos, 0x3C, 64)
    coff = struct.pack('<HHIIIHH', 0x8664, 1, 0, 0, 0, 240, 0x2022)
    opt = struct.pack('<HBBIIIIIQIIHHHHHHIIIIHHQQQQII', 0x20B, 14, 0, 0, raw, 0, 0, 0,
                      0x180000000, SA, FA, 6, 0, 0, 0, 6, 0, 0, img, FA, 0, 2, 0x0100,
                      0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    dirs = bytearray(16 * 8)
    struct.pack_into('<II', dirs, 2 * 8, RVA, len(rsrc))
    sec = struct.pack('<8sIIIIIIHHI', b'.rsrc', len(rsrc), RVA, raw, FA, 0, 0, 0, 0, 0x40000040)
    head = dos + b'PE\0\0' + coff + opt + dirs + sec
    head += bytes(FA - len(head))
    with open(path, 'wb') as f:
        f.write(head + bytes(rsrc) + bytes(raw - len(rsrc)))
    _ = n_dirs


# ---------------------------------------------------------------- todo junto
def main():
    pal = cargar(sys.argv[1])
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    win = os.environ.get('SystemRoot', r'C:\Windows')
    imageres = os.path.join(win, 'System32', 'imageres.dll')
    zipfldr = os.path.join(win, 'System32', 'zipfldr.dll')
    explorer = os.path.join(win, 'explorer.exe')
    R = rampa(pal['carpetas'])

    orig = {g: sacar_grupo(imageres, g) for g in (3, 4, 5, 6, 162)}
    lo, hi = 255, 0  # rango de brillo comun, asi el fondo y el frente de la miniatura quedan parejos
    for g in (3, 5, 6):
        im = orig[g][256][0]
        px = im.load()
        for r, gg, b, a in (px[x, y] for y in range(im.height) for x in range(im.width)):
            if a > 200:
                L = lum(r, gg, b)
                lo, hi = min(lo, L), max(hi, L)
    nuevos = {g: {s: (recolor_todo(im, R, lo, hi), k) for s, (im, k) in fr.items()} for g, fr in orig.items()}
    escribir_dll({g: frames_a_blobs(fr) for g, fr in nuevos.items()}, os.path.join(out, 'imageres.dll'))
    for g in (3, 4):
        escribir_ico(frames_a_blobs(nuevos[g]), os.path.join(out, f'carpeta-{g}.ico'))

    oscuro = mix(hexc(pal['carpetas']), (0, 0, 0), 0.85)
    z = {s: (cierre_blanco(recolor_amarillo(im, R), oscuro), k) for s, (im, k) in sacar_grupo(zipfldr, 101).items()}
    escribir_dll({101: frames_a_blobs(z)}, os.path.join(out, 'zipfldr.dll'))

    e = {s: (base_explorador(recolor_amarillo(im, R), pal['base_explorador']), k)
         for s, (im, k) in sacar_grupo(explorer, 'ICO_MYCOMPUTER').items()}
    escribir_dll({'ICO_MYCOMPUTER': frames_a_blobs(e)}, os.path.join(out, 'explorer.exe'))

    with open(os.path.join(out, 'theme.ini'), 'w', encoding='utf-8') as f:
        f.write('[redirections]\n'
                '%SystemRoot%\\System32\\imageres.dll=imageres.dll\n'
                '%SystemRoot%\\explorer.exe=explorer.exe\n'
                '%SystemRoot%\\System32\\zipfldr.dll=zipfldr.dll\n')

    # Vista: cerrada, abierta, miniatura con una "foto", con subcarpetas, zip y Explorador.
    fondo = hexc(pal['fondo'])
    prev = Image.new('RGBA', (6 * 110 + 10, 170), (*fondo, 255))
    foto = Image.new('RGBA', (170, 120))
    for y in range(120):
        for x in range(170):
            foto.putpixel((x, y), (int(60 + x * 0.9), int(90 + y * 0.8), 200, 255))
    comp = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    comp.alpha_composite(nuevos[5][256][0])
    comp.alpha_composite(foto, (43, 70))
    comp.alpha_composite(nuevos[6][256][0])
    for i, im in enumerate([nuevos[3][256][0], nuevos[4][256][0], comp, nuevos[162][256][0], z[256][0], e[256][0]]):
        a = im.resize((96, 96), Image.LANCZOS)
        prev.paste(a, (10 + i * 110, 8), a)
        b = im.resize((48, 48), Image.LANCZOS)
        prev.paste(b, (34 + i * 110, 112), b)
    prev.save(os.path.join(out, 'vista.png'))
    print('iconos listos en', out)


if __name__ == '__main__':
    main()
