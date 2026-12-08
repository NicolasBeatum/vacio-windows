# Vacío para Windows 11

Una personalización de Windows 11 al estilo de un escritorio Linux:
- una isla arriba con reloj, música, red, bandeja y un lanzador con un planeta pixel;
- un dock abajo;
- puntitos de colores en vez de los botones de ventana;
- barras de título y bordes a juego;
- menú Inicio con blur y fuente pixel, arriba a la izquierda y que baja desde arriba;
- carpetas en tu color, incluidas las que muestran fotos, las comprimidas y el icono del Explorador.

**Todo sale de un archivo de colores**: cambias `colores.json`, o lo sacas de tu fondo de pantalla, corres un comando y listo.

![Carpetas](docs/carpetas.png)

## Qué necesitas

- Windows 11.
- [Windhawk](https://windhawk.net). Es el programa que aplica los "mods".
- Internet la primera vez. El instalador baja Python, si no lo tienes, y las fuentes Pixelify Sans y VT323.

## Instalación

### 1. Instala Windhawk

Descárgalo de [windhawk.net](https://windhawk.net) o usa la terminal:

```powershell
winget install RamenSoftware.Windhawk
```

### 2. Instala estos mods desde Windhawk

En Windhawk, busca cada uno en **Explorar** y pulsa **Instalar**:

| Mod | Para qué |
|---|---|
| [Resource Redirect](https://windhawk.net/mods/icon-resource-redirect) | Carpetas con fotos, .zip e icono del Explorador en tu color |
| [Windows 11 Start Menu Styler](https://windhawk.net/mods/windows-11-start-menu-styler) | Menú Inicio con blur y bordes |
| [Window Border Customizer](https://windhawk.net/mods/window-border-customizer) | Borde de las ventanas |
| [Caption Buttons Customizer](https://windhawk.net/mods/caption-buttons-customizer) | Los tres puntitos de las ventanas |
| [Auto Custom Titlebar Colors](https://windhawk.net/mods/auto-custom-titlebar-colors) | Color de las barras de título |
| [Translucent Windows](https://windhawk.net/mods/translucent-windows) | Ventanas translúcidas |

### 3. Instala la isla "Vacío"

La isla es una versión modificada de [Mac Island & Dock](https://windhawk.net/mods/mac-island-dock), con opciones extra (todas empiezan con `vacio.`). Va en un mod propio:

1. En Windhawk, pulsa **Crear un mod nuevo**. Está abajo a la derecha en la pantalla de inicio, o en *Explorar*.
2. Borra todo el texto del editor y pega el contenido de [`mods/mac-island-dock-vacio.wh.cpp`](mods/mac-island-dock-vacio.wh.cpp). Para copiarlo, abre el archivo en GitHub y pulsa **Raw**, o el botón de copiar.
3. Pulsa **Compilar el mod**. Tarda un rato porque es grande. Después cierra el editor.
4. Si tenías instalado el *Mac Island & Dock* original, desactívalo: los dos juntos chocan.

### 4. Descarga este repo

Pulsa **Code → Download ZIP** y descomprímelo donde quieras. Si usas git: `git clone https://github.com/NicolasBeatum/vacio-windows`.

### 5. Elige tus colores

Tienes dos opciones:

**a) Desde tu fondo de pantalla.** Abre PowerShell en la carpeta del repo y corre:

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar.ps1 fondo "C:\ruta\a\tu-fondo.jpg"
```

Esto escribe `colores.json` y una vista `paleta-vista.png` para ver cómo queda. Puedes retocar los colores a mano después.

![Paleta desde un fondo](docs/paleta-desde-fondo.png)

**b) A mano.** Edita `colores.json`. Solo los 7 primeros son obligatorios:

| Color | Dónde se ve |
|---|---|
| `fondo` | Fondo de la isla y del menú Inicio (con transparencia) |
| `texto` | Borde de las ventanas; base para los textos |
| `acento` | Bordes de la isla, del dock y del Inicio; puntito de minimizar |
| `acento2` | Puntito de maximizar |
| `rojo` | Puntito de cerrar; red desconectada |
| `amarillo` | Red con problemas |
| `carpetas` | Las carpetas |

El resto se calcula solo a partir de esos, pero puedes fijar cualquiera si no te gusta cómo queda:

| Color | Dónde se ve |
|---|---|
| `superficie` / `superficie_inactiva` | Barra de título activa e inactiva |
| `elemento` | Botones del menú Inicio |
| `lanzador` | Círculo del botón de arriba a la izquierda |
| `borde_claro` | Borde de la isla |
| `borde_ventana` / `borde_ventana_inactiva` | Borde de las ventanas |
| `texto_bandeja` | Iconos de la bandeja |
| `base_explorador` | Parte de abajo del icono del Explorador |

Para ver todos los colores, incluidos los calculados: `python herramientas\paleta.py ver`.

### 6. Aplica

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

- Te pide permiso de administrador una vez, para escribir los ajustes de Windhawk, las fuentes y los iconos.
- Al final reinicia el Explorador, así que la barra y el escritorio parpadean un segundo.
- Si te avisa que falta algún mod, instálalo (paso 2 o 3) y vuelve a correrlo.

Para **probar otros colores rápido**, sin rehacer las carpetas:

```powershell
.\instalar.ps1 colores   # solo isla, puntitos, bordes, barras e Inicio
.\instalar.ps1 iconos    # solo las carpetas
```

## El icono del lanzador

El botón de arriba a la izquierda abre el menú Inicio. Su icono puede ser:

| Opción | Cómo se ve |
|---|---|
| `pixel` (por defecto) | Planeta en pixel art. Gira al pasar el mouse y brilla con Inicio abierto |
| `planet` | Planeta con anillo, de líneas |
| `grid` | Cuadrícula, el de la isla original |
| `image` | **Una imagen tuya** |

**Para usar tu propia imagen:**

1. Pon un archivo llamado `lanzador.png` en la carpeta del repo, junto a `colores.json`. También sirve `.ico`, `.jpg`, `.bmp` o `.gif`.
2. Corre `.\instalar.ps1 colores`.

El instalador copia la imagen a `C:\ProgramData\Vacio` y deja la isla usándola.

- **Funciona mejor** un PNG cuadrado con fondo transparente. Para pixel art, basta un tamaño chico como 32×32 o 64×64.
- **Ajustes:** en Windhawk, en la configuración de la isla, puedes cambiar:
  - el tamaño (% del círculo);
  - si se escala nítida (para pixel art) o suavizada (para fotos);
  - si va dentro del círculo de color (*Lanzador en un círculo de color*) o sola.
- **Para volver a una de las otras opciones:** borra tu `lanzador.png` y cambia *Icono del lanzador* en Windhawk.

## Ajustar el resto

La posición de cada cosa de la isla, el tamaño, la animación del planeta, el módulo de red, el dock y lo demás se cambian en Windhawk: abre el mod y entra en **Configuración**. Si después vuelves a correr `instalar.ps1`, esos ajustes vuelven a los del repo. Para quedarte con los tuyos, usa `.\instalar.ps1 iconos`.

## Perfiles de configuración

Guarda cómo tienes todo en un perfil, para cambiar de look o recuperarlo si algo se borra. Un perfil incluye:
- los ajustes de cada mod de Windhawk: la isla con sus cosméticos `vacio.*`, el dock, Inicio, los puntitos y los bordes;
- lo que la isla guarda por su cuenta: orden, tema, fuentes e iconos fijados en la bandeja.

```powershell
.\perfil.ps1 guardar "mi look"   # guarda todo como está ahora
.\perfil.ps1 cargar "mi look"    # lo vuelve a poner (pide administrador)
.\perfil.ps1 lista               # muestra los perfiles
```

- Los perfiles quedan en `perfiles\` y no se suben a GitHub, porque tienen rutas de tu PC.
- La isla tiene su propio botón **Restablecer** (con doble clic). Ese botón borra los ajustes de la isla, pero un perfil los devuelve.

## Volver atrás

- **Mods:** desactívalos o desinstálalos en Windhawk.
- **Carpetas normales:** borra los valores `3` y `4` de `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons` (en PowerShell como administrador):
  ```powershell
  Remove-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons' -Name 3,4
  ```
  Después reinicia el PC. Los iconos generados quedan en `C:\ProgramData\Vacio` y se pueden borrar.

## Cómo funciona

- **`instalar.ps1`:** instala Python y Pillow si faltan y llama a `herramientas\vacio.py` como administrador. Después reinicia el Explorador y borra la caché de iconos.
- **`herramientas\vacio.py`:** escribe los ajustes de `ajustes\*.json` en Windhawk, cambiando cada `{{color}}` por el de tu paleta.
- **`herramientas\iconos.py`:** saca las carpetas originales de tu propio Windows (`imageres.dll`, `zipfldr.dll`, `explorer.exe`) y las recolorea según el brillo de cada píxel. Con eso arma DLLs de recursos para Resource Redirect; no hace falta Visual Studio. Los iconos guardan el mismo formato que los de Windows, porque si no las carpetas con fotos pierden el fondo o la foto.
- **`herramientas\paleta.py`:** calcula los colores derivados y saca una paleta de una imagen.
- **`herramientas\exportar-ajustes.py`:** sirve para actualizar el repo. Copia los ajustes de Windhawk del PC donde se corre a `ajustes\` y cambia los colores de `colores.json` por sus nombres.

## Créditos y licencia

- La isla es un fork de [Mac Island & Dock](https://windhawk.net/mods/mac-island-dock) de [caliberda](https://github.com/cesarkali), con licencia GPL-3.0. Los cambios de "Vacío" se publican con la misma licencia.
- Los demás mods son de sus autores y se instalan desde el catálogo de Windhawk; acá solo van sus ajustes.
- Las fuentes [Pixelify Sans](https://fonts.google.com/specimen/Pixelify+Sans) y [VT323](https://fonts.google.com/specimen/VT323) tienen licencia OFL y se descargan de Google Fonts al instalar.
- Los iconos de carpetas no vienen en el repo: se generan en cada PC desde los de su Windows.
- Todo el repo usa la licencia [GPL-3.0](LICENSE).
