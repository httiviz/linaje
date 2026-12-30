#!/usr/bin/env python3
"""Prueba lo que cambia cosas de lugar: limpiar, ordenar y deshacer.

Todo pasa en una carpeta personal inventada, adentro de una temporal: no toca nada tuyo.
"""
import os, re, shutil, subprocess, sys
from urllib.parse import unquote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import LINAJE, MAC, WINDOWS, Terminal, carpeta_temporal, entorno

fallas = 0


def bien(que, ok, extra=""):
    global fallas
    fallas += not ok
    print(("bien  " if ok else "MAL   ") + que + ("" if ok else f"\n      {extra}"))


class Casa:
    def __init__(self):
        self.temp = carpeta_temporal("mover")
        self.raiz = os.path.join(self.temp, "home", "ana")
        os.makedirs(os.path.join(self.raiz, "Descargas"))
        self.entorno = entorno(self.raiz, NO_COLOR="1")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        shutil.rmtree(self.temp)

    def poner(self, ruta, texto=None, edad=0):
        p = os.path.join(self.raiz, ruta)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(texto if isinstance(texto, bytes) else (texto or ruta).encode())
        t = 1780000000 - edad
        os.utime(p, (t, t))
        return p

    def foto(self, sin=(".local", "AppData", "Library")):
        """Todo lo que hay, con su contenido."""
        r = {}
        for d, ds, fs in os.walk(self.raiz):
            ds[:] = [x for x in ds if x not in sin]
            rel = os.path.relpath(d, self.raiz).replace("\\", "/")
            r[rel + "/"] = None
            for f in fs:
                with open(os.path.join(d, f), "rb") as g:
                    r[f if rel == "." else f"{rel}/{f}"] = g.read()
        return r

    def correr(self, *args, cwd=None):
        r = subprocess.run([LINAJE, *args], env=self.entorno, cwd=cwd or self.temp, capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
        return r.returncode, r.stdout.decode() + r.stderr.decode()

    def contestar(self, respuestas, *args, antes=None):
        """Corre adentro de una terminal y contesta cada pregunta. `antes(n)` se llama antes de la respuesta n."""
        t = Terminal([LINAJE, *args], self.entorno, self.temp)
        for n, r in enumerate(respuestas):
            if not t.esperar(r"(terminar|n = no): "):
                break
            if antes:
                antes(n)
            t.escribir(r + ("\r" if WINDOWS else "\n"))
        return t.terminar(), t.texto()


# ---------- limpiar ----------
TEXTO = "\n".join(f"renglón número {i} con algo escrito para que se parezca" for i in range(40))

with Casa() as c:
    c.poner("Documentos/tesis.txt", TEXTO + "\nel final nuevo\n")
    c.poner("Documentos/tesis copia.txt", TEXTO + "\nel final nuevo\n", 50)
    c.poner("Videos/viaje.mp4", os.urandom(3_000_000))
    shutil.copy2(f"{c.raiz}/Videos/viaje.mp4", f"{c.raiz}/Descargas/viaje (1).mp4")
    c.poner("Descargas/solo.zip", os.urandom(200_000))
    antes = c.foto()
    codigo, t = c.correr("todo")
    bien("buscar no cambia nada", c.foto() == antes and codigo == 0, t)
    bien("encuentra el documento y el video", "tesis copia.txt" in t and "viaje (1).mp4" in t and "solo.zip" not in t, t)
    codigo, t = c.correr("limpiar")
    bien("limpiar sin terminal no hace nada", codigo == 2 and c.foto() == antes, t)
    codigo, t = c.contestar(["n", "n"], "limpiar")
    bien("contestar que no deja todo igual", c.foto() == antes and "No moví nada" in t, t)
    codigo, t = c.contestar(["s", "s"], "limpiar")
    ahora = c.foto()
    faltan = sorted(set(antes) - set(ahora))
    bien("se van la copia y el video repetido, no los originales", faltan == ["Descargas/viaje (1).mp4", "Documentos/tesis copia.txt"], f"{faltan}\n{t}")
    papelera = f"{c.raiz}/.local/share/Trash"
    if not WINDOWS and not MAC:
        bien("están en la papelera con su ficha", sorted(os.listdir(papelera + "/files")) == ["tesis copia.txt", "viaje (1).mp4"]
             and sorted(os.listdir(papelera + "/info")) == ["tesis copia.txt.trashinfo", "viaje (1).mp4.trashinfo"], str(os.listdir(papelera + "/info")))
        ficha = open(papelera + "/info/tesis copia.txt.trashinfo").read().splitlines()
        bien("la ficha dice de dónde vino y cuándo", ficha[0] == "[Trash Info]" and unquote(ficha[1]) == f"Path={c.raiz}/Documentos/tesis copia.txt"
             and re.fullmatch(r"DeletionDate=\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", ficha[2]), str(ficha))
        bien("la papelera y el registro son privados", all(os.stat(d).st_mode & 0o77 == 0 for d in (papelera, f"{c.raiz}/.local/state/linaje")))
    codigo, t = c.contestar(["s"], "deshacer")
    if MAC:
        bien("deshacer avisa que en Mac se recupera desde la papelera", c.foto() == ahora and "restauralo desde ahí" in t, t)
    else:
        bien("deshacer devuelve todo a su lugar", c.foto() == antes, f"{sorted(set(antes) ^ set(c.foto()))}\n{t}")
        bien("y no deja nada en la papelera", WINDOWS or not os.listdir(papelera + "/info") and not os.listdir(papelera + "/files"))
    codigo, t = c.correr("deshacer", "--si")
    bien("y no se deshace dos veces", "No hay nada para deshacer" in t, t)

with Casa() as c:
    a = c.poner("Documentos/uno.txt", TEXTO)
    b = c.poner("Documentos/uno copia.txt", TEXTO)
    antes = c.foto()
    codigo, t = c.contestar(["s"], "limpiar", antes=lambda n: c.poner("Documentos/uno.txt", TEXTO[:900]))
    bien("si a la otra le borraron la mitad mientras preguntaba, no la mueve", os.path.exists(b) and "No la moví" in t, t)

with Casa() as c:
    a = c.poner("Documentos/uno.txt", TEXTO)
    b = c.poner("Documentos/uno copia.txt", TEXTO)
    codigo, t = c.contestar(["s"], "limpiar", antes=lambda n: os.remove(a))
    bien("si la otra desapareció mientras preguntaba, no la mueve", os.path.exists(b) and "es la única que queda" in t, t)

with Casa() as c:
    a = c.poner("Documentos/uno.txt", TEXTO)
    b = c.poner("Documentos/uno copia.txt", TEXTO)
    codigo, t = c.contestar(["s"], "limpiar", antes=lambda n: open(b, "a").write("\nalgo que escribí recién acá"))
    bien("si le escribiste algo a la que sobraba, no la mueve", os.path.exists(b) and "No la moví" in t, t)

with Casa() as c:
    for i in range(6):
        c.poner(f"Proyecto/{i}.txt", f"archivo {i} " * 30)
        c.poner(f"Proyecto copia/{i}.txt", f"archivo {i} " * 30)
    antes = c.foto()
    codigo, t = c.contestar(["s", "s"], "limpiar", "carpetas")
    bien("una carpeta entera, una sola de las dos", ("Proyecto copia/" in c.foto()) + ("Proyecto/" in c.foto()) == 1 and "Proyecto/" in c.foto(), t)
    codigo, t = c.correr("deshacer", "--si")
    bien("y vuelve entera", MAC or c.foto() == antes, t)
    if MAC:
        shutil.rmtree(f"{c.raiz}/Proyecto")
        for i in range(6):
            c.poner(f"Proyecto/{i}.txt", f"archivo {i} " * 30)
            c.poner(f"Proyecto copia/{i}.txt", f"archivo {i} " * 30)
    codigo, t = c.contestar(["s"], "limpiar", f"{c.raiz}/Proyecto", f"{c.raiz}/Proyecto copia")
    bien("limpiar dos carpetas que ya conocés", "Proyecto/" in c.foto() and "Proyecto copia/" not in c.foto(), t)

with Casa() as c:
    a = c.poner("Documentos/x.txt", TEXTO)
    os.symlink(a, f"{c.raiz}/Documentos/x copia.txt")
    os.link(a, f"{c.raiz}/Documentos/otro nombre.txt")
    codigo, t = c.correr("todo")
    bien("ni un acceso directo ni dos nombres del mismo archivo son copias", "No encontré copias" in t, t)

if not WINDOWS and not MAC:
    with Casa() as c:
        c.poner("Documentos/z.txt", TEXTO + "z")
        c.poner("Documentos/z copia.txt", TEXTO + "z")
        c.poner(".local/share/Trash/files/z copia.txt", "algo que ya estaba en la papelera")
        c.poner(".local/share/Trash/info/z copia.txt.trashinfo", "[Trash Info]\nPath=/x\nDeletionDate=2026-01-01T00:00:00\n")
        # Variables definidas pero vacías: es como si no estuvieran.
        c.entorno.update(XDG_DATA_HOME="", XDG_STATE_HOME="", XDG_CONFIG_HOME="config")
        codigo, t = c.contestar(["s"], "limpiar", "documentos")
        tacho = f"{c.raiz}/.local/share/Trash/files"
        bien("no pisa lo que ya había en la papelera", open(f"{tacho}/z copia.txt").read().startswith("algo que ya")
             and open(f"{tacho}/z copia (2).txt").read() == TEXTO + "z", f"{os.listdir(tacho)}\n{t}")

if not WINDOWS:
    with Casa() as c:
        # Un nombre puede traer órdenes para la terminal, o darse vuelta para que un programa parezca una foto.
        malo, vuelta = "nota\x1b]0;hola\x07\x1b[2J\nfalso.txt", "foto\u202egpj.txt"
        for n in ("nota.txt", malo, vuelta):
            c.poner("Documentos/" + n, TEXTO)
        salidas = [c.correr("todo")[1], c.contestar(["n", "n"], "limpiar")[1], c.correr("ordenar", "documentos")[1],
                   c.correr(f"{c.raiz}/Documentos/nota.txt", f"{c.raiz}/Documentos/{malo}")[1]]
        for x in ("a", "b"):
            c.poner(f"Copias/{x}/{malo}", TEXTO + x)
            c.poner(f"Copias/{x}/{vuelta}", TEXTO)
        salidas += [c.correr("unir", f"{c.raiz}/Copias/a", f"{c.raiz}/Copias/b", "--en", f"{c.raiz}/Copias/c{malo[4:-4].replace(chr(10), '')}")[1],
                    c.correr("ordenar", "documentos", "--si")[1], c.correr("deshacer")[1], c.correr("deshacer", "--si")[1],
                    c.correr(f"{c.raiz}/no existe{malo}")[1], c.correr("--" + malo)[1]]
        bien("un nombre armado a propósito no llega a la terminal", "falso" in salidas[0] and "falso" in salidas[1]
             and not any(m in x for x in salidas for m in ("\x1b]0;hola", "\x1b[2J", "\u202e")), repr(salidas))

if WINDOWS:
    with Casa() as c:
        # Una letra de disco inventada no tiene papelera: Windows borraría para siempre.
        c.poner("Cosas/uno.txt", TEXTO)
        c.poner("Cosas/uno copia.txt", TEXTO)
        letra = next(x for x in "XYZWVU" if not os.path.exists(f"{x}:\\"))
        subprocess.run(["subst", f"{letra}:", os.path.join(c.raiz, "Cosas").replace("/", "\\")], check=True)
        try:
            codigo, t = c.contestar(["s"], "limpiar", f"{letra}:\\")
            bien("si el disco no tiene papelera, no borra", os.path.exists(f"{c.raiz}/Cosas/uno copia.txt") and "no tiene papelera" in t, t)
            codigo, t = c.correr("deshacer")
            bien("y no queda como hecho", "No hay nada para deshacer" in t, t)
        finally:
            subprocess.run(["subst", f"{letra}:", "/D"])
    with Casa() as c:
        c.poner("Documentos/uno.txt", TEXTO)
        c.poner("Documentos/uno copia.txt", TEXTO)
        c.poner("Descargas/a.pdf", "uno")
        c.poner("Descargas/b.png", "dos")
        # Abiertos como los abre Word: sin dejar que nadie los mueva.
        import ctypes
        k = ctypes.windll.kernel32
        k.CreateFileW.restype = ctypes.c_void_p
        abiertos = [k.CreateFileW(f"{c.raiz}/{x}", 0x80000000, 1, None, 3, 0, None) for x in ("Documentos/uno copia.txt", "Descargas/a.pdf")]
        codigo, t = c.contestar(["s"], "limpiar", "documentos")
        bien("un archivo abierto no se mueve y lo dice", os.path.exists(f"{c.raiz}/Documentos/uno copia.txt") and "No la moví" in t, t)
        codigo, t = c.correr("ordenar", "--si")
        f = c.foto()
        bien("ordenar sigue con los demás", "Descargas/a.pdf" in f and "Descargas/Imágenes/b.png" in f and "abierto" in t and "Descargas/Documentos/" not in f, t)
        for x in abiertos:
            k.CloseHandle(ctypes.c_void_p(x))
        codigo, t = c.correr("deshacer", "--si")
        bien("deshacer cuenta solo lo que se movió", "1 archivo." in t and "Descargas/b.png" in c.foto(), t)
    with Casa() as c:
        # La marca que pone OneDrive en lo que no está en el disco.
        a, b = c.poner("Videos/a.mp4", b"x" * 300_000), c.poner("Videos/b.mp4", b"x" * 300_000)
        subprocess.run(["attrib", "+O", b.replace("/", "\\")], check=True)
        codigo, t = c.correr("todo")
        bien("lo que está solo en la nube no se lee", "No encontré copias" in t and "No pude leer 1 archivo" in t, t)

# ---------- ordenar ----------
with Casa() as c:
    D = "Descargas/"
    for n in ["tarea.docx", "lista.XLSX", "foto.JPG", "clip.mp4", "tema.mp3", "cosas.zip", "instalar.exe", "programa.py", "raro.qwerty", "SinExtension",
              ".oculto.txt", "bajando.pdf.crdownload", "app.desktop", "guardada.html"]:
        c.poner(D + n)
    c.poner(D + "guardada_files/estilo.css")
    c.poner(D + "Carpeta mía/adentro.pdf")
    c.poner(D + "igual.pdf", "lo mismo")
    c.poner(D + "documents/igual.pdf", "lo mismo")
    c.poner(D + "choca.pdf", "uno")
    c.poner(D + "documents/choca.pdf", "otro distinto")
    os.symlink(LINAJE, f"{c.raiz}/{D}enlace.txt")
    antes = c.foto()
    codigo, t = c.correr("ordenar")
    bien("sin contestar no mueve nada", codigo == 2 and c.foto() == antes, t)
    codigo, t = c.contestar(["n"], "ordenar")
    bien("contestar que no deja todo igual", c.foto() == antes, t)
    codigo, t = c.contestar(["s"], "ordenar")
    ahora = c.foto()
    espero = {"documents/tarea.docx", "documents/lista.XLSX", "Imágenes/foto.JPG", "Videos/clip.mp4", "Música/tema.mp3", "Comprimidos/cosas.zip",
              "Programas/instalar.exe", "Código/programa.py", "documents/choca (2).pdf", "documents/choca.pdf", "documents/igual.pdf", "igual.pdf",
              "raro.qwerty", "SinExtension", ".oculto.txt", "bajando.pdf.crdownload", "app.desktop", "guardada.html", "guardada_files/estilo.css",
              "Carpeta mía/adentro.pdf", "enlace.txt"}
    hay = {k[len(D):] for k in ahora if k.startswith(D) and not k.endswith("/")}
    bien("cada cosa a su carpeta y lo dudoso donde estaba", codigo == 0 and hay == espero, f"sobran {hay - espero}, faltan {espero - hay}\n{t}")
    bien("nadie perdió ni cambió su contenido", sorted(v for v in antes.values() if v is not None) == sorted(v for v in ahora.values() if v is not None))
    bien("lo que chocaba quedó con otro nombre", ahora[D + "documents/choca (2).pdf"] == b"uno" and ahora[D + "documents/choca.pdf"] == b"otro distinto")
    codigo, t = c.correr("ordenar", "--si")
    bien("ordenar de nuevo no encuentra nada", c.foto() == ahora and "no hay nada para ordenar" in t, t)
    codigo, t = c.correr("deshacer", "--si")
    bien("deshacer deja todo como estaba, sin carpetas de más", c.foto() == antes and codigo == 0, t)

with Casa() as c:
    for n in ["suelto.pdf", "foto.png", "juego.zip", "script.py", "package.json"]:
        c.poner(n)
    c.poner("Documentos/algo.txt")
    os.makedirs(f"{c.raiz}/Pictures")
    codigo, t = c.correr("ordenar", "casa", "--si")
    hay = {k for k in c.foto() if not k.endswith("/")}
    bien("en la carpeta personal usa las carpetas de siempre y no toca el código",
         hay == {"Documentos/suelto.pdf", "Documentos/algo.txt", "Pictures/foto.png", "Descargas/Comprimidos/juego.zip", "script.py", "package.json"}, f"{hay}\n{t}")

with Casa() as c:
    for n in ["package.json", "leeme.pdf", "logo.png"]:
        c.poner("web/" + n)
    c.poner("web/src/hoja.pdf")
    c.poner("juego/motor.dll")
    c.poner("juego/manual.pdf")
    antes = c.foto()
    r = [c.correr("ordenar", f"{c.raiz}/{d}", "--si")[0] for d in ["web", "web/src", "juego"]]
    bien("no ordena proyectos ni programas", r == [2, 2, 2] and c.foto() == antes, str(r))

with Casa() as c:
    c.poner("Descargas/a.pdf", "uno")
    c.correr("ordenar", "--si")
    c.poner("Descargas/a.pdf", "otro que llegó después")
    codigo, t = c.correr("deshacer", "--si")
    f = c.foto()
    bien("deshacer no pisa lo que llegó después", f["Descargas/a.pdf"] == b"otro que lleg\xc3\xb3 despu\xc3\xa9s" and f["Descargas/Documentos/a.pdf"] == b"uno" and codigo == 1, t)

if not WINDOWS and os.getuid() != 0:
    with Casa() as c:
        c.poner("Descargas/a.pdf", "uno")
        c.poner("Descargas/b.png", "dos")
        os.makedirs(f"{c.raiz}/Descargas/Documentos")
        os.chmod(f"{c.raiz}/Descargas/Documentos", 0o500)
        codigo, t = c.correr("ordenar", "--si")
        f = c.foto()
        bien("sin permiso en una carpeta sigue con las demás y avisa", "Descargas/a.pdf" in f and "Descargas/Imágenes/b.png" in f and codigo == 1 and "no tengo permiso" in t, t)
        os.chmod(f"{c.raiz}/Descargas/Documentos", 0o700)
        codigo, t = c.correr("deshacer", "--si")
        bien("deshacer cuenta solo lo que se movió", "1 archivo." in t and "Descargas/b.png" in c.foto() and codigo == 0, t)

print("todo bien" if not fallas else f"{fallas} fallas")
sys.exit(1 if fallas else 0)
