# Linaje

[English](README.md)

Una prueba de ADN para tus archivos. Encuentra lo que tenés copiado, dice qué copia salió de cuál y qué se pierde si
borrás cada una. Después, si querés, manda a la papelera las que sobran. Es un programa de terminal para Linux, Mac y
Windows, en español y en inglés.

![La pantalla de Linaje con lo que encontró en una carpeta personal de ejemplo](imagenes/terminal-es.png)

Un buscador de duplicados encuentra archivos idénticos. Linaje además compara los que cambiaron: el Word que se llama
"final" y el que se llama "final 2", la carpeta de un proyecto y su respaldo de marzo. Lee lo que dicen, mira las
fechas, el historial de git y lo que Word anota adentro, y arma el árbol de la familia.

## Instalar

Linux o Mac:

```
curl -fsSL https://raw.githubusercontent.com/httiviz/linaje/main/instalar.sh | sh
```

Windows 10 u 11, en PowerShell y sin ser administrador:

```
irm https://raw.githubusercontent.com/httiviz/linaje/main/instalar.ps1 | iex
```

También podés bajar el archivo de tu sistema de la [página de descargas](https://github.com/httiviz/linaje/releases/latest)
y ponerlo donde quieras: es uno solo y no necesita nada más.

| Sistema | Archivo | Necesita |
|---|---|---|
| Windows 10 y 11 | `linaje-windows-x86_64.zip` | 64 bits |
| Mac | `linaje-macos-arm64.tar.gz` | Un procesador Apple (M1 o más nuevo) y macOS 15 o más nuevo |
| Linux | `linaje-linux-x86_64.tar.gz` o `linaje-linux-arm64.tar.gz` | Ubuntu 22.04, Debian 12 o algo más nuevo |

El programa no está firmado. Si lo bajás con el navegador, Windows puede preguntar antes de abrirlo: elegí "Más
información" y "Ejecutar de todas formas". Mac lo bloquea hasta que corras `xattr -d com.apple.quarantine linaje` en su
carpeta. Con las órdenes de arriba no preguntan. `SHA256SUMS.txt`, al lado de los archivos, sirve para comprobar que la
descarga llegó entera.

## Usarlo

Escribí `linaje`. Alcanza con las flechas, enter para elegir y esc para volver; el mouse también anda.

1. Elegí dónde buscar: en todo lo tuyo o en una sola parte, como las fotos o Descargas. Buscar solo mira.
2. Aparece lo que está repetido, de lo que más ocupa a lo que menos.
3. Arriba de todo está "Limpiar todo lo idéntico", que deja una copia de cada cosa. Si preferís ir de a uno, entrá en
   un grupo: dice por qué cada copia sobra o no, y ahí elegís qué hacer.

Antes de mover algo siempre pregunta. Va a la papelera: en Linux y Windows se puede deshacer desde el inicio, y en Mac
se recupera desde la papelera misma.

En el inicio también podés escribir lo que buscás ("fotos", "descargas" o una ruta) y la lista se acorta sola. En los
resultados, espacio marca varios grupos para limpiarlos juntos y `/` busca por nombre.

Todo se puede pedir también con una orden:

```
linaje todo                          toda la carpeta personal
linaje documentos descargas          solo documentos, solo en Descargas
linaje fotos ~/Imágenes              también encuentra la misma foto en otro tamaño
linaje proyecto "proyecto copia"     compara copias que ya conocés
linaje unir proyecto "proyecto copia" --en junto
linaje limpiar documentos            pregunta copia por copia
linaje ordenar descargas             los archivos sueltos, a carpetas por tipo
linaje deshacer                      devuelve a su lugar lo último que se movió
```

`linaje --ayuda` muestra el resto. Si un nombre tiene espacios, va entre comillas.

## Idioma

Arranca en el idioma del sistema: español si está en español y, si no, inglés. Para cambiarlo, "English" en el
inicio, o `linaje --idioma en` y `linaje --idioma es`. Queda guardado. Las órdenes se entienden en los dos idiomas.

## El informe

![El informe de dos copias de una carpeta](imagenes/informe-es.png)

Con `v`, o con `--html informe.html`, sale una página que se abre sin conexión. Cada columna es una copia y cada banda,
archivos. Lo que brilla en amarillo existe en un solo lugar y se pierde si borrás esa copia. Lo naranja es una versión
vieja. Lo gris está repetido.

El informe de carpetas muestra nombres de archivos, no lo que dicen. El de archivos sueltos sí muestra renglones: fijate
antes de compartirlo.

## Qué toca y qué no

Buscar y comparar solo leen. Para mover algo siempre pregunta, y además:

- Nada se borra para siempre. Las copias van a la papelera del sistema y `linaje deshacer` las devuelve. En Mac se
  restauran desde la papelera. Si un disco no tiene papelera, como un pendrive en Windows, no toca nada y lo dice.
- Antes de mover una copia la vuelve a comparar. Si algo cambió desde la búsqueda, la deja donde está.
- Nunca pisa un archivo. Si ya hay uno con ese nombre, lo guarda con otro.
- No ofrece ordenar una carpeta de un proyecto ni una donde vive un programa.
- No se conecta a internet. Lo que está solo en la nube (OneDrive, iCloud) no lo baja: lo cuenta entre lo que no pudo leer.

## Cómo sabe cuál es la más nueva

Junta pruebas, de la más fuerte a la más débil:

1. Git: si una versión está en el historial de la otra copia, es anterior.
2. Lo que anotó el programa que guardó el archivo: revisión y fecha de Word, tamaño y datos de cámara de una foto.
3. Las fechas. Vale la más vieja que tenga ese contenido en cualquier copia.
4. El contenido: la versión que incluye todo lo de la otra y agrega algo.

Cuando no alcanza dice "probable" o "no sé cuál vino primero", y pide mirar esos archivos. Que una versión sea más vieja
tampoco significa que sobre: si se editó después de que las copias se separaron, tiene trabajo que la otra nunca vio.

## Lo que no hace

- No mira `node_modules`, `.next`, entornos de Python ni otras carpetas que se vuelven a crear solas. Lo avisa.
- No lee el texto de un PDF escaneado: ahí solo sabe si dos archivos son idénticos.
- En Word y Excel compara el texto, las fórmulas y las imágenes. El formato no.
- Compara hasta 60 copias a la vez.

## Para cambiarlo

Está hecho en [Blood](https://github.com/anomalyco/blood) 0.0.26, un lenguaje que todavía es una versión de prueba.

```
blood pkg fetch
blood load .
blood build --opt 1 linaje.main -o linaje
blood test
python3 -m pip install pillow pyte    # en Windows, también pywinpty
python3 pruebas/todas.py
```

Hay que compilar con `--opt 1`: con más, el compilador de esta versión puede generar código equivocado.

Los textos en inglés están en `idiomas/ingles.txt`. De ahí y del código en español sale la carpeta `ingles/`, que no se
edita a mano. Después de cambiar un texto, un `.blood` o `web/informe.html`:

```
python3 herramientas/generar.py
```

Si queda algo sin traducir, dice qué es y no genera nada.

## Licencia

MIT. La letra del informe es Alegreya Sans, con licencia libre. `LICENCIAS-DE-TERCEROS.txt` tiene las de todo lo que va
adentro del programa.
