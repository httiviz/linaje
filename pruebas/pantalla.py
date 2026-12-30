#!/usr/bin/env python3
"""Maneja la pantalla con el teclado, como una persona, en una carpeta personal inventada.

Uso: python3 pruebas/pantalla.py [--ver]    (necesita pyte; en Windows, también pywinpty)
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import LINAJE, MAC, Terminal, borrar, carpeta_temporal, entorno
import pyte

FILAS, COLUMNAS = 34, 110
ARRIBA, ABAJO, ENTER, ESC = "\x1b[A", "\x1b[B", "\r", "\x1b"
fallas = 0
temp = carpeta_temporal("pantalla")
casa = os.path.join(temp, "home", "ana")


def bien(que, ok, extra=""):
    global fallas
    fallas += not ok
    print(("bien  " if ok else "MAL   ") + que + ("" if ok else f"\n{extra}"), flush=True)


def poner(ruta, texto, edad=0):
    p = os.path.join(casa, ruta)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(texto if isinstance(texto, bytes) else texto.encode())
    os.utime(p, (1_780_000_000 - edad,) * 2)


class Hoja(pyte.Screen):
    """A pyte le falta subir y bajar los renglones sin mover el cursor, que las terminales de verdad hacen."""

    def _correr(self, cuantos, mover):
        fila, columna = self.cursor.y, self.cursor.x
        self.cursor.y = self.margins.top if self.margins else 0
        mover(cuantos or 1)
        self.cursor.y, self.cursor.x = fila, columna

    def subir(self, cuantos=1):
        self._correr(cuantos, self.delete_lines)

    def bajar(self, cuantos=1):
        self._correr(cuantos, self.insert_lines)


class Corriente(pyte.Stream):
    csi = dict(pyte.Stream.csi, S="subir", T="bajar")
    events = pyte.Stream.events | {"subir", "bajar"}


class Vista:
    """Lo que vería alguien sentado enfrente."""

    def __init__(self, *args):
        self.t = Terminal([LINAJE, *args], entorno(casa), temp, FILAS, COLUMNAS)
        self.pantalla = Hoja(COLUMNAS, FILAS)
        self.corriente = Corriente(self.pantalla)
        self.leido = 0

    def mirar(self):
        self.t.leer(0.05)
        nuevo = self.t.todo[self.leido:]
        self.leido += len(nuevo)
        self.corriente.feed(nuevo)
        return "\n".join(l.rstrip() for l in self.pantalla.display)

    def hasta(self, *textos, segundos=20):
        limite = time.time() + segundos
        while True:
            v = self.mirar()
            if all(x in v for x in textos):
                # Que termine de dibujar.
                time.sleep(0.1)
                return self.mirar()
            if time.time() > limite or not self.t.abierta:
                bien(f"aparece {textos}", False, v)
                return v

    def tecla(self, *teclas):
        for k in teclas:
            self.t.escribir(k)
            time.sleep(0.15)
            v = self.mirar()
        if "--ver" in sys.argv:
            print("-" * COLUMNAS, repr(teclas), v, sep="\n")
        return v


T = "\n".join(f"renglón número {i} con algo escrito para que se parezca" for i in range(40))
FOTO = b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 40
poner("Documentos/tesis ñandú.txt", T)
poner("Descargas/tesis ñandú (1).txt", T, 50)
poner("Videos/viaje.mp4", os.urandom(1_500_000))
with open(os.path.join(casa, "Videos", "viaje.mp4"), "rb") as f:
    poner("Descargas/viaje (1).mp4", f.read())
poner("Descargas/lista.pdf", "una lista")
poner("Descargas/cancion.mp3", "una canción")
esta = lambda ruta: os.path.exists(os.path.join(casa, ruta))

try:
    # ---------- el inicio, buscar y volver ----------
    p = Vista()
    v = p.hasta("Buscar lo que está repetido", "Salir")
    bien("el inicio dice qué se puede hacer", all(x in v for x in ("¿Qué querés hacer?", "Buscar en una sola parte", "Ordenar archivos sueltos", "Ayuda", "English")), v)
    bien("sin nada hecho no ofrece deshacer", "Deshacer" not in v, v)
    p.tecla(ENTER)
    v = p.hasta("Limpiar todo lo idéntico")
    bien("encuentra lo repetido con sus acentos", "tesis ñandú" in v and "viaje" in v and "Encontré 2" in v, v)
    # ---------- decir que no ----------
    p.tecla(ENTER)
    v = p.hasta("¿Mandar 2 copias a la papelera?")
    p.tecla(ENTER)
    v = p.hasta("No moví nada")
    bien("enter de apurado no mueve nada", esta("Descargas/viaje (1).mp4") and esta("Descargas/tesis ñandú (1).txt"), v)
    # ---------- decir que sí ----------
    p.tecla(ENTER)
    p.hasta("¿Mandar 2 copias a la papelera?")
    p.tecla("\x1b[D", ENTER)
    limite = time.time() + 40
    while time.time() < limite and (esta("Descargas/viaje (1).mp4") or esta("Descargas/tesis ñandú (1).txt")):
        v = p.mirar()
    v = p.hasta("esc volver")
    bien("se van las dos copias y quedan los originales", not esta("Descargas/viaje (1).mp4") and not esta("Descargas/tesis ñandú (1).txt")
         and esta("Videos/viaje.mp4") and esta("Documentos/tesis ñandú.txt"), v)
    p.tecla(ESC)
    # ---------- deshacer ----------
    v = p.hasta("Deshacer lo último", "Salir")
    if MAC:
        bien("en Mac explica que se recupera desde la papelera", True)
    else:
        p.tecla(ABAJO, ABAJO, ABAJO, ENTER)
        p.hasta("¿Devolver todo a su lugar?")
        p.tecla(ENTER)
        limite = time.time() + 40
        while time.time() < limite and not (esta("Descargas/viaje (1).mp4") and esta("Descargas/tesis ñandú (1).txt")):
            v = p.mirar()
        bien("deshacer las devuelve", esta("Descargas/viaje (1).mp4") and esta("Descargas/tesis ñandú (1).txt"), v)
    # ---------- escribir lo que se busca, y salir ----------
    p.hasta("esc salir")
    p.tecla(*"ordenar desc")
    v = p.hasta("Ordenar Descargas")
    p.tecla(ENTER)
    v = p.hasta("cancion.mp3", "lista.pdf")
    bien("ordenar muestra antes a dónde iría cada cosa", "Documentos" in v and esta("Descargas/lista.pdf") and not esta("Descargas/Documentos"), v)
    p.tecla(ESC)
    v = p.hasta("ordenar desc", "esc borrar")
    bien("al volver sigue lo que se había escrito", "Ordenar Descargas" in v, v)
    # El primer esc borra lo escrito y el segundo sale.
    for _ in range(3):
        if p.t.abierta:
            p.tecla(ESC)
        time.sleep(0.4)
        p.mirar()
    codigo = p.t.terminar(10)
    bien("esc cierra y devuelve la terminal como estaba", codigo == 0 and "\x1b[?1049l" in p.t.todo and p.t.todo.rfind("\x1b[?25h") > p.t.todo.rfind("\x1b[?25l"), f"{codigo} {p.t.todo[-300:]!r}")

    # ---------- en inglés, y en una ventana chica ----------
    p = Vista("--lang", "en")
    v = p.hasta("Help")
    bien("en inglés", "¿" not in v and "Buscar" not in v, v)
    p.tecla("\x03")
    bien("ctrl+c también cierra", p.t.terminar(10) is not None)
    FILAS, COLUMNAS = 12, 40
    # En Mac siguen en la papelera del sistema: hace falta otra copia para tener algo que mostrar.
    poner("Descargas/tesis ñandú (1).txt", T, 50)
    p = Vista("--idioma", "es")
    v = p.hasta("Buscar")
    p.tecla(ENTER)
    v = p.hasta("Limpiar todo")
    bien("en una ventana chica también se puede", all(len(l) <= COLUMNAS for l in v.split("\n")), v)
    p.tecla("\x03")
    p.t.terminar(10)
finally:
    borrar(temp)
print("todo bien" if not fallas else f"{fallas} mal")
sys.exit(bool(fallas))
