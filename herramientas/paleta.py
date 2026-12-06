# La paleta: lee colores.json y completa los colores derivados; o propone una paleta desde un fondo.
#
#   python paleta.py desde-fondo <imagen> [colores.json]   -> escribe colores.json y paleta-vista.png
#   python paleta.py ver [colores.json]                     -> muestra todos los colores (con derivados)
import colorsys
import json
import os
import sys

BASE = ['fondo', 'texto', 'acento', 'acento2', 'rojo', 'amarillo', 'carpetas']


def hexc(h):
    h = h.strip().lstrip('#')
    if len(h) == 8:  # #AARRGGBB -> se ignora el alfa
        h = h[2:]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexs(c):
    return '#%02X%02X%02X' % tuple(c)


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def derivar(p):
    """Completa los colores que no estan en el archivo a partir de los 7 de base."""
    f, t, a = hexc(p['fondo']), hexc(p['texto']), hexc(p['acento'])
    der = {
        'superficie': mix(f, a, 0.07),            # barra de titulo activa
        'superficie_inactiva': mix(f, a, 0.02),   # barra de titulo inactiva
        'elemento': mix(f, a, 0.30),              # botones del menu Inicio
        'lanzador': mix(f, a, 0.38),              # boton de la isla arriba a la izquierda
        'borde_claro': mix(a, (255, 255, 255), 0.25),  # borde de la isla
        'borde_ventana': t,                       # borde de las ventanas
        'borde_ventana_inactiva': mix(f, t, 0.12),
        'texto_bandeja': mix(t, a, 0.15),         # iconos de la bandeja
        'base_explorador': mix(f, hexc(p['carpetas']), 0.30),
    }
    out = {k: p[k] for k in BASE}
    for k, v in der.items():
        out[k] = p.get(k) or hexs(v)
    return out


def cargar(path):
    with open(path, encoding='utf-8') as fh:
        p = json.load(fh)
    falta = [k for k in BASE if not p.get(k)]
    if falta:
        raise SystemExit(f'Faltan colores en {path}: {", ".join(falta)}')
    return derivar(p)


# ---------------------------------------------------------------- paleta desde el fondo de pantalla
def desde_fondo(imagen, destino):
    from PIL import Image
    im = Image.open(imagen).convert('RGB')
    im.thumbnail((400, 400))
    q = im.quantize(colors=16, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:48]
    cuenta = sorted(q.getcolors(), reverse=True)
    colores = [(n, tuple(pal[i * 3:i * 3 + 3])) for n, i in cuenta]
    total = sum(n for n, _ in colores)

    def hls(c):
        return colorsys.rgb_to_hls(*(x / 255 for x in c))

    # fondo: el color oscuro que mas se ve (oscurecido si hace falta, para que el texto se lea)
    oscuros = [c for n, c in colores if hls(c)[1] < 0.35] or [min((c for _, c in colores), key=lambda c: hls(c)[1])]
    fondo = oscuros[0]
    h, l, s = hls(fondo)
    fondo = tuple(int(x * 255) for x in colorsys.hls_to_rgb(h, min(max(l, 0.05), 0.08), min(s, 0.5)))

    # acentos: los colores con mas saturacion y brillo medio, de tonos distintos
    def puntaje(item):
        n, c = item
        h, l, s = hls(c)
        return s * (1 - abs(l - 0.55) * 1.6) * (0.4 + (n / total) ** 0.3)
    candidatos = sorted(colores, key=puntaje, reverse=True)

    def avivar(c, l_min=0.55, l_max=0.75, s_min=0.35, s_max=0.70):
        # tonos tipo pastel: ni apagados ni neon
        h, l, s = hls(c)
        return tuple(int(x * 255) for x in colorsys.hls_to_rgb(h, min(max(l, l_min), l_max), min(max(s, s_min), s_max)))
    acento = avivar(candidatos[0][1], 0.50, 0.68, 0.20)
    h1 = hls(acento)[0]
    acento2 = None
    for _, c in candidatos[1:]:
        d = abs(hls(c)[0] - h1)
        if min(d, 1 - d) > 0.06:
            acento2 = avivar(c, 0.62, 0.78)
            break
    if acento2 is None:  # fondo de un solo tono: un acento2 mas claro del mismo tono
        acento2 = mix(acento, (255, 255, 255), 0.35)

    # texto: casi blanco con un poco del tono del acento
    texto = mix((236, 240, 242), acento, 0.12)
    p = {
        'fondo': hexs(fondo), 'texto': hexs(texto), 'acento': hexs(acento), 'acento2': hexs(acento2),
        'rojo': '#ED8796', 'amarillo': '#EED49F', 'carpetas': hexs(acento2),
    }
    with open(destino, 'w', encoding='utf-8') as fh:
        json.dump(p, fh, indent=2, ensure_ascii=False)
        fh.write('\n')
    vista(p, os.path.join(os.path.dirname(os.path.abspath(destino)), 'paleta-vista.png'), imagen)
    print('Paleta escrita en', destino)
    for k, v in p.items():
        print(f'  {k:10} {v}')


def vista(p, path, imagen=None):
    from PIL import Image, ImageDraw, ImageFont
    todo = derivar(p)
    try:
        font = ImageFont.truetype(os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'Fonts', 'segoeui.ttf'), 14)
    except OSError:
        font = ImageFont.load_default()
    W = 720
    alto_img = 0
    fondo_img = None
    if imagen:
        fondo_img = Image.open(imagen).convert('RGB')
        fondo_img.thumbnail((W, 260))
        alto_img = fondo_img.height + 10
    img = Image.new('RGB', (W, alto_img + 60 * ((len(todo) + 3) // 4) + 10), hexc(p['fondo']))
    if fondo_img:
        img.paste(fondo_img, ((W - fondo_img.width) // 2, 0))
    d = ImageDraw.Draw(img)
    for i, (k, v) in enumerate(todo.items()):
        x, y = 10 + (i % 4) * 177, alto_img + 10 + (i // 4) * 60
        d.rounded_rectangle((x, y, x + 40, y + 40), 8, fill=hexc(v), outline=hexc(p['texto']))
        d.text((x + 48, y + 2), k, fill=hexc(p['texto']), font=font)
        d.text((x + 48, y + 20), v, fill=hexc(p['acento']), font=font)
    img.save(path)
    print('Vista en', path)


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'desde-fondo':
        desde_fondo(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'colores.json')
    elif len(sys.argv) >= 2 and sys.argv[1] == 'ver':
        archivo = sys.argv[2] if len(sys.argv) > 2 else 'colores.json'
        with open(archivo, encoding='utf-8') as fh:
            vista(json.load(fh), os.path.join(os.path.dirname(os.path.abspath(archivo)), 'paleta-vista.png'))
    else:
        print(__doc__ or 'uso: python paleta.py desde-fondo <imagen> [colores.json] | ver [colores.json]')
