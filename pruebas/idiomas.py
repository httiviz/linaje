#!/usr/bin/env python3
"""Los dos idiomas hacen lo mismo, no se mezclan, y Linaje arranca en el que corresponde.

Uso: python3 pruebas/idiomas.py
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import LINAJE, MAC, WINDOWS, borrar, carpeta_temporal, entorno

temp = carpeta_temporal("idiomas")
casa = os.path.join(temp, "home", "ana")
fallas = 0


def bien(que, ok, extra=""):
    global fallas
    fallas += not ok
    print(("bien  " if ok else "MAL   ") + que + ("" if ok else f"\n      {extra}"))


def correr(*args, **variables):
    e = entorno(casa, variables.pop("LANG", ""), NO_COLOR="1", **variables)
    r = subprocess.run([LINAJE, *args], env=e, cwd=temp, capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    return r.returncode, r.stdout.decode() + r.stderr.decode()


def poner(ruta, texto, edad=0):
    p = os.path.join(casa, ruta)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(texto.encode())
    os.utime(p, (1_780_000_000 - edad,) * 2)


# Nombres que no son palabras de ningún idioma, para poder buscar español suelto en lo que sale en inglés.
renglones = [f"{i} xq{i * 7919 % 1000} zk{i * 31}" for i in range(80)]
poner("Downloads/xq.txt", "\n".join(renglones))
poner("Downloads/xq (1).txt", "\n".join(renglones))
poner("Downloads/xq v0.txt", "\n".join(renglones[:60]), 900000)
poner("Downloads/zk.mp4", "zk" * 5000)
poner("Documents/zk.mp4", "zk" * 5000)
poner("Downloads/raro.qwe", "1")
for d, edad in (("wq1", 0), ("wq2", 500000)):
    for i in range(12):
        poner(f"Projects/{d}/f{i}.txt", f"{i}\n" * 40 + ("" if edad else "zk\n" if i == 3 else ""), 600000 if i != 3 else edad)
poner("Projects/wq1/nn.txt", "nn")
wq = [os.path.join(casa, "Projects", d) for d in ("wq1", "wq2")]
sueltos = [os.path.join(casa, "Downloads", d) for d in ("xq.txt", "xq v0.txt")]

for idioma, en in (("es_PY.UTF-8", False), ("es", False), ("en_US.UTF-8", True), ("pt_BR.UTF-8", True), ("C", True), ("", True)):
    # En Windows y en Mac, sin esas variables se usa el idioma de la computadora, que acá no se sabe.
    if idioma in ("C", "") and (WINDOWS or MAC):
        continue
    _, t = correr("--help", LANG=idioma)
    bien(f"con LANG={idioma!r} habla {'inglés' if en else 'español'}", ("Look for what" in t) == en and ("Buscar lo que" in t) != en, t[:80])
bien("LC_ALL manda sobre LANG", "Buscar lo que" in correr("--help", LC_ALL="es_ES.UTF-8", LANG="en_US.UTF-8")[1])

ESPANOL = re.compile(r"[áéíóúñ¿¡]|\b(el|la|los|las|de|que|en|con|una|para|esta|este|está|más|copia|copias|archivos?|carpetas?|no hay|mover|quedate|borrar|borres)\b", re.I)
INGLES = re.compile(r"\b(the|of|with|you|it|file|files|copy|copies|delete|keep|folder|folders|nothing|this|and|is|are)\b", re.I)
pedidos = [
    (["--help"], ["--ayuda"]), (["all"], ["todo"]), (["documents", "downloads"], ["documentos", "descargas"]), (["videos", "--all"], ["videos", "--todo"]),
    (["folders"], ["carpetas"]), (wq, wq), (sueltos, sueltos), (["tidy", "downloads"], ["ordenar", "descargas"]), (["undo"], ["deshacer"]),
    (["clean"], ["limpiar"]), (["--nope"], ["--nope"]), (["merge", *wq], ["unir", *wq]), (["/zz/zz"], ["/zz/zz"]), (["tidy", wq[0] + "/f1.txt"], ["ordenar", wq[0] + "/f1.txt"]),
]
for a, b in pedidos:
    (ca, ta), (cb, tb) = correr(*a, LANG="en_US.UTF-8"), correr(*b, LANG="es_PY.UTF-8")
    # Sin las rutas ni los nombres que pone la prueba; la ayuda nombra las opciones.
    la, lb = (re.sub(r"linaje deshacer|linaje undo|\S*/\S*", "", t) for t in (ta, tb))
    que = " ".join(os.path.basename(x) for x in a)
    bien(f"{que}: en inglés no queda español", not ESPANOL.search(re.sub("--lang es|; en goes back", "", la)), ESPANOL.findall(la)[:5])
    bien(f"{que}: en español no queda inglés", not INGLES.search(lb.replace("--idioma en", "")), INGLES.findall(lb)[:5])
    bien(f"{que}: los dos terminan igual", ca == cb and len(ta.splitlines()) == len(tb.splitlines()), (ca, cb, ta, tb))
    if a == b:
        continue
    bien(f"{que}: las palabras de un idioma sirven en el otro", correr(*a, LANG="es")[1] == tb or a == ["--help"], correr(*a, LANG="es")[1])

TEXTOS = {"titulo", "motivos", "nota", "resumen", "generado", "frase", "comando", "texto", "que", "cuando"}


def forma(x):
    """La estructura y todo lo que no es una frase."""
    if isinstance(x, dict):
        return {k: forma(v) for k, v in x.items() if not isinstance(v, str) or " " not in v}
    return [forma(v) for v in x] if isinstance(x, list) else type(x).__name__ if isinstance(x, str) and " " in x else x


for que, args in (("comparar", wq), ("comparar sueltos", sueltos), ("buscar", ["all"])):
    r = [json.loads(correr("--json", *args, LANG=l)[1]) for l in ("en", "es")]
    for x in r:
        x.pop("hecho", None)
    bien(f"{que}: los mismos datos en los dos idiomas", list(r[0]) == list(r[1]) and json.dumps(forma(r[0])).count("{") == json.dumps(forma(r[1])).count("{")
         and [c.get("nivel") for c in r[0].get("copias", [])] == [c.get("nivel") for c in r[1].get("copias", [])], r)

html = os.path.join(temp, "x.html")
for l, marca, ajeno in (("en", '<html lang="en">', "Juntar todo"), ("es", '<html lang="es">', "Gather everything")):
    correr(*wq, "--html", html, LANG=l)
    t = open(html, encoding="utf8").read()
    bien(f"el informe web sale en {l}", marca in t and ajeno not in t)

bien("--lang es queda guardado", "Buscar lo que" in correr("--lang", "es", "--help", LANG="en")[1] and "Buscar lo que" in correr("--help", LANG="en")[1])
bien("--idioma en también", "Look for what" in correr("--idioma", "en", "--help", LANG="es")[1] and "Look for what" in correr("--help", LANG="es")[1])
c, t = correr("--lang", "xx", "--help")
bien("un idioma que no existe se avisa", c == 2 and "--lang en" in t, t)
open(os.path.join(casa, "--lang"), "w").close()
bien("después de -- es un nombre de archivo", "--lang" in correr("--", "--lang", os.path.join(casa, "nada"))[1])
borrar(temp)
print("\ntodo bien" if not fallas else f"\n{fallas} fallas")
sys.exit(fallas > 0)
